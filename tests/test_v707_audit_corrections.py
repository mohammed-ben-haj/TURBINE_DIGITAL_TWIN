import numpy as np
import pytest
from physics.map_coordinates import corrected_map_coordinates
from calibration.enkf_calibrator import EnsembleKalmanFilterV70
from physics.thermal_network import BladeThermalParameters
from physics.combustion_cantera import CanteraCombustionInput
from safety.fmea_sil2 import PrototypeFaultRuleEvaluator, SensorTelemetry
from diagnostics.life_consumption import LifeConsumptionModel
from calibration.provenance import load_distinct_csv_pair


def test_turbine_corrected_coordinates_use_temperature_and_pressure():
    c = corrected_map_coordinates(speed_rpm=9800, speed_reference_rpm=9800,
        inlet_temperature_k=1600, reference_temperature_k=1400,
        mass_flow_kg_s=30, reference_mass_flow_kg_s=32,
        inlet_pressure_pa=1.2e6, reference_pressure_pa=1.1e6)
    assert c["speed_corr_rel"] == pytest.approx((1400/1600)**0.5)
    assert c["flow_corr_rel"] == pytest.approx((30/32)*(1600/1400)**0.5*(1.1/1.2))


def test_enkf_zero_dt_is_exact_noop_and_does_not_advance_rng():
    a, b = EnsembleKalmanFilterV70(), EnsembleKalmanFilterV70()
    before = a.ensemble.copy()
    a.predict(0)
    np.testing.assert_array_equal(a.ensemble, before)
    a.predict(1); b.predict(1)
    np.testing.assert_array_equal(a.ensemble, b.ensemble)


def test_thermal_model_rejects_nonpositive_stefan_boltzmann():
    p = BladeThermalParameters(1, 500, 100, 1, 100, 1, 0.5, 0)
    with pytest.raises(ValueError): p.validate()


@pytest.mark.parametrize("cells,steps", [(1,1000),(201,1000),(20,99),(20,200001)])
def test_cantera_resource_bounds(cells, steps):
    x = CanteraCombustionInput(5e5,700,0.5,20,pfr_cells=cells,max_steps=steps)
    with pytest.raises(ValueError): x.validate()


def test_fmea_flame_signal_is_normalized():
    guard=PrototypeFaultRuleEvaluator()
    data=SensorTelemetry(330,2,2,10,1.2)
    with pytest.raises(ValueError): guard.evaluate_safety_rules(data)


def test_life_consumption_uses_engineering_yaml_default():
    model=LifeConsumptionModel.from_config()
    assert model.material_name == "CMSX_4_DEMONSTRATION_ONLY"
    assert model.calibrated is False


def test_external_holdout_rejects_same_file_and_byte_identical_files(tmp_path):
    p=tmp_path/"train.csv"; q=tmp_path/"hold.csv"
    p.write_text("mass_flow_kg_s,t3_k,p3_pa,p4_pa\n1,1000,1000000,100000\n",encoding="utf-8")
    with pytest.raises(ValueError,match="same file"):
        load_distinct_csv_pair(p,p,["mass_flow_kg_s","t3_k","p3_pa","p4_pa"])
    q.write_bytes(p.read_bytes())
    with pytest.raises(ValueError,match="byte-identical"):
        load_distinct_csv_pair(p,q,["mass_flow_kg_s","t3_k","p3_pa","p4_pa"])


def test_external_holdout_rejects_duplicate_record_overlap(tmp_path):
    p=tmp_path/"train.csv"; q=tmp_path/"hold.csv"
    head="mass_flow_kg_s,t3_k,p3_pa,p4_pa\n"
    p.write_text(head+"1,1000,1000000,100000\n",encoding="utf-8")
    q.write_text(head+"1.0,1000.0,1000000.0,100000.0\n",encoding="utf-8")
    with pytest.raises(ValueError,match="overlapping"):
        load_distinct_csv_pair(p,q,["mass_flow_kg_s","t3_k","p3_pa","p4_pa"])
