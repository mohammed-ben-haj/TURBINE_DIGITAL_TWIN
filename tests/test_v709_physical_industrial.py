import csv
import json
import pytest
from pathlib import Path
from core.engineering_model import OperatingInputs, V70EngineeringModel
from core.configuration import load_configuration
from physics.cooling_bleed import CoolingBleed
from validation.scada_validation import validate_scada_holdout


def test_orifice_bleed_is_integrated_into_core_and_mass_closes():
    model=V70EngineeringModel(combustion_mode="reduced")
    inputs=OperatingInputs(cooling_bleed_mode="orifice",
        cooling_discharge_coefficient=0.82,cooling_orifice_area_m2=1.0e-4,
        air_flow_kg_s=32.0,fuel_flow_kg_s=0.70)
    out=model.run(inputs)
    assert out["mass_balance"]["m_bleed"] > 0
    assert out["mass_balance"]["bleed_model_status"].startswith("PRESSURE_GOVERNED")
    assert abs(out["mass_balance"]["mass_residual_kg_s"]) < 1e-10
    assert out["diagnostics"]["cooling_bleed_flow_regime"] in {"CHOKED","SUBSONIC"}


def test_orifice_mode_requires_identified_geometry():
    with pytest.raises(ValueError,match="requires calibrated Cd and effective area"):
        OperatingInputs(cooling_bleed_mode="orifice").validate()


def test_orifice_bleed_excess_is_rejected_not_clipped():
    with pytest.raises(ValueError,match="exceeds configured maximum"):
        CoolingBleed(0.05).compute_mass_balance(10,0.2,mode="orifice",
            upstream_pressure_pa=2e6,downstream_pressure_pa=1e5,
            upstream_temperature_k=600,discharge_coefficient=1.0,
            area_m2=0.01,max_bleed_fraction=0.2)


def test_config_exposes_safe_default_fixed_fraction():
    cfg=load_configuration()
    assert cfg.cooling_bleed_mode=="fixed_fraction"
    assert cfg.cooling_discharge_coefficient is None
    assert cfg.operating_inputs_kwargs()["cooling_bleed_mode"]=="fixed_fraction"


def test_scada_holdout_validation_reports_independent_metrics(tmp_path):
    header=["timestamp_utc","ambient_temperature_k","ambient_pressure_pa","air_flow_kg_s",
      "fuel_flow_kg_s","shaft_speed_rpm","electrical_load_w","measured_turbine_power_w"]
    train=tmp_path/"train.csv"; hold=tmp_path/"hold.csv"
    rows_train=[["2026-01-01T10:00:00+00:00",288.15,101325,31.0,0.68,9700,4.8e6,1.0e7],
                ["2026-01-01T10:01:00+00:00",288.15,101325,31.5,0.69,9750,4.9e6,1.01e7]]
    rows_hold=[["2026-01-01T11:00:00+00:00",288.15,101325,32.0,0.70,9800,5.0e6,1.02e7]]
    for path,rows in ((train,rows_train),(hold,rows_hold)):
        with path.open("w",newline="") as f:
            w=csv.writer(f); w.writerow(header); w.writerows(rows)
    model=V70EngineeringModel(combustion_mode="reduced")
    report=validate_scada_holdout(model,train,hold)
    assert report["status"]=="METRICS_COMPUTED_ENGINEERING_REVIEW_REQUIRED"
    assert report["holdout_rows"]==1
    assert report["channels"]["measured_turbine_power_w"]["n"]==1
    assert report["model_calibration_performed"] is False


def test_scada_rejects_identical_train_and_holdout(tmp_path):
    header=["timestamp_utc","ambient_temperature_k","ambient_pressure_pa","air_flow_kg_s",
      "fuel_flow_kg_s","shaft_speed_rpm","electrical_load_w","measured_turbine_power_w"]
    path=tmp_path/"same.csv"
    with path.open("w",newline="") as f:
        w=csv.writer(f); w.writerow(header)
        w.writerow(["2026-01-01T10:00:00+00:00",288.15,101325,32.0,0.7,9800,5e6,1e7])
    model=V70EngineeringModel(combustion_mode="reduced")
    with pytest.raises(ValueError,match="same file|byte-identical"):
        validate_scada_holdout(model,path,path)


def test_multi_branch_network_sums_each_orifice_and_closes_mass():
    model=V70EngineeringModel(combustion_mode="reduced")
    branches=(
        {"branch_id":"stage_1","upstream_pressure_pa":1.225e6,"downstream_pressure_pa":1.19e6,
         "upstream_temperature_k":500.0,"discharge_coefficient":0.80,"area_m2":2.0e-5},
        {"branch_id":"stage_2","upstream_pressure_pa":1.215e6,"downstream_pressure_pa":1.19e6,
         "upstream_temperature_k":520.0,"discharge_coefficient":0.78,"area_m2":1.5e-5},
    )
    inputs=OperatingInputs(cooling_bleed_mode="network",cooling_branches=branches)
    out=model.run(inputs)
    assert out["mass_balance"]["branch_count"]==2
    assert len(out["mass_balance"]["branch_results"])==2
    assert out["mass_balance"]["m_bleed"]==pytest.approx(sum(x["mass_flow_kg_s"] for x in out["mass_balance"]["branch_results"]))
    assert abs(out["mass_balance"]["mass_residual_kg_s"])<1e-10
    assert 400.0 < out["diagnostics"]["cooling_air_effective_temperature_k"] < 700.0
    assert out["diagnostics"]["cooling_bleed_model_status"].startswith("PRESSURE_GOVERNED_MULTI_BRANCH")


def test_orifice_upstream_passage_loss_reduces_bleed_flow():
    model=V70EngineeringModel(combustion_mode="reduced")
    base=dict(cooling_bleed_mode="orifice",cooling_discharge_coefficient=0.82,
              cooling_orifice_area_m2=1.0e-4)
    no_loss=model.run(OperatingInputs(**base))
    with_loss=model.run(OperatingInputs(**base,cooling_pressure_loss_pa=15000.0))
    assert with_loss["mass_balance"]["m_bleed"] < no_loss["mass_balance"]["m_bleed"]
    assert with_loss["diagnostics"]["cooling_bleed_pressure_downstream_pa"] < with_loss["diagnostics"]["cooling_bleed_pressure_upstream_pa"]


def test_network_rejects_branch_injected_at_unmodelled_pressure_station():
    model=V70EngineeringModel(combustion_mode="reduced")
    branches=({"branch_id":"wrong_station","upstream_pressure_pa":1.225e6,
        "downstream_pressure_pa":1.0e6,"upstream_temperature_k":500.0,
        "discharge_coefficient":0.8,"area_m2":2.0e-5},)
    with pytest.raises(ValueError,match="mixing station P3"):
        model.run(OperatingInputs(cooling_bleed_mode="network",cooling_branches=branches))
