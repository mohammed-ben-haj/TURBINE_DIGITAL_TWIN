import math
import numpy as np
import pytest

from core.engineering_model import V70EngineeringModel, OperatingInputs
from physics.thermodynamics import FluidThermodynamics as Thermo
from physics.cooling_bleed import CoolingBleed
from physics.combustion_crn import ReducedOrderCRNEngine, CombustionInput
from materials.durability_models import MaterialDurabilityEvaluator
from calibration.enkf_calibrator import EnsembleKalmanFilterV70
from safety.fmea_sil2 import IndustrialFMEAGuardSIL2, SensorTelemetry, GuardAction


def test_air_enthalpy_round_trip():
    for temp in (250.0, 300.0, 500.0, 900.0, 1300.0):
        h = Thermo.enthalpy_air(temp)
        recovered = Thermo.temp_from_enthalpy_air(h)
        assert recovered == pytest.approx(temp, abs=1e-5)


def test_gas_entropy_expansion_is_cooling():
    t4 = Thermo.temp_from_entropy_gas(1500.0, 10.0)
    assert 300.0 < t4 < 1500.0


def test_bleed_mass_conservation():
    result = CoolingBleed(0.05).compute_mass_balance(32.0, 0.7)
    assert result['m_gas_total'] == pytest.approx(32.7)


def test_reduced_combustion_rejects_invalid_input():
    engine = ReducedOrderCRNEngine()
    with pytest.raises(ValueError):
        engine.solve_wsr_pfr_network(CombustionInput(0.0, 650.0, 0.5, 30.0))


def test_reduced_combustion_output_is_finite():
    out = ReducedOrderCRNEngine().solve_wsr_pfr_network(CombustionInput(12.0, 650.0, 0.7, 30.0))
    assert math.isfinite(out.t_flame_wsr_k)
    assert out.t_exhaust_pfr_k <= out.t_flame_wsr_k
    assert out.nox_ppm_15o2 is None and out.nox_status == "UNAVAILABLE_REDUCED_MODEL_NOT_VALIDATED"
    assert out.co_ppm >= 0


def test_enkf_does_not_change_global_random_state():
    np.random.seed(123)
    expected = np.random.random()
    np.random.seed(123)
    EnsembleKalmanFilterV70(20)
    observed = np.random.random()
    assert observed == expected


def test_enkf_rejects_bad_measurements():
    filt = EnsembleKalmanFilterV70(20)
    with pytest.raises(ValueError):
        filt.update_from_scada(float('nan'), 12.0)


def test_enkf_returns_bounded_estimates():
    filt = EnsembleKalmanFilterV70(30)
    filt.predict(2.0)
    result = filt.update_from_scada(860.0, 11.8)
    assert 0.70 <= result.fouling_factor <= 1.05
    assert 0.70 <= result.wear_factor <= 1.30


def test_material_crack_growth_rejects_invalid_crack_length():
    model = MaterialDurabilityEvaluator('CMSX_4')
    with pytest.raises(ValueError):
        model.compute_crack_growth_rate(100.0, 0.0)


def test_operational_guard_trip_is_not_sil_claim():
    guard = IndustrialFMEAGuardSIL2()
    action, _ = guard.evaluate_safety_rules(SensorTelemetry(380.0, 1.0, 2.0, 10.0, 1.0))
    assert action == GuardAction.PROTECTIVE_TRIP_REQUEST


def test_integrated_model_returns_diagnostics_and_mass_closure():
    result = V70EngineeringModel(combustion_mode='reduced').run(OperatingInputs())
    assert result['mass_balance']['error_pct'] < 1e-6
    assert result['diagnostics']['combustion_model_status'] == 'REDUCED_ORDER_EMPIRICAL_UNCALIBRATED'
    assert math.isfinite(result['turbine']['power_produced'])
    assert result['turbine']['swallow_capacity_kg_s'] > 0


def test_operating_inputs_reject_nonphysical_values():
    with pytest.raises(ValueError):
        V70EngineeringModel(combustion_mode='reduced').run(OperatingInputs(air_flow_kg_s=-1.0))


