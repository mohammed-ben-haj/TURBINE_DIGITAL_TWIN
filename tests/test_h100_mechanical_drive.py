import pytest
from h100.mechanical_drive import (
    H100MechanicalDriveTwin, H100_VARIANTS, H100_ARCHITECTURE, ISO_REFERENCE,
)


def make(variant="60HZ_3600RPM", **kwargs):
    return H100MechanicalDriveTwin(variant, hp_inertia_kg_m2=1200.0,
                                   lp_inertia_kg_m2=900.0, **kwargs)


def test_public_variant_ratings_and_derived_lp_torque():
    a = make("60HZ_3600RPM").reference_point()
    b = make("50HZ_3000RPM").reference_point()
    assert a["rated_output_kw"] == 107650.0
    assert b["rated_output_kw"] == 119900.0
    assert a["lp_rated_torque_kNm_derived"] == pytest.approx(285.5, rel=2e-3)
    assert b["lp_rated_torque_kNm_derived"] == pytest.approx(381.8, rel=2e-3)
    assert a["hp_rated_speed_rpm"] == 4580.0
    assert a["hp_rated_speed_status"].startswith("PUBLISHED_MHI_H100_SERIES")
    assert "lp_rated_torque_kNm_derived" in a
    assert "lp_torque_status" in a


def test_only_brochure_supported_architecture_is_encoded():
    assert H100_ARCHITECTURE["number_of_shafts"] == 2
    assert H100_ARCHITECTURE["compressor_stages"] == 17
    assert H100_ARCHITECTURE["combustor_cans"] == 10
    assert H100_ARCHITECTURE["turbine_total_stages"] == 4
    assert H100_ARCHITECTURE["hp_turbine_stages"] == 2
    assert H100_ARCHITECTURE["lp_turbine_stages"] == 2
    assert H100_ARCHITECTURE["hp_turbine_air_cooled_stages"] == [1, 2]
    assert H100_ARCHITECTURE["lp_turbine_air_cooled_nozzle_reference"] == 3
    assert "lp_power_turbine_stages" not in H100_ARCHITECTURE
    assert ISO_REFERENCE["ambient_pressure_kpa"] == 101.3
    assert ISO_REFERENCE["ambient_temperature_c"] == 15.0
    assert ISO_REFERENCE["relative_humidity_pct"] == 60.0
    for spec in H100_VARIANTS.values():
        assert "exhaust_flow_kg_s" not in spec
        assert "exhaust_temperature_c" not in spec


def test_two_rotors_integrate_independently_and_close_energy():
    twin = make(initial_hp_speed_rpm=4100, initial_lp_speed_rpm=3600)
    before_hp, before_lp = twin.hp.speed_rpm, twin.lp.speed_rpm
    out = twin.step(0.1, hp_turbine_torque_nm=20000, hp_compressor_torque_nm=10000,
                    lp_turbine_torque_nm=30000, process_compressor_torque_nm=30000)
    assert out["hp_rotor"]["speed_after_rpm"] > before_hp
    assert out["lp_rotor"]["speed_after_rpm"] == pytest.approx(before_lp)
    assert out["lp_speed_range_status"] == "WITHIN_PUBLISHED_RANGE"
    assert out["hp_rotor"]["energy_balance_relative_residual"] < 1e-12
    assert out["lp_rotor"]["energy_balance_relative_residual"] < 1e-12


def test_lp_range_is_reported_not_clamped():
    twin = make(initial_lp_speed_rpm=3800)
    out = twin.step(0.01, hp_turbine_torque_nm=0, hp_compressor_torque_nm=0,
                    lp_turbine_torque_nm=0, process_compressor_torque_nm=0)
    assert out["lp_rotor"]["speed_after_rpm"] == pytest.approx(3800)
    assert out["lp_speed_range_status"] == "OUTSIDE_PUBLISHED_RANGE"


def test_zero_speed_and_negative_acceleration_do_not_reverse_rotor():
    twin = make(initial_lp_speed_rpm=0)
    out = twin.step(1.0, hp_turbine_torque_nm=0, hp_compressor_torque_nm=0,
                    lp_turbine_torque_nm=0, process_compressor_torque_nm=10)
    assert out["lp_rotor"]["speed_after_rpm"] == 0
    assert out["lp_rotor"]["angular_displacement_rad"] == 0


def test_braking_to_stop_closes_kinetic_energy_balance():
    twin = make(initial_lp_speed_rpm=100)
    out = twin.step(10.0, hp_turbine_torque_nm=0, hp_compressor_torque_nm=0,
                    lp_turbine_torque_nm=0, process_compressor_torque_nm=1000)
    lp = out["lp_rotor"]
    assert lp["speed_after_rpm"] == 0
    assert lp["energy_balance_relative_residual"] < 1e-12
    assert lp["angular_displacement_rad"] > 0


def test_invalid_inputs_and_missing_inertia_rejected():
    with pytest.raises(TypeError):
        H100MechanicalDriveTwin("60HZ_3600RPM", lp_inertia_kg_m2=1)
    with pytest.raises(ValueError):
        H100MechanicalDriveTwin("wrong", hp_inertia_kg_m2=1, lp_inertia_kg_m2=1)
    twin = make()
    with pytest.raises(ValueError):
        twin.step(0, hp_turbine_torque_nm=0, hp_compressor_torque_nm=0,
                  lp_turbine_torque_nm=0, process_compressor_torque_nm=0)


def test_invalid_lp_sample_does_not_partially_advance_hp_rotor():
    twin = make()
    before = twin.hp.speed_rpm
    with pytest.raises(ValueError):
        twin.step(0.1, hp_turbine_torque_nm=1000, hp_compressor_torque_nm=0,
                  lp_turbine_torque_nm=0, process_compressor_torque_nm=-1)
    assert twin.hp.speed_rpm == pytest.approx(before)
