import pytest
from h100 import H100MechanicalDriveTwin, H100GasPathPoint, H100ThermodynamicCoupler

PROV = {k: "MEASURED" for k in (
    "air_flow_kg_s", "hp_gas_flow_kg_s", "lp_gas_flow_kg_s", "t1_k", "t2_k",
    "t3_hp_in_k", "t4_hp_out_k", "t5_lp_out_k", "process_compressor_power_w")}


def point(**overrides):
    values = dict(air_flow_kg_s=300.0, hp_gas_flow_kg_s=310.0,
                  lp_gas_flow_kg_s=315.0, t1_k=288.15, t2_k=650.0,
                  t3_hp_in_k=1400.0, t4_hp_out_k=1050.0,
                  t5_lp_out_k=750.0, process_compressor_power_w=45e6,
                  provenance=PROV)
    values.update(overrides)
    return H100GasPathPoint(**values)


def make():
    return H100MechanicalDriveTwin("60HZ_3600RPM", hp_inertia_kg_m2=1200,
                                   lp_inertia_kg_m2=900,
                                   initial_hp_speed_rpm=4580,
                                   initial_lp_speed_rpm=3600)


def test_component_power_calculation_and_signs():
    result = H100ThermodynamicCoupler.component_powers(point())
    assert result["compressor_power_w"] > 0
    assert result["hp_turbine_power_w"] > 0
    assert result["lp_turbine_power_w"] > 0
    assert result["process_compressor_power_w"] == 45e6
    assert result["property_model"].endswith("NOT_H100_CALIBRATED")


def test_coupling_advances_both_rotors_and_preserves_energy_closure():
    twin = make()
    result = twin.step_from_gas_path(point(), 0.02)
    assert result["coupling_status"] == "THERMODYNAMIC_STATION_POWER_TO_DUAL_SHAFT_TORQUE"
    assert result["rotor_step"]["hp_rotor"]["energy_balance_relative_residual"] < 1e-12
    assert result["rotor_step"]["lp_rotor"]["energy_balance_relative_residual"] < 1e-12
    assert result["derived_torques_nm"]["hp_turbine"] > 0


def test_provenance_is_mandatory():
    bad = dict(PROV); bad.pop("t3_hp_in_k")
    with pytest.raises(ValueError, match="Provenance"):
        H100ThermodynamicCoupler.component_powers(point(provenance=bad))


def test_nonphysical_temperature_order_rejected():
    with pytest.raises(ValueError, match="détente HP"):
        H100ThermodynamicCoupler.component_powers(point(t4_hp_out_k=1450.0))


def test_standstill_startup_is_not_fabricated():
    twin = H100MechanicalDriveTwin("60HZ_3600RPM", hp_inertia_kg_m2=1200,
                                   lp_inertia_kg_m2=900,
                                   initial_hp_speed_rpm=0,
                                   initial_lp_speed_rpm=3600)
    with pytest.raises(ValueError, match="régime tournant"):
        twin.step_from_gas_path(point(), 0.02)


def test_mechanical_rotor_step_api_still_available_and_unchanged():
    twin = make()
    result = twin.step(0.01, hp_turbine_torque_nm=10000,
                       hp_compressor_torque_nm=9000,
                       lp_turbine_torque_nm=10000,
                       process_compressor_torque_nm=10000)
    assert result["gas_path_coupling"] == "NOT_SOLVED_EXTERNAL_TORQUES_REQUIRED"


def test_optional_mass_streams_are_audited_without_assuming_missing_zero():
    result = H100ThermodynamicCoupler.component_powers(point())
    assert result["mass_flow_closure"]["overall_status"] == "PARTIAL_NOT_ALL_FLOWS_AVAILABLE"
    result = H100ThermodynamicCoupler.component_powers(point(
        fuel_flow_kg_s=11.0, compressor_bleed_kg_s=1.0,
        cooling_injection_kg_s=5.0, lp_extraction_kg_s=0.0,
    ))
    assert result["mass_flow_closure"]["overall_status"] == "PASS"
