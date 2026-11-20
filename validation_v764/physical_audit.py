"""Explicit mass-flow, telemetry-quality and uncertainty diagnostics.

All checks are conditional on user-supplied values. No missing H-100 values are
filled with assumptions. These tools assess data/model consistency, not plant accuracy.
"""
from __future__ import annotations
import math
from typing import Mapping, Any


def _number(data: Mapping[str, Any], key: str, *, required: bool = True):
    value = data.get(key)
    if value is None and not required:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{key}: bool is not a numeric measurement")
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{key}: numeric value required")
    if not math.isfinite(value):
        raise ValueError(f"{key}: value must be finite")
    return value


def mass_flow_closure(point: Mapping[str, Any], *, relative_tolerance: float = 0.02) -> dict:
    """Check air+fuel-bleed=HP gas and HP gas+cooling-extraction=LP gas.

    Required keys: air_flow_kg_s, hp_gas_flow_kg_s, lp_gas_flow_kg_s.
    Optional flows default to zero ONLY when explicitly provided as zero;
    omitted optional flows make the corresponding balance NOT_EVALUATED.
    """
    tol = float(relative_tolerance)
    if not math.isfinite(tol) or not 0 <= tol <= 0.2:
        raise ValueError("relative_tolerance must be in [0, 0.2]")
    base = {k: _number(point, k) for k in ("air_flow_kg_s", "hp_gas_flow_kg_s", "lp_gas_flow_kg_s")}
    if any(v <= 0 for v in base.values()):
        raise ValueError("main mass flows must be strictly positive")
    fuel = _number(point, "fuel_flow_kg_s", required=False)
    bleed = _number(point, "compressor_bleed_kg_s", required=False)
    cooling = _number(point, "cooling_injection_kg_s", required=False)
    extraction = _number(point, "lp_extraction_kg_s", required=False)
    checks = {}
    if fuel is not None and bleed is not None:
        if fuel < 0 or bleed < 0:
            raise ValueError("fuel and bleed flows must be non-negative")
        expected = base["air_flow_kg_s"] + fuel - bleed
        residual = base["hp_gas_flow_kg_s"] - expected
        scale = max(abs(expected), abs(base["hp_gas_flow_kg_s"]), 1e-12)
        checks["compressor_to_hp"] = {"expected_kg_s": expected, "measured_or_supplied_kg_s": base["hp_gas_flow_kg_s"], "residual_kg_s": residual, "relative_residual": abs(residual)/scale, "status": "PASS" if abs(residual)/scale <= tol else "FAIL"}
    else:
        checks["compressor_to_hp"] = {"status": "NOT_EVALUATED", "missing": [k for k,v in (("fuel_flow_kg_s",fuel),("compressor_bleed_kg_s",bleed)) if v is None]}
    if cooling is not None and extraction is not None:
        if cooling < 0 or extraction < 0:
            raise ValueError("cooling and extraction flows must be non-negative")
        expected = base["hp_gas_flow_kg_s"] + cooling - extraction
        residual = base["lp_gas_flow_kg_s"] - expected
        scale = max(abs(expected), abs(base["lp_gas_flow_kg_s"]), 1e-12)
        checks["hp_to_lp"] = {"expected_kg_s": expected, "measured_or_supplied_kg_s": base["lp_gas_flow_kg_s"], "residual_kg_s": residual, "relative_residual": abs(residual)/scale, "status": "PASS" if abs(residual)/scale <= tol else "FAIL"}
    else:
        checks["hp_to_lp"] = {"status": "NOT_EVALUATED", "missing": [k for k,v in (("cooling_injection_kg_s",cooling),("lp_extraction_kg_s",extraction)) if v is None]}
    statuses = [v["status"] for v in checks.values()]
    overall = "FAIL" if "FAIL" in statuses else ("PASS" if all(s == "PASS" for s in statuses) else "PARTIAL_NOT_ALL_FLOWS_AVAILABLE")
    return {"checks": checks, "relative_tolerance": tol, "overall_status": overall, "scope": "MASS_CLOSURE_ONLY_NOT_H100_EXPERIMENTAL_VALIDATION"}


def telemetry_quality(rows: list[Mapping[str, Any]], *, timestamp_key: str = "timestamp", required_fields: tuple[str,...] = ()) -> dict:
    """Audit required fields, duplicate/out-of-order timestamps and finite numerics."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("rows must be a non-empty list")
    missing = {k: 0 for k in required_fields}; invalid = {k: 0 for k in required_fields}
    timestamps=[]; duplicates=0; out_of_order=0
    for row in rows:
        for key in required_fields:
            value=row.get(key)
            if value is None or value == "": missing[key]+=1
            else:
                try:
                    if isinstance(value, bool) or not math.isfinite(float(value)): invalid[key]+=1
                except (TypeError, ValueError): invalid[key]+=1
        ts=row.get(timestamp_key)
        if ts is not None:
            timestamps.append(str(ts))
    duplicates=len(timestamps)-len(set(timestamps))
    out_of_order=sum(timestamps[i] < timestamps[i-1] for i in range(1,len(timestamps)))
    return {"rows":len(rows),"required_fields":list(required_fields),"missing_by_field":missing,"invalid_numeric_by_field":invalid,"timestamp_duplicates":duplicates,"timestamp_out_of_order":out_of_order,"status":"PASS" if not any(missing.values()) and not any(invalid.values()) and not duplicates and not out_of_order else "REVIEW_REQUIRED","note":"Timestamp lexical ordering is valid only for normalized ISO-8601 timestamps."}


def propagate_independent_uncertainty(function, inputs: Mapping[str, tuple[float,float]], *, samples: int = 20000, seed: int = 764) -> dict:
    """Seeded Monte Carlo propagation; input tuples are (mean, 1-sigma std)."""
    import random
    if samples < 1000 or samples > 500000:
        raise ValueError("samples must be in [1000, 500000]")
    rng=random.Random(seed); names=list(inputs)
    for name,(mu,sigma) in inputs.items():
        if not math.isfinite(float(mu)) or not math.isfinite(float(sigma)) or sigma < 0:
            raise ValueError(f"invalid uncertainty for {name}")
    values=[]; rejected=0
    for _ in range(samples):
        sample={k:rng.gauss(float(inputs[k][0]),float(inputs[k][1])) for k in names}
        try:
            y=float(function(sample))
            if math.isfinite(y): values.append(y)
            else: rejected+=1
        except (ValueError, ZeroDivisionError, OverflowError): rejected+=1
    if len(values)<0.9*samples:
        status="INSUFFICIENT_VALID_SAMPLES"
    else: status="PROPAGATED_ESTIMATE"
    values.sort()
    def quantile(q): return values[min(len(values)-1,max(0,int(round(q*(len(values)-1)))))] if values else None
    mean=sum(values)/len(values) if values else None
    std=(sum((v-mean)**2 for v in values)/(len(values)-1))**0.5 if len(values)>1 else None
    return {"status":status,"samples_requested":samples,"samples_valid":len(values),"samples_rejected":rejected,"mean":mean,"standard_deviation":std,"p2_5":quantile(.025),"median":quantile(.5),"p97_5":quantile(.975),"seed":seed,"assumption":"Independent Gaussian input uncertainties; user-supplied standard deviations.","scope":"UNCERTAINTY_PROPAGATION_NOT_EMPIRICAL_CONFIDENCE_INTERVAL"}