def test_material_assessment_is_explicitly_uncalibrated():
    from diagnostics.durability_assessment import assess_material_condition
    result = assess_material_condition(
        material_key='CMSX_4', stress_mpa=180.0, metal_temperature_k=1050.0,
        total_strain_range=0.003, crack_length_mm=0.5, stress_range_mpa=80.0,
    )
    assert result['parameter_status'] == 'ILLUSTRATIVE_UNCALIBRATED'
    assert result['creep_rupture_time_hours_estimate'] > 0


def test_guard_rejects_nonfinite_telemetry():
    guard = IndustrialFMEAGuardSIL2()
    with pytest.raises((ValueError, TypeError)):
        guard.evaluate_safety_rules(SensorTelemetry(float('nan'), 1.0, 1.0, 1.0, 1.0))


def test_stodola_capacity_uses_explicit_demo_reference_not_120kg_s():
    model = V70EngineeringModel(combustion_mode='reduced')
    ref = model.turbine.stodola_reference
    cap = model.turbine.swallow_capacity(ref['t3_k'], ref['p3_pa'], ref['p4_pa'])
    assert cap == pytest.approx(ref['mass_flow_kg_s'], rel=1e-12)
    assert ref['source'] == 'V70_DEMO_DESIGN_POINT_NOT_OEM'


def test_cantera_mode_fails_loudly_when_dependency_missing():
    import importlib.util
    if importlib.util.find_spec('cantera') is not None:
        pytest.skip('Cantera is installed; runtime integration test requires a dedicated chemistry run')
    from physics.combustion_cantera import CanteraGRI30CRN
    with pytest.raises(ImportError, match='Cantera est requis'):
        CanteraGRI30CRN('gri30.yaml')



def test_reduced_matching_solver_closes_capacity_and_shaft_power():
    model = V70EngineeringModel(combustion_mode='reduced')
    result = model.run(OperatingInputs(), solve_matching=True)
    assert result['matching_solver']['status'] == 'COUPLED_CLOSURE_CONVERGED_NOT_OEM_VALIDATED'
    assert result['matching_solver']['unknowns'] == ['air_flow_kg_s', 'shaft_speed_rpm']
    assert result['matching_solver']['capacity_residual_relative'] <= 0.005
    assert result['matching_solver']['shaft_power_residual_relative_to_load'] <= 0.01
    assert abs(result['shaft']['rotor_storage_rate_w']) <= 0.01 * OperatingInputs().electrical_load_w
    assert result['mass_balance']['error_pct'] < 1e-6


def test_reduced_cooling_bleed_is_reintroduced_and_enthalpy_mixed():
    result = V70EngineeringModel(combustion_mode='reduced').run(OperatingInputs())
    mix = result['combustion']['cooling_mixing']
    assert result['mass_balance']['m_gas_kg_s'] == pytest.approx(32.7)
    assert mix['temperature_k'] < result['combustion']['t_exhaust_pfr_k']


def test_cantera_gri30_runtime_smoke_when_installed():
    import importlib.util
    if importlib.util.find_spec('cantera') is None:
        pytest.skip('Cantera is not installed in this environment')
    from physics.combustion_cantera import CanteraGRI30CRN, CanteraCombustionInput
    engine = CanteraGRI30CRN('gri30.yaml')
    out = engine.solve(CanteraCombustionInput(
        p_in_pa=5.0 * 101325.0, t_in_k=750.0,
        mass_flow_fuel_kg_s=0.5, mass_flow_air_kg_s=20.0,
        v_wsr_m3=0.045, v_pfr_m3=0.12, pfr_cells=4,
        primary_air_fraction=0.30,
    ))
    assert 300.0 < out.t_wsr_k < 3000.0
    assert 300.0 < out.t_pfr_out_k < 3000.0
    assert out.no_ppm_dry >= 0.0 and out.co_ppm_dry >= 0.0
    assert out.residence_time_wsr_s > 0.0 and out.residence_time_pfr_s > 0.0
    assert max(out.element_balance_relative_error.values()) < 1e-6
    assert out.energy_residual_pct < 0.1
    mixed = engine.mix_cooling_air(
        hot_temperature_k=out.t_pfr_out_k, pressure_pa=5.0 * 101325.0,
        hot_mass_flow_kg_s=20.5, hot_mass_fractions=out.species_mass_fractions,
        cooling_air_mass_flow_kg_s=1.0, cooling_air_temperature_k=750.0,
    )
    assert abs(mixed['mass_residual_kg_s']) < 1e-12
    assert abs(mixed['energy_residual_w']) < 1e-5
    from physics.turbine import Turbine
    expansion = Turbine().compute_cantera(
        mechanism='gri30.yaml', T3=mixed['temperature_k'], P3=5.0 * 101325.0,
        P4=1.1 * 101325.0, m_gas=mixed['mass_flow_kg_s'],
        mass_fractions=mixed['mass_fractions'],
    )
    assert expansion['T4'] < mixed['temperature_k']
    assert expansion['power_produced'] > 0.0


