import math
import pytest
from physics.mechanical_shaft import MechanicalShaft
from physics.compressor import Compressor
from physics.turbine import Turbine
from validation_v72.thermodynamic_integrity import audit_fluid, run_integrity_audit


def test_thermodynamic_integrity_air_and_gas():
    report = run_integrity_audit()
    assert report["overall_status"] == "IMPLEMENTATION_CONSISTENCY_PASS"
    assert report["industrial_qualification"] == "NOT_CLAIMED"


def test_thermodynamic_audit_rejects_out_of_range_temperature():
    with pytest.raises(ValueError, match="temperatures must lie"):
        audit_fluid("air", [150.0])


@pytest.mark.parametrize("kwargs", [
    {"inertia": float("nan")}, {"nominal_speed": float("inf")},
    {"eta_mech": float("nan")}, {"eta_gen": float("inf")},
])
def test_shaft_rejects_non_finite_configuration(kwargs):
    with pytest.raises(ValueError):
        MechanicalShaft(**kwargs)


def test_shaft_rejects_negative_angular_speed_in_torque_balance():
    shaft = MechanicalShaft()
    with pytest.raises(ValueError, match="non physiques"):
        shaft.torque_balance(-1.0, 100.0, 20.0, 10.0)


def test_compressor_rejects_non_finite_inputs():
    with pytest.raises(ValueError, match="non finis"):
        Compressor(pressure_ratio=float("nan"))
    with pytest.raises(ValueError, match="non finies"):
        Compressor().compute(T_amb=float("nan"))


def test_turbine_rejects_non_finite_parameters():
    with pytest.raises(ValueError):
        Turbine(efficiency=float("nan"))
    with pytest.raises(ValueError):
        Turbine(flow_reference_mass_kg_s=float("inf"))
