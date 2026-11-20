from __future__ import annotations
from pathlib import Path
import pandas as pd

def inspect_scada_file(path):
    """Read CSV or all Excel sheets without assuming vendor tag names."""
    p = Path(path)
    if p.suffix.lower() in {'.xlsx', '.xls'}:
        sheets = pd.read_excel(p, sheet_name=None)
    elif p.suffix.lower() in {'.csv', '.txt'}:
        sheets = {p.stem: pd.read_csv(p)}
    else:
        raise ValueError(f"Unsupported SCADA file type: {p.suffix}")
    report = {"file": p.name, "sheets": {}, "status": "RAW_IMPORT_NO_TAG_SEMANTICS_ASSUMED"}
    for name, df in sheets.items():
        report["sheets"][name] = {
            "rows": int(len(df)), "columns": list(map(str, df.columns)),
            "missing_cells": int(df.isna().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
            "numeric_columns": [str(c) for c in df.select_dtypes(include='number').columns],
        }
    return sheets, report