def test_stodola_fit_uses_multiple_independent_points(tmp_path):
    from calibration.fit_stodola import fit_stodola_csv
    p=tmp_path/"turbine.csv"
    p.write_text("mass_flow_kg_s,t3_k,p3_pa,p4_pa\n32,1400,1200000,110000\n33,1450,1250000,110000\n34,1500,1300000,110000\n",encoding="utf-8")
    r=fit_stodola_csv(p)
    assert r["n_points"] == 3
    assert r["stodola_k"] > 0
    assert r["flow_rmse_percent"] < 1.0


def test_compressor_map_csv_refuses_extrapolation(tmp_path):
    from calibration.map_calibration import load_compressor_map
    p=tmp_path/"compressor.csv"
    p.write_text("corrected_speed_rel,corrected_flow_rel,pressure_ratio,efficiency\n0.8,0.8,8,0.80\n0.8,1.0,7,0.82\n1.0,0.8,12,0.84\n1.0,1.0,11,0.86\n",encoding="utf-8")
    m=load_compressor_map(p)
    pr,eta=m.evaluate(0.9,0.9)
    assert 1 < pr < 13 and 0 < eta <= 1
    with pytest.raises(ValueError,match="outside"):
        m.evaluate(1.5,1.5)


def test_material_calibration_regressions_from_test_csv(tmp_path):
    from calibration.material_calibration import fit_larson_miller_csv, fit_paris_csv
    creep=tmp_path/"creep.csv"
    rows=["stress_mpa,temperature_k,rupture_time_hours"]
    for stress,temp in [(100,900),(120,950),(150,1000),(180,1050),(220,1100),(260,1150)]:
        logt=1000*(32.5-4.8*math.log10(stress))/temp-20.0
        rows.append(f"{stress},{temp},{10**logt}")
    creep.write_text("\n".join(rows),encoding="utf-8")
    fit=fit_larson_miller_csv(creep)
    assert fit["n"] == 6 and fit["log10_time_rmse"] < 1e-5
    paris=tmp_path/"paris.csv"
    rows=["delta_k_mpa_sqrt_m,da_dn_m_per_cycle"]
    for dk in (5,7,9,12,15,18): rows.append(f"{dk},{1.8e-11*dk**3.2}")
    paris.write_text("\n".join(rows),encoding="utf-8")
    pfit=fit_paris_csv(paris)
    assert pfit["m"] == pytest.approx(3.2,abs=1e-10)


def test_material_assessment_reports_per_law_calibration_status():
    from diagnostics.durability_assessment import assess_material_condition
    r=assess_material_condition(material_key="CMSX_4",stress_mpa=180,metal_temperature_k=1050,
        total_strain_range=0.003,crack_length_mm=0.5,stress_range_mpa=80,
        creep_calibration={"A":32.5,"B":4.8,"C":21.5})
    assert r["law_calibration_status"]["creep"] == "CALIBRATED_TO_SUPPLIED_TEST_DATA"
    assert r["law_calibration_status"]["lcf"] == "ILLUSTRATIVE_UNCALIBRATED"


