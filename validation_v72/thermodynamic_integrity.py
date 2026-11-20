"""Independent numerical consistency checks for the reduced Cp(T) property model.

These checks verify implementation identities (dh/dT=Cp and ds/dT=Cp/T),
monotonicity and inverse round trips. They do NOT establish property accuracy
for a real fuel/product composition or qualify a turbine model.
"""
from __future__ import annotations
import math
from physics.thermodynamics import FluidThermodynamics as Thermo


def _relative_error(actual: float, reference: float) -> float:
    return abs(actual-reference) / max(abs(reference), 1.0)


def audit_fluid(fluid: str, temperatures_k: list[float], pressure_ratios: list[float] | None = None) -> dict:
    key = fluid.strip().lower()
    if key not in {"air", "gas"}:
        raise ValueError("fluid must be 'air' or 'gas'")
    cp = Thermo.cp_air if key == "air" else Thermo.cp_gas
    h = Thermo.enthalpy_air if key == "air" else Thermo.enthalpy_gas
    entropy = Thermo.entropy_integral_air if key == "air" else Thermo.entropy_integral_gas
    inverse_h = Thermo.temp_from_enthalpy_air if key == "air" else Thermo.temp_from_enthalpy_gas
    inverse_s = Thermo.temp_from_entropy_air if key == "air" else Thermo.temp_from_entropy_gas
    r = Thermo.R_AIR if key == "air" else Thermo.R_GAS
    lo, hi = ((200.0, 1400.0) if key == "air" else (300.0, 2200.0))
    temps = [float(t) for t in temperatures_k]
    if not temps or any(not math.isfinite(t) or not lo <= t <= hi for t in temps):
        raise ValueError(f"temperatures must lie in [{lo}, {hi}] K")
    cp_errors, entropy_errors, inverse_errors, entropy_inverse_errors = [], [], [], []
    for t in temps:
        step = min(1e-2, max(1e-4, (hi-lo)*1e-6))
        a, b = max(lo, t-step), min(hi, t+step)
        if b <= a:
            continue
        dh_dt = (h(b)-h(a))/(b-a)
        ds_dt = entropy(a,b)/(b-a)
        cp_errors.append(_relative_error(dh_dt, cp(t)))
        entropy_errors.append(_relative_error(ds_dt, (cp(t)/t)))
        recovered = inverse_h(h(t))
        inverse_errors.append(abs(recovered-t))
        if t > lo + 1e-6 and t < hi - 1e-6:
            pr = 1.2
            t2 = inverse_s(t, pr)
            entropy_residual = (entropy(t,t2) if key == "air" else entropy(t2,t)) - r*math.log(pr)
            entropy_inverse_errors.append(abs(entropy_residual))
    cp_values = [cp(t) for t in temps]
    gamma_values = [c/(c-r) for c in cp_values]
    checks = {
        "cp_positive": all(math.isfinite(v) and v > r for v in cp_values),
        "enthalpy_monotone_sampled": all(h(b) > h(a) for a,b in zip(sorted(temps), sorted(temps)[1:])),
        "gamma_physical_sampled": all(math.isfinite(g) and g > 1.0 for g in gamma_values),
        "dh_dT_matches_cp": max(cp_errors, default=float("inf")) < 2e-5,
        "ds_dT_matches_cp_over_T": max(entropy_errors, default=float("inf")) < 2e-5,
        "enthalpy_inverse_round_trip": max(inverse_errors, default=float("inf")) < 2e-5,
        "entropy_inverse_residual_small": max(entropy_inverse_errors, default=float("inf")) < 2e-4,
    }
    return {
        "fluid": key, "temperature_range_k": [lo, hi], "sample_temperatures_k": temps,
        "max_relative_dh_dT_cp_error": max(cp_errors, default=None),
        "max_relative_ds_dT_cp_over_T_error": max(entropy_errors, default=None),
        "max_enthalpy_inverse_error_k": max(inverse_errors, default=None),
        "max_entropy_inverse_residual_j_kgk": max(entropy_inverse_errors, default=None),
        "cp_range_j_kgk": [min(cp_values), max(cp_values)],
        "gamma_range": [min(gamma_values), max(gamma_values)],
        "checks": checks,
        "status": "IMPLEMENTATION_CONSISTENCY_PASS" if all(checks.values()) else "IMPLEMENTATION_CONSISTENCY_FAIL",
        "scope": "NUMERICAL_IDENTITY_CHECK_ONLY_NOT_PROPERTY_ACCURACY_OR_EXPERIMENTAL_VALIDATION",
    }


def run_integrity_audit() -> dict:
    air = audit_fluid("air", [200, 250, 288.15, 300, 500, 800, 1100, 1400])
    gas = audit_fluid("gas", [300, 400, 700, 900, 1200, 1600, 2000, 2200])
    return {"version": "7.3", "air": air, "gas": gas,
            "overall_status": "IMPLEMENTATION_CONSISTENCY_PASS" if air["status"] == gas["status"] == "IMPLEMENTATION_CONSISTENCY_PASS" else "IMPLEMENTATION_CONSISTENCY_FAIL",
            "industrial_qualification": "NOT_CLAIMED"}
