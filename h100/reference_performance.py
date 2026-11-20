"""H-100 brochure reference curves and bounded interpolation.

The CSV points are manually digitized approximations from the MHI brochure
charts. They are NOT OEM tabulated values and must never be used as SCADA or
as a calibration target with sub-MW accuracy claims.
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CURVES = ROOT / "data/public/MHI_H100/h100_lp_performance_curves_digitized.csv"

class H100ReferenceDomainError(ValueError):
    pass

def load_lp_curves(path=DEFAULT_CURVES) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"variant", "lp_speed_rpm", "load_pct", "shaft_output_mw", "source_status"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"H-100 curve file missing columns: {sorted(missing)}")
    for c in ("lp_speed_rpm", "load_pct", "shaft_output_mw"):
        df[c] = pd.to_numeric(df[c], errors="raise")
    if df[list(required)].isna().any().any():
        raise ValueError("Missing values in required H-100 curve columns")
    if (df["shaft_output_mw"] <= 0).any() or (df["lp_speed_rpm"] <= 0).any():
        raise ValueError("Non-positive speed/output in H-100 reference curves")
    if df.duplicated(["variant", "lp_speed_rpm", "load_pct"]).any():
        raise ValueError("Duplicate H-100 reference coordinate")
    return df.sort_values(["variant", "load_pct", "lp_speed_rpm"]).reset_index(drop=True)

def predict_shaft_output_mw(variant: str, lp_speed_rpm: float, load_pct: float,
                            *, path=DEFAULT_CURVES) -> dict:
    """Bilinear-by-sequential-1D interpolation; refuses extrapolation."""
    speed, load = float(lp_speed_rpm), float(load_pct)
    if not np.isfinite([speed, load]).all():
        raise ValueError("Speed and load must be finite")
    df = load_lp_curves(path)
    sub = df[df.variant == variant]
    if sub.empty:
        raise H100ReferenceDomainError(f"Unknown H-100 curve variant: {variant}")
    loads = np.sort(sub.load_pct.unique())
    if load < loads.min() or load > loads.max():
        raise H100ReferenceDomainError(f"Load {load:g}% outside chart range [{loads.min():g}, {loads.max():g}]%")
    lo = loads[loads <= load].max(); hi = loads[loads >= load].min()
    def at_load(level):
        g = sub[sub.load_pct == level].sort_values("lp_speed_rpm")
        x = g.lp_speed_rpm.to_numpy(float); y = g.shaft_output_mw.to_numpy(float)
        if speed < x.min() or speed > x.max():
            raise H100ReferenceDomainError(
                f"Speed {speed:g} rpm outside {variant} brochure chart range [{x.min():g}, {x.max():g}] rpm")
        return float(np.interp(speed, x, y))
    y0 = at_load(lo)
    y1 = at_load(hi)
    value = y0 if lo == hi else float(y0 + (y1-y0)*(load-lo)/(hi-lo))
    nominal = {"60HZ_3600RPM": {"speed": 3600.0, "power_mw": 107.650},
               "50HZ_3000RPM": {"speed": 3000.0, "power_mw": 119.900}}[variant]
    at_published_nominal = (abs(speed-nominal["speed"]) < 1e-9 and abs(load-100.0) < 1e-9)
    return {
        "variant": variant, "lp_speed_rpm": speed, "load_pct": load,
        "shaft_output_mw_estimated_from_brochure_graph": value,
        "published_mechanical_drive_nominal_output_mw": nominal["power_mw"] if at_published_nominal else None,
        "graph_minus_published_nominal_mw": (value-nominal["power_mw"]) if at_published_nominal else None,
        "status": "APPROXIMATE_GRAPH_REFERENCE_NOT_OEM_TABULATED",
        "source_status": "BROCHURE_GRAPH_DIGITIZED_APPROXIMATE",
        "digitization_uncertainty_mw": "NOT_QUANTIFIED; visual digitization error not provided by OEM",
        "ambient_temperature_c": 15.0,
        "environmental_correction_applied": False,
    }

def apply_environmental_correction(base_output_mw: float, ambient_temperature_c: float,
                                    ambient_pressure_kpa: float, correction_table_path=None) -> dict:
    """Apply only a user/OEM-supplied correction table; never invent a factor."""
    if correction_table_path is None:
        return {"corrected_output_mw": None, "status": "NOT_EVALUATED_NO_H100_CORRECTION_TABLE",
                "base_output_mw": float(base_output_mw),
                "ambient_temperature_c": float(ambient_temperature_c),
                "ambient_pressure_kpa": float(ambient_pressure_kpa)}
    table = pd.read_csv(correction_table_path)
    required = {"ambient_temperature_c", "ambient_pressure_kpa", "power_correction_factor"}
    if required - set(table.columns):
        raise ValueError(f"Correction table requires {sorted(required)}")
    # A full 2D OEM correction surface is required; no extrapolation.
    from scipy.interpolate import LinearNDInterpolator
    pts = table[["ambient_temperature_c", "ambient_pressure_kpa"]].to_numpy(float)
    vals = table.power_correction_factor.to_numpy(float)
    interp = LinearNDInterpolator(pts, vals, fill_value=np.nan)
    factor = float(interp(float(ambient_temperature_c), float(ambient_pressure_kpa)))
    if not np.isfinite(factor) or factor <= 0:
        return {"corrected_output_mw": None, "status": "OUTSIDE_CORRECTION_TABLE_DOMAIN"}
    return {"corrected_output_mw": float(base_output_mw)*factor,
            "power_correction_factor": factor, "status": "USER_OR_OEM_TABLE_APPLIED"}