def test_manson_coffin_calibration_from_strain_life_tests(tmp_path):
    from calibration.material_calibration import fit_manson_coffin_csv
    E0=130.0; sf=1450.0; ef=0.45; b=-0.065; c=-0.58
    rows=["temperature_k,total_strain_range,cycles_to_failure"]
    for temp in (850,900,950,1000):
        E=E0*1000*(1-3.5e-4*(temp-298.15))
        for nf in (100,500,2000,10000,50000):
            n2=2*nf
            strain=2*((sf/E)*(n2**b)+ef*(n2**c))
            rows.append(f"{temp},{strain},{nf}")
    p=tmp_path/"lcf.csv"; p.write_text("\n".join(rows),encoding="utf-8")
    fit=fit_manson_coffin_csv(p,E0)
    assert fit["n"] == 20
    assert fit["b_elastic_exp"] < 0 and fit["c_plastic_exp"] < 0
    assert fit["log_strain_rmse"] < 1e-5


def test_turbine_efficiency_map_interpolates_inside_3d_hull(tmp_path):
    from calibration.map_calibration import load_turbine_map
    p=tmp_path/"turbine.csv"
    p.write_text("corrected_speed_rel,expansion_pressure_ratio,corrected_flow_rel,efficiency\n0.8,8,0.8,0.84\n0.8,10,1.0,0.85\n1.0,8,1.0,0.86\n1.0,10,0.8,0.87\n1.0,9,1.0,0.88\n",encoding="utf-8")
    m=load_turbine_map(p)
    eta=m.evaluate(0.9,9.0,0.9)
    assert 0 < eta <= 1
    with pytest.raises(ValueError,match="outside"):
        m.evaluate(1.5,12.0,1.5)


def test_model_accepts_independent_stodola_calibration_csv(tmp_path):
    p=tmp_path/"turbine_points.csv"
    p.write_text("mass_flow_kg_s,t3_k,p3_pa,p4_pa\n30,1300,1100000,105000\n32,1400,1200000,110000\n34,1500,1300000,115000\n",encoding="utf-8")
    model=V70EngineeringModel(combustion_mode="reduced")
    report=model.calibrate_stodola_from_csv(p)
    assert report["n_points"] == 3
    assert model.turbine.stodola_reference["source"] == "SUPPLIED_MEASURED_OR_OEM_TRAINING_CSV"
    assert model.turbine.stodola_reference["calibration_status"] == "TRAIN_FIT_ONLY_HOLDOUT_NOT_PROVIDED"
    assert model.turbine.stodola_k == pytest.approx(report["stodola_k"])


def test_integrated_balance_audit_is_attached_to_every_simulation():
    result = V70EngineeringModel(combustion_mode="reduced").run(OperatingInputs())
    audit = result["validation"]["balance_audit"]
    assert audit["overall_status"] == "INTERNAL_CONSISTENCY_PASS"
    assert audit["mass"]["status"] == "INTERNAL_CONSISTENCY_PASS"
    assert audit["shaft"]["status"] == "INTERNAL_CONSISTENCY_PASS"
    assert result["diagnostics"]["shaft_balance_status"] == "INTERNAL_CONSISTENCY_PASS"
    assert result["validation"]["experimental_validation_status"] == "NOT_PERFORMED_NO_PLANT_DATA"


def test_balance_auditor_detects_mass_and_shaft_nonclosure():
    from validation.balances import BalanceAuditor
    audit = BalanceAuditor().audit_operating_point(
        m_air=10, m_fuel=1, m_gas=10.5, shaft_available_w=2e6,
        shaft_demand_w=1e6, rotor_storage_rate_w=0.5e6,
        mass_tolerance_pct=0.05, shaft_tolerance_w=100.0)
    assert audit["mass"]["status"] == "INTERNAL_CONSISTENCY_FAIL"
    assert audit["shaft"]["status"] == "INTERNAL_CONSISTENCY_FAIL"
    assert audit["overall_status"] == "INTERNAL_CONSISTENCY_FAIL"


