"""V7.4 independent equation/units consistency checks for reduced cycle models.

These checks verify internal equations and dimensions. They do not validate OEM
maps, actual plant performance, material life, or safety functions.
"""
from __future__ import annotations
import math
from physics.thermodynamics import FluidThermodynamics as Thermo


def _rel(actual: float, expected: float) -> float:
    return abs(float(actual) - float(expected)) / max(abs(float(expected)), 1.0)


def audit_compressor(compressor, *, T_amb=288.15, P_amb=101325.0,
                     m_air_in=120.0, speed_rpm=3000.0) -> dict:
    out = compressor.compute(T_amb=T_amb, P_amb=P_amb,
                              m_air_in=m_air_in, speed_rpm=speed_rpm)
    h1 = Thermo.enthalpy_air(T_amb)
    h2 = Thermo.enthalpy_air(out["T2"])
    expected = m_air_in * (h2 - h1)
    residual = float(out["power_consumed"]) - expected
    # Corrected-flow coordinates are dimensionless by construction.
    theta = T_amb / 288.15
    delta = P_amb / 101325.0
    expected_n = (speed_rpm / compressor.speed_nominal) / math.sqrt(theta)
    expected_m = (m_air_in * math.sqrt(theta) / delta) / compressor.air_flow_nominal
    checks = {
        "compressor_first_law_closure": _rel(out["power_consumed"], expected) < 1e-10,
        "pressure_ratio_above_one": out["pr_actual"] > 1.0,
        "efficiency_in_physical_interval": 0.0 < out["eff_actual"] <= 1.0,
        "corrected_speed_consistent": _rel(out["N_corr_rel"], expected_n) < 1e-12,
        "corrected_flow_consistent_without_degradation": _rel(out["m_corr_rel"], expected_m) < 1e-12,
    }
    return {"component": "compressor", "power_expected_w": expected,
            "power_model_w": out["power_consumed"], "energy_residual_w": residual,
            "map_domain_status": out["map_domain_status"], "checks": checks,
            "status": "INTERNAL_EQUATION_PASS" if all(checks.values()) else "INTERNAL_EQUATION_FAIL",
            "scope": "MODEL_EQUATION_CONSISTENCY_NOT_OEM_OR_EXPERIMENTAL_VALIDATION"}


def audit_turbine(turbine, *, T3=1400.0, pressure_ratio=12.0,
                  m_gas=32.7) -> dict:
    out = turbine.compute(T3=T3, pr=pressure_ratio, m_gas=m_gas)
    expected = m_gas * (Thermo.enthalpy_gas(T3) - Thermo.enthalpy_gas(out["T4"]))
    residual = float(out["power_produced"]) - expected
    checks = {
        "turbine_first_law_closure": _rel(out["power_produced"], expected) < 1e-10,
        "expansion_temperature_below_inlet": out["T4"] <= T3,
        "efficiency_in_physical_interval": 0.0 < out["eff_actual"] <= 1.0,
        "positive_power_for_positive_flow": m_gas == 0.0 or out["power_produced"] >= 0.0,
    }
    return {"component": "turbine", "power_expected_w": expected,
            "power_model_w": out["power_produced"], "energy_residual_w": residual,
            "map_source": out["map_source"], "checks": checks,
            "status": "INTERNAL_EQUATION_PASS" if all(checks.values()) else "INTERNAL_EQUATION_FAIL",
            "scope": "MODEL_EQUATION_CONSISTENCY_NOT_OEM_OR_EXPERIMENTAL_VALIDATION"}


def audit_stodola(turbine) -> dict:
    r = turbine.stodola_reference
    recovered = turbine.swallow_capacity(r["t3_k"], r["p3_pa"], r["p4_pa"])
    checks = {
        "reference_flow_recovered": _rel(recovered, r["mass_flow_kg_s"]) < 1e-10,
        "positive_coefficient": math.isfinite(turbine.stodola_k) and turbine.stodola_k > 0,
        "pressure_drop_required": r["p3_pa"] > r["p4_pa"],
        "reference_provenance_present": bool(str(r.get("source", "")).strip()),
    }
    return {"component": "turbine_stodola_capacity", "reference": r,
            "stodola_k": turbine.stodola_k, "reference_flow_recovered_kg_s": recovered,
            "checks": checks,
            "status": "INTERNAL_EQUATION_PASS" if all(checks.values()) else "INTERNAL_EQUATION_FAIL",
            "qualification": "NOT_OEM_QUALIFIED_UNLESS_REFERENCE_SOURCE_IS_VERIFIED"}


