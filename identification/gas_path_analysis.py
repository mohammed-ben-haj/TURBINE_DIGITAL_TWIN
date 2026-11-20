"""Gas-path parameter identification from synchronized station measurements."""
from __future__ import annotations
import csv, math
from pathlib import Path
import numpy as np
from physics.thermodynamics import FluidThermodynamics as Thermo

REQUIRED = ("T_amb_k", "P_amb_pa", "T2_k", "P2_pa", "T3_k", "P3_pa", "T4_k", "P4_pa")

def analyze_gas_path_csv(csv_path: str | Path) -> dict:
    """Estimate row-wise compressor/turbine isentropic efficiencies and pressure recovery.

    Requires absolute station temperatures (K) and pressures (Pa). It is an
    observation-derived diagnostic using the project's reduced Cp(T) property
    correlations; it is not an OEM map fit or a full Gas Path Analysis solver.
    """
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f); rows = list(reader); fields = set(reader.fieldnames or [])
    missing = set(REQUIRED) - fields
    if missing or len(rows) < 5:
        raise ValueError(f"Need >=5 rows and columns {sorted(REQUIRED)}; missing={sorted(missing)}")
    estimates = {"compressor_efficiency": [], "turbine_efficiency": [], "combustor_pressure_recovery": []}
    for i, row in enumerate(rows, start=2):
        try: v = {k: float(row[k]) for k in REQUIRED}
        except (TypeError, ValueError) as exc: raise ValueError(f"Invalid numeric station data at row {i}") from exc
        if not all(math.isfinite(x) for x in v.values()): raise ValueError(f"Non-finite station data at row {i}")
        if min(v[k] for k in ("T_amb_k", "T2_k", "T3_k", "T4_k")) <= 0 or min(v[k] for k in ("P_amb_pa", "P2_pa", "P3_pa", "P4_pa")) <= 0:
            raise ValueError(f"Non-positive absolute station state at row {i}")
        if not (v["P2_pa"] > v["P_amb_pa"] and v["P3_pa"] > v["P4_pa"] and v["T2_k"] > v["T_amb_k"] and v["T3_k"] > v["T4_k"]):
            raise ValueError(f"Invalid compressor/turbine pressure or temperature ordering at row {i}")
        try:
            t2s = Thermo.temp_from_entropy_air(v["T_amb_k"], v["P2_pa"] / v["P_amb_pa"])
            eta_c = (Thermo.enthalpy_air(t2s)-Thermo.enthalpy_air(v["T_amb_k"])) / (Thermo.enthalpy_air(v["T2_k"])-Thermo.enthalpy_air(v["T_amb_k"]))
            t4s = Thermo.temp_from_entropy_gas(v["T3_k"], v["P3_pa"] / v["P4_pa"])
            eta_t = (Thermo.enthalpy_gas(v["T3_k"])-Thermo.enthalpy_gas(v["T4_k"])) / (Thermo.enthalpy_gas(v["T3_k"])-Thermo.enthalpy_gas(t4s))
        except ValueError as exc: raise ValueError(f"Thermodynamic property-domain failure at row {i}: {exc}") from exc
        recovery = v["P3_pa"] / v["P2_pa"]
        if not (0 < eta_c <= 1.05 and 0 < eta_t <= 1.05 and 0 < recovery <= 1.05):
            raise ValueError(f"Identified parameter outside broad physical screening bounds at row {i}: eta_c={eta_c}, eta_t={eta_t}, recovery={recovery}")
        estimates["compressor_efficiency"].append(eta_c)
        estimates["turbine_efficiency"].append(eta_t)
        estimates["combustor_pressure_recovery"].append(recovery)
    summary = {}
    for name, values in estimates.items():
        a = np.asarray(values, dtype=float)
        summary[name] = {"mean": float(a.mean()), "median": float(np.median(a)), "std": float(a.std(ddof=1)),
                         "min": float(a.min()), "max": float(a.max()), "n": int(a.size)}
    # Spread and correlations are diagnostics of regime coverage, not proof of identifiability.
    matrix = np.column_stack([estimates[k] for k in estimates])
    corr = np.eye(matrix.shape[1], dtype=float)
    if len(rows) > 1:
        stds = matrix.std(axis=0, ddof=1)
        for i in range(matrix.shape[1]):
            for j in range(i + 1, matrix.shape[1]):
                if stds[i] > 0 and stds[j] > 0:
                    corr[i, j] = corr[j, i] = float(np.corrcoef(matrix[:, i], matrix[:, j])[0, 1])
                else:
                    corr[i, j] = corr[j, i] = float("nan")
    return {"n_observations": len(rows), "parameter_estimates": summary,
            "parameter_correlation": {"order": list(estimates), "matrix": [[float(x) if math.isfinite(float(x)) else None for x in row] for row in corr.tolist()]},
            "property_model": "PROJECT_REDUCED_CP_T_CORRELATIONS",
            "status": "MEASUREMENT_DERIVED_ESTIMATES_REVIEW_REQUIRED",
            "limitations": ["Requires calibrated, synchronized absolute station measurements.",
                "Uses reduced air/gas property correlations; composition-dependent properties are not represented.",
                "Efficiency estimates above unity indicate measurement/model inconsistency and are rejected beyond 1.05.",
                "Parameter correlation is a warning indicator, not a formal observability or identifiability proof."]}
