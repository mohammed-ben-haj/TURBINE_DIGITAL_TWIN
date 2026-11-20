from __future__ import annotations
import numpy as np
import pandas as pd

def quality_report(df: pd.DataFrame, timestamp_col: str | None = None) -> dict:
    numeric = df.select_dtypes(include='number')
    nonfinite = int((~np.isfinite(numeric.to_numpy(dtype=float))).sum()) if not numeric.empty else 0
    out = {"rows": int(len(df)), "columns": list(map(str, df.columns)),
           "missing_cells": int(df.isna().sum().sum()), "duplicate_rows": int(df.duplicated().sum()),
           "numeric_nonfinite_cells": nonfinite, "column_missing": {str(k): int(v) for k,v in df.isna().sum().items()},
           "timestamp": "NOT_CHECKED"}
    if timestamp_col and timestamp_col in df:
        ts = pd.to_datetime(df[timestamp_col], errors='coerce', utc=True)
        out["timestamp"] = {"invalid": int(ts.isna().sum()), "duplicates": int(ts.duplicated().sum()),
                            "out_of_order_steps": int((ts.diff().dropna() < pd.Timedelta(0)).sum())}
    return out

def robust_outlier_flags(df: pd.DataFrame, columns=None, threshold=5.0) -> pd.DataFrame:
    """Median/MAD flags; diagnostic only, never silently deletes observations."""
    cols = list(columns or df.select_dtypes(include='number').columns)
    flags = pd.DataFrame(index=df.index)
    for col in cols:
        x = pd.to_numeric(df[col], errors='coerce')
        med = x.median(); mad = (x-med).abs().median()
        if pd.isna(mad) or mad == 0:
            flags[f"{col}__outlier"] = False
        else:
            flags[f"{col}__outlier"] = ((0.67448975*(x-med).abs()/mad) > threshold).fillna(False)
    flags["any_outlier"] = flags.any(axis=1) if len(flags.columns) else False
    return flags