def test_stodola_holdout_uses_training_subset_only(tmp_path):
    from calibration.holdout_validation import validate_stodola_holdout
    p = tmp_path / "measured.csv"
    rows = ["mass_flow_kg_s,t3_k,p3_pa,p4_pa"]
    for i in range(10):
        t = 1300 + i * 15
        p3 = 1.10e6 + i * 18000
        p4 = 105000 + i * 500
        m = 32.0 * p3 / math.sqrt(t) * math.sqrt(1 - (p4/p3)**2) / (1.10e6 / math.sqrt(1300) * math.sqrt(1-(105000/1.10e6)**2))
        rows.append(f"{m},{t},{p3},{p4}")
    p.write_text("\n".join(rows), encoding="utf-8")
    report = validate_stodola_holdout(p, holdout_fraction=0.2, seed=7)
    assert report["n_train"] == 8 and report["n_holdout"] == 2
    assert report["holdout_rmse_percent"] < 1e-8


def test_reduced_mode_reports_component_energy_residuals_without_claiming_validation():
    result = V70EngineeringModel(combustion_mode="reduced").run(OperatingInputs())
    energy = result["validation"]["component_energy_audit"]
    assert energy["status"] == "INTERNAL_CONSISTENCY_ONLY_NOT_EXPERIMENTAL_VALIDATION"
    assert energy["numerical_closure_status"] == "INTERNAL_CONSISTENCY_PASS"
    assert energy["combustor"]["residual_pct"] < 0.1
    assert energy["cooling_mixing"]["residual_pct"] < 0.1
    for component in ("compressor", "combustor", "turbine"):
        assert math.isfinite(energy[component]["residual_w"])
        assert energy[component]["residual_pct"] >= 0


def test_cantera_mode_does_not_mix_reduced_and_cantera_enthalpy_models(monkeypatch):
    import pytest
    from core import engineering_model as core_module
    class FakeCanteraOutput:
        t_pfr_out_k = 1450.0
        species_mass_fractions = {"N2": 1.0}
        warnings = []
        def to_dict(self): return {"t_pfr_out_k": self.t_pfr_out_k}
    class FakeCantera:
        def __init__(self, mechanism): pass
        def solve(self, inputs): return FakeCanteraOutput()
        def mix_cooling_air(self, **kwargs):
            return {"temperature_k": 1300.0, "mass_flow_kg_s": kwargs["hot_mass_flow_kg_s"]+kwargs["cooling_air_mass_flow_kg_s"], "mass_fractions": {"N2": 1.0}}
    class FakeTurbine:
        def __init__(self, **kwargs): self.stodola_reference = {"mass_flow_kg_s": 32.7, "source": "test"}
        def compute_cantera(self, **kwargs): return {"T4": 800.0, "power_produced": 1.0e7, "map_source": "test"}
        def swallow_capacity(self, *args): return 32.7
    monkeypatch.setattr(core_module, "CanteraGRI30CRN", FakeCantera)
    monkeypatch.setattr(core_module, "Turbine", FakeTurbine)
    model = core_module.V70EngineeringModel(combustion_mode="cantera")
    out = model.run(core_module.OperatingInputs())
    assert out["validation"]["component_energy_audit"]["status"].startswith("NOT_COMPUTED_CANtera")


def test_reduced_combustor_closes_first_law_without_arbitrary_temperature_drop():
    model=V70EngineeringModel(combustion_mode="reduced")
    result=model.run(OperatingInputs())
    audit=result["validation"]["component_energy_audit"]["combustor"]
    assert audit["residual_pct"] < 0.1
    assert result["combustion"]["t_exhaust_pfr_k"] == pytest.approx(result["combustion"]["t_flame_wsr_k"])


def test_reduced_combustor_rejects_unmodelled_rich_operation():
    from physics.combustion_crn import ReducedOrderCRNEngine, CombustionInput
    with pytest.raises(ValueError,match="not calibrated for rich combustion"):
        ReducedOrderCRNEngine().solve_wsr_pfr_network(
            CombustionInput(12.0,700.0,2.0,10.0))


