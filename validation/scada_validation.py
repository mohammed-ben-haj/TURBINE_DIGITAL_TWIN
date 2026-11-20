"""Independent, provenance-aware SCADA holdout validation for V70.9.

This module evaluates predictions against measured channels. It does not fit
parameters on holdout data and never labels a synthetic campaign as plant data.
"""
from __future__ import annotations
import csv, math
from datetime import datetime
from pathlib import Path
from statistics import mean
from calibration.provenance import load_distinct_csv_pair
from core.engineering_model import OperatingInputs

INPUT_COLUMNS = (
    "ambient_temperature_k", "ambient_pressure_pa", "air_flow_kg_s",
    "fuel_flow_kg_s", "shaft_speed_rpm", "electrical_load_w",
)
OPTIONAL_INPUT_COLUMNS = ("dt_s", "cooling_pressure_loss_pa")
MEASURED_TO_MODEL = {
    "measured_turbine_power_w": ("turbine", "power_produced"),
    "measured_compressor_power_w": ("compressor", "power_consumed"),
    "measured_exhaust_temperature_k": ("turbine", "T4"),
    "measured_turbine_inlet_temperature_k": ("turbine", "T3"),
    "measured_shaft_speed_rpm": ("shaft", "speed_next_rpm"),
    "measured_cooling_bleed_flow_kg_s": ("mass_balance", "m_bleed"),
    "measured_turbine_mass_flow_kg_s": ("mass_balance", "m_gas_kg_s"),
    "measured_compressor_outlet_temperature_k": ("compressor", "T2"),
    "measured_compressor_outlet_pressure_pa": ("compressor", "P2"),
    "measured_turbine_inlet_pressure_pa": ("turbine", "P3"),
    "measured_turbine_outlet_pressure_pa": ("turbine", "P4"),
    "measured_electrical_available_w": ("shaft", "electrical_available_w"),
    "measured_net_shaft_power_w": ("shaft", "shaft_available_w"),
}


def _read_csv(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        reader=csv.DictReader(f)
        rows=list(reader)
        fields=set(reader.fieldnames or [])
    if not rows:
        raise ValueError(f"SCADA file is empty: {path}")
    missing=set(INPUT_COLUMNS)-fields
    if missing:
        raise ValueError(f"SCADA file missing required inputs: {sorted(missing)}")
    measured=[c for c in MEASURED_TO_MODEL if c in fields]
    if not measured:
        raise ValueError("At least one measured output column is required")
    if "timestamp_utc" not in fields:
        raise ValueError("timestamp_utc column is required for temporal integrity")
    timestamps=[]
    for i,row in enumerate(rows, start=2):
        raw=row.get("timestamp_utc", "").strip()
        try:
            ts=datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except Exception as exc:
            raise ValueError(f"Invalid ISO-8601 timestamp at row {i}: {raw!r}") from exc
        if ts.tzinfo is None:
            raise ValueError(f"Timestamp must include timezone at row {i}")
        timestamps.append(ts)
        for col in INPUT_COLUMNS+tuple(measured):
            try: value=float(row[col])
            except (TypeError,ValueError) as exc: raise ValueError(f"Invalid numeric {col} at row {i}") from exc
            if not math.isfinite(value): raise ValueError(f"Non-finite {col} at row {i}")
    if any(b<=a for a,b in zip(timestamps,timestamps[1:])):
        raise ValueError("SCADA timestamps must be strictly increasing and unique")
    return rows, measured


def validate_scada_holdout(model, train_csv, holdout_csv):
    train_rows, train_measured=_read_csv(train_csv)
    hold_rows, hold_measured=_read_csv(holdout_csv)
    if set(train_measured)!=set(hold_measured):
        raise ValueError("Train and holdout must contain the same measured output channels")
    numeric_overlap_columns=list(INPUT_COLUMNS)+list(train_measured)
    _,_,provenance=load_distinct_csv_pair(train_csv,holdout_csv,numeric_overlap_columns)
    # Train is used only for provenance and possible later calibration; this
    # routine intentionally does not refit model parameters.
    channel_errors={name:[] for name in hold_measured}
    point_results=[]
    configured_defaults = (model.configuration.operating_inputs_kwargs()
                           if hasattr(model, "configuration") else {})
    for row in hold_rows:
        kwargs=dict(configured_defaults)
        kwargs.update({k:float(row[k]) for k in INPUT_COLUMNS})
        if row.get("dt_s", "").strip(): kwargs["dt_s"]=float(row["dt_s"])
        if row.get("cooling_pressure_loss_pa", "").strip(): kwargs["cooling_pressure_loss_pa"]=float(row["cooling_pressure_loss_pa"])
        result=model.run(OperatingInputs(**kwargs),solve_matching=False)
        point={"timestamp_utc":row["timestamp_utc"]}
        for measured in hold_measured:
            section,key=MEASURED_TO_MODEL[measured]
            predicted=float(result[section][key]); observed=float(row[measured])
            error=predicted-observed
            channel_errors[measured].append((observed,predicted,error))
            point[measured]={"measured":observed,"predicted":predicted,"error":error}
        point_results.append(point)
    metrics={}
    for channel,triples in channel_errors.items():
        errors=[x[2] for x in triples]
        observed=[x[0] for x in triples]
        rmse=math.sqrt(mean(e*e for e in errors))
        metrics[channel]={"n":len(errors),"bias":mean(errors),"mae":mean(abs(e) for e in errors),
            "rmse":rmse,"max_abs_error":max(abs(e) for e in errors),
            "rmse_percent_of_mean_abs_measured":100*rmse/max(mean(abs(v) for v in observed),1e-12)}
    return {"version":"V70.9","validation_type":"INDEPENDENT_TIMESTAMPED_SCADA_HOLDOUT",
        "status":"METRICS_COMPUTED_ENGINEERING_REVIEW_REQUIRED",
        "training_rows_not_used_for_holdout_scoring":len(train_rows),
        "holdout_rows":len(hold_rows),"provenance":provenance,
        "channels":metrics,"point_results":point_results,
        "model_calibration_performed":False,
        "limitations":["No parameter fitting is performed by this validator.",
            "Acceptance limits must be defined from the turbine/OEM requirements before reviewing holdout results.",
            "The model must use the same sensor station definitions, units, time alignment and boundary conventions as the SCADA historian."]}
