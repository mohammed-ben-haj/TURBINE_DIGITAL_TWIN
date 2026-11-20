"""SMART-GTPP adapter. Does not infer units or fabricate unmeasured turbine states."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

FEATURES = ["AT", "AP", "DF", "CH", "GP", "CPR", "CPD", "TTXM"]
TARGET = "EP"
EXPECTED = FEATURES + [TARGET]
# Descriptions only. Unit strings intentionally unresolved pending source data dictionary.
VARIABLES = {
    "AT": "ambient temperature", "AP": "atmospheric pressure", "DF": "grid/electrical frequency",
    "CH": "humidity-related parameter", "GP": "fuel-gas pressure", "CPR": "compressor pressure ratio",
    "CPD": "compressor discharge pressure", "TTXM": "average turbine exhaust temperature",
    "EP": "active electrical power (target)"
}

def load_dataset(path):
    path=Path(path)
    frame=pd.read_csv(path)
    if list(frame.columns) != EXPECTED:
        missing=sorted(set(EXPECTED)-set(frame.columns)); extra=sorted(set(frame.columns)-set(EXPECTED))
        raise ValueError(f"Unexpected SMART-GTPP schema; missing={missing}, extra={extra}")
    frame=frame.apply(pd.to_numeric, errors="coerce")
    if frame.isna().any().any():
        raise ValueError("Dataset contains missing/non-numeric values after parsing")
    if not __import__("numpy").isfinite(frame.to_numpy(dtype=float)).all():
        raise ValueError("Dataset contains infinite/non-finite values")
    return frame

def audit_dataset(path, output=None):
    df=load_dataset(path)
    duplicate_mask=df.duplicated(keep="first")
    numeric=df.describe(percentiles=[.01,.05,.25,.5,.75,.95,.99]).T
    # IQR flags are screening signals only, not automatic deletions or engineering limits.
    outlier_counts={}
    for c in EXPECTED:
        q1,q3=df[c].quantile([.25,.75]); iqr=q3-q1
        outlier_counts[c]=int(((df[c] < q1-1.5*iqr)|(df[c] > q3+1.5*iqr)).sum())
    corr=df.corr(numeric_only=True)[TARGET].drop(TARGET).sort_values(key=lambda x:x.abs(),ascending=False)
    report={
        "dataset":"SMART-GTPP", "rows_original":int(len(df)), "columns":EXPECTED,
        "duplicate_rows_exact":int(duplicate_mask.sum()), "missing_values":{k:int(v) for k,v in df.isna().sum().items()},
        "non_finite_values":{k:int((~pd.Series(df[k]).map(lambda x: pd.notna(x) and abs(float(x)) != float('inf'))).sum()) for k in EXPECTED},
        "descriptive_statistics":json.loads(numeric.to_json(orient="index")),
        "iqr_screening_flag_counts_not_removed":outlier_counts,
        "pearson_correlation_with_EP":{k:float(v) for k,v in corr.items()},
        "time_column_present":False,
        "unit_status":"UNVERIFIED_FROM_SUPPLIED_CSV; obtain original data dictionary before physical unit conversion",
        "provenance_status":"Dataset archive supplied by user; publication/machine metadata must be independently verified",
        "limitations":["No timestamp: no chronological validation, ramp/start-stop analysis, degradation trend or temporal anomaly detection.",
            "No air/fuel mass flow, shaft speed, turbine inlet temperature, vibration or maintenance event channels.",
            "IQR flags are statistical screening only, not physical fault labels.",
            "The dataset cannot directly populate the V70.9 timestamped SCADA validator or all OperatingInputs."]
    }
    if output: Path(output).write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report