def test_compressor_illustrative_map_rejects_out_of_domain_instead_of_clipping():
    from physics.compressor import Compressor
    c=Compressor(pressure_ratio=12.2,efficiency=0.86,speed_nominal=9800,air_flow_nominal=32)
    with pytest.raises(ValueError,match="outside illustrative compressor-map domain"):
        c.compute(m_air_in=50.0,speed_rpm=9800.0)


def test_compressor_degradation_factor_is_not_silently_clamped():
    from physics.compressor import Compressor
    c=Compressor(pressure_ratio=12.2,efficiency=0.86,speed_nominal=9800,air_flow_nominal=32)
    with pytest.raises(ValueError,match="degradation factors"):
        c.compute(m_air_in=32.0,speed_rpm=9800.0,degradation_factor=1.2)


def test_turbine_degradation_factor_is_not_silently_clamped():
    from physics.turbine import Turbine
    with pytest.raises(ValueError,match="degradation factor"):
        Turbine().compute(T3=1400.0,pr=10.0,m_gas=32.0,degradation_factor=1.2)


def test_shaft_exact_energy_step_closes_rotor_storage():
    from physics.mechanical_shaft import MechanicalShaft
    shaft=MechanicalShaft(inertia=450.0,nominal_speed=9800.0)
    speed0=9800.0; dt=0.1; omega0=speed0*2*math.pi/60
    p_t=20e6; p_c=10e6; p_load=5e6
    b=shaft.torque_balance(omega0,p_t,p_c,p_load)
    speed1,_=shaft.compute_speed_next(speed0,p_t,p_c,p_load,dt)
    omega1=speed1*2*math.pi/60
    discrete=0.5*shaft.inertia*(omega1**2-omega0**2)/dt
    assert discrete == pytest.approx(b["shaft_available_w"]-b["shaft_demand_w"],rel=1e-10)


def test_regime_campaign_is_explicitly_not_experimental_validation():
    from validation.regime_campaign import run_regime_campaign
    report=run_regime_campaign(combustion_mode="reduced",solve_matching=True)
    assert report["n_regimes"] == 7
    assert report["n_errors"] == 0
    assert report["campaign_type"] == "SYNTHETIC_MODEL_REGIME_SWEEP_NOT_EXPERIMENTAL_VALIDATION"
    assert report["n_converged"] >= 4


def test_stodola_external_holdout_is_not_used_for_training(tmp_path):
    from calibration.holdout_validation import validate_stodola_external_holdout
    train=tmp_path/"train.csv"; hold=tmp_path/"hold.csv"
    header="mass_flow_kg_s,t3_k,p3_pa,p4_pa\n"
    def row(t,p3,p4,k=1.1e-3):
        import math
        f=p3/math.sqrt(t)*math.sqrt(1-(p4/p3)**2)
        return f"{k*f},{t},{p3},{p4}\n"
    train.write_text(header+row(1300,1.1e6,105000)+row(1400,1.2e6,110000)+row(1500,1.3e6,115000),encoding="utf-8")
    hold.write_text(header+row(1450,1.25e6,112000),encoding="utf-8")
    result=validate_stodola_external_holdout(train,hold)
    assert result["n_train"] == 3 and result["n_holdout"] == 1
    assert result["holdout_rmse_percent"] < 1e-8
    assert result["method"] == "EXTERNAL_HOLDOUT_TRAIN_ONLY_FIT"


def test_compressor_map_external_holdout_scores_only_in_domain_points(tmp_path):
    from calibration.map_calibration import validate_performance_map_holdout
    train=tmp_path/"compressor_train.csv"; hold=tmp_path/"compressor_holdout.csv"
    train.write_text(
        "corrected_speed_rel,corrected_flow_rel,pressure_ratio,efficiency\n"
        "0.8,0.8,8.0,0.80\n0.8,1.0,7.0,0.82\n"
        "1.0,0.8,12.0,0.84\n1.0,1.0,11.0,0.86\n",encoding="utf-8")
    hold.write_text("corrected_speed_rel,corrected_flow_rel,pressure_ratio,efficiency\n0.9,0.9,9.5,0.83\n",encoding="utf-8")
    result=validate_performance_map_holdout(train,hold,kind="compressor")
    assert result["n_train_map_points"] == 4 and result["n_holdout"] == 1
    assert result["status"] == "EXTERNAL_HOLDOUT_METRICS_ONLY_ENGINEERING_ACCEPTANCE_REQUIRED"