def audit_shaft(shaft, *, omega_rad_s=314.1592653589793,
                power_turbine_w=1_000_000.0, power_compressor_w=300_000.0,
                electrical_load_w=600_000.0) -> dict:
    out = shaft.torque_balance(omega_rad_s, power_turbine_w,
                               power_compressor_w, electrical_load_w)
    expected_available = shaft.eta_mech * power_turbine_w - power_compressor_w
    expected_demand = electrical_load_w / shaft.eta_gen
    expected_storage = expected_available - expected_demand
    checks = {
        "shaft_available_power_identity": _rel(out["shaft_available_w"], expected_available) < 1e-12,
        "generator_demand_identity": _rel(out["shaft_demand_w"], expected_demand) < 1e-12,
        "rotor_energy_rate_identity": _rel(out["rotor_storage_rate_w"], expected_storage) < 1e-12,
        "torque_times_speed_equals_net_power": _rel(out["net_torque_nm"] * max(omega_rad_s, 0.1), expected_storage) < 1e-12,
    }
    return {"component": "mechanical_shaft", "checks": checks,
            "shaft_available_w": out["shaft_available_w"],
            "shaft_demand_w": out["shaft_demand_w"],
            "rotor_storage_rate_w": out["rotor_storage_rate_w"],
            "status": "INTERNAL_EQUATION_PASS" if all(checks.values()) else "INTERNAL_EQUATION_FAIL"}


def audit_mass_path(*, m_air_kg_s=32.0, bleed_fraction=0.05,
                    m_fuel_kg_s=0.70, m_turbine_kg_s=32.70,
                    tolerance_kg_s=1e-6) -> dict:
    values = (m_air_kg_s, bleed_fraction, m_fuel_kg_s,
              m_turbine_kg_s, tolerance_kg_s)
    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError("Mass-path audit inputs must be finite")
    if m_air_kg_s <= 0 or m_fuel_kg_s < 0 or not 0 <= bleed_fraction < 1 or tolerance_kg_s <= 0:
        raise ValueError("Invalid mass-path audit inputs")
    m_bleed = m_air_kg_s * bleed_fraction
    m_combustor_air = m_air_kg_s - m_bleed
    m_expected_turbine = m_combustor_air + m_fuel_kg_s + m_bleed
    residual = float(m_turbine_kg_s) - m_expected_turbine
    checks = {"air_split_closes": abs(m_air_kg_s - m_combustor_air - m_bleed) <= tolerance_kg_s,
              "turbine_mass_closes": abs(residual) <= tolerance_kg_s}
    return {"component": "cycle_mass_path", "compressor_air_kg_s": m_air_kg_s,
            "combustor_air_kg_s": m_combustor_air, "cooling_bleed_kg_s": m_bleed,
            "fuel_kg_s": m_fuel_kg_s, "expected_turbine_flow_kg_s": m_expected_turbine,
            "configured_turbine_flow_kg_s": m_turbine_kg_s,
            "turbine_mass_residual_kg_s": residual, "tolerance_kg_s": tolerance_kg_s,
            "checks": checks,
            "status": "INTERNAL_EQUATION_PASS" if all(checks.values()) else "INTERNAL_EQUATION_FAIL",
            "scope": "NOMINAL_MASS_CONTINUITY_CHECK_NOT_EXPERIMENTAL_VALIDATION"}


def run_v74_physical_audit(compressor=None, turbine=None, shaft=None) -> dict:
    from physics.compressor import Compressor
    from physics.turbine import Turbine
    from physics.mechanical_shaft import MechanicalShaft
    # Use the repository's nominal engineering.yaml design basis (32 kg/s, 9800 rpm),
    # not the standalone Compressor class's unrelated generic 120 kg/s defaults.
    p3_ref = 12.2 * 101325.0 * 0.96
    p4_ref = 101325.0 * 1.03
    compressor = compressor or Compressor(pressure_ratio=12.2, efficiency=0.86,
        speed_nominal=9800.0, air_flow_nominal=32.0)
    turbine = turbine or Turbine(efficiency=0.89, flow_reference_mass_kg_s=32.7,
        flow_reference_t3_k=1400.0, flow_reference_p3_pa=p3_ref,
        flow_reference_p4_pa=p4_ref, flow_reference_source="V70_DEMO_DESIGN_POINT_NOT_OEM")
    shaft = shaft or MechanicalShaft(inertia=450.0, nominal_speed=9800.0)
    components = [audit_compressor(compressor, m_air_in=32.0, speed_rpm=9800.0),
                  audit_turbine(turbine, T3=1400.0, pressure_ratio=12.0, m_gas=32.7),
                  audit_stodola(turbine), audit_shaft(shaft, omega_rad_s=9800.0*2.0*math.pi/60.0),
                  audit_mass_path()]
    passed = all(c["status"] == "INTERNAL_EQUATION_PASS" for c in components)
    return {"version": "7.4", "design_basis": {"compressor_air_flow_kg_s": 32.0,
            "fuel_flow_kg_s": 0.70, "nominal_turbine_flow_kg_s": 32.70,
            "shaft_speed_rpm": 9800.0, "source": "REPOSITORY_ENGINEERING_YAML_DEMO_DESIGN_POINT"},
            "components": components,
            "overall_status": "INTERNAL_EQUATION_PASS" if passed else "INTERNAL_EQUATION_FAIL",
            "industrial_qualification": "NOT_CLAIMED",
            "limitations": ["OEM compressor/turbine maps not supplied",
                            "Stodola reference remains demo unless provenance is independently verified",
                            "reduced Cp correlations are not a validated combustion-product property package",
                            "nominal mass-path closure does not validate the combustor energy balance"]}