def test_performance_map_rejects_rank_deficient_training_points(tmp_path):
    from calibration.map_calibration import load_compressor_map
    p=tmp_path/"line_map.csv"
    p.write_text(
        "corrected_speed_rel,corrected_flow_rel,pressure_ratio,efficiency\n"
        "0.8,0.8,8.0,0.80\n0.9,0.9,9.0,0.82\n"
        "1.0,1.0,10.0,0.84\n1.1,1.1,11.0,0.86\n",encoding="utf-8")
    with pytest.raises(ValueError,match="span a 2D"):
        load_compressor_map(p)


def test_model_stodola_calibration_uses_external_holdout_without_refitting_it(tmp_path):
    train=tmp_path/"train.csv"; hold=tmp_path/"hold.csv"
    header="mass_flow_kg_s,t3_k,p3_pa,p4_pa\n"
    def row(t,p3,p4,k=1.05e-3):
        f=p3/math.sqrt(t)*math.sqrt(1-(p4/p3)**2)
        return f"{k*f},{t},{p3},{p4}\n"
    train.write_text(header+row(1300,1.1e6,105000)+row(1400,1.2e6,110000)+row(1500,1.3e6,115000),encoding="utf-8")
    hold.write_text(header+row(1450,1.25e6,112000),encoding="utf-8")
    model=V70EngineeringModel(combustion_mode="reduced")
    report=model.calibrate_stodola_from_csv(train,holdout_csv_path=hold)
    assert report["status"] == "TRAIN_FIT_WITH_SEPARATE_HOLDOUT_METRICS_REVIEW_REQUIRED"
    assert model.turbine.stodola_reference["source"] == "MEASURED_OR_OEM_TRAIN_PLUS_SEPARATE_HOLDOUT"
    assert report["external_holdout"]["n_holdout"] == 1


def test_illustrative_compressor_pressure_ratio_falls_as_corrected_flow_rises():
    from physics.compressor import Compressor
    c=Compressor(pressure_ratio=12.2,efficiency=0.86,speed_nominal=9800,air_flow_nominal=32)
    pr_low,_=c._get_map_performance(1.0,0.8)
    pr_high,_=c._get_map_performance(1.0,1.2)
    assert pr_low > pr_high


def test_v706_yaml_configuration_is_loaded_and_validated():
    from core.configuration import load_configuration
    cfg=load_configuration()
    assert cfg.version == "7.5.0"
    assert cfg.compressor_pressure_ratio == 12.2
    assert cfg.compressor_nominal_air_flow_kg_s == 32.0
    assert cfg.combustion_mode == "cantera"
    assert cfg.operating_inputs_kwargs()["pfr_cells"] == 20


def test_v706_model_factory_uses_yaml_parameters_without_changing_physics():
    from core.engineering_model import V70EngineeringModel
    model=V70EngineeringModel.from_config(combustion_mode="reduced")
    assert model.compressor.pr == 12.2
    assert model.compressor.eff == 0.86
    assert model.turbine.eff == 0.89
    assert model.bleed.bleed_ratio == 0.05
    assert model.shaft.inertia == 450.0
    assert model.combustion_mode == "reduced"


def test_v706_configuration_rejects_invalid_efficiency(tmp_path):
    import yaml
    from pathlib import Path
    from core.configuration import load_configuration
    source=Path(__file__).resolve().parents[1]/"config"/"engineering.yaml"
    data=yaml.safe_load(source.read_text(encoding="utf-8"))
    data["model"]["compressor"]["efficiency"]=1.2
    target=tmp_path/"invalid.yaml"
    target.write_text(yaml.safe_dump(data),encoding="utf-8")
    with pytest.raises(ValueError,match="efficiencies"):
        load_configuration(str(target))
