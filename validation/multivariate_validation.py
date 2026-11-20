"""Multivariate validation metrics for independent measured/predicted channels."""
from __future__ import annotations
import csv, math
import numpy as np

def validate_multivariate_csv(path: str, *, channels: dict[str, tuple[str, str, str | None]]) -> dict:
    """channels maps name -> (measured column, predicted column, combined std-uncertainty column or None)."""
    if not channels: raise ValueError("At least one validation channel is required")
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f); rows = list(reader); fields = set(reader.fieldnames or [])
    if not rows: raise ValueError("Validation file is empty")
    results = {}; standardized_sq = []; coverage = {}
    for name, spec in channels.items():
        if len(spec) != 3: raise ValueError(f"Channel {name} must define measured, predicted, uncertainty columns")
        measured_col, predicted_col, uncertainty_col = spec
        required = {measured_col, predicted_col} | ({uncertainty_col} if uncertainty_col else set())
        if not required.issubset(fields): raise ValueError(f"Channel {name} missing columns: {sorted(required-fields)}")
        y=[]; p=[]; u=[]
        for i, row in enumerate(rows, start=2):
            try:
                a,b=float(row[measured_col]),float(row[predicted_col]); s=float(row[uncertainty_col]) if uncertainty_col else float("nan")
            except (TypeError, ValueError) as exc: raise ValueError(f"Invalid channel {name} at row {i}") from exc
            if not math.isfinite(a) or not math.isfinite(b) or (uncertainty_col and (not math.isfinite(s) or s <= 0)):
                raise ValueError(f"Non-finite values or non-positive uncertainty in {name} at row {i}")
            y.append(a); p.append(b)
            if uncertainty_col: u.append(s)
        ya=np.asarray(y); e=np.asarray(p)-ya
        result={"n":len(e), "mae":float(np.mean(np.abs(e))), "rmse":float(np.sqrt(np.mean(e**2))),
                "bias_pred_minus_measured":float(np.mean(e)), "max_abs_error":float(np.max(np.abs(e)))}
        if uncertainty_col:
            ua=np.asarray(u); z=e/ua
            result.update({"mean_standardized_residual":float(np.mean(z)), "reduced_chi_square":float(np.mean(z**2)),
                           "coverage_1sigma":float(np.mean(np.abs(z)<=1)), "coverage_1_96sigma":float(np.mean(np.abs(z)<=1.96))})
            standardized_sq.extend((z*z).tolist()); coverage[name]=result["coverage_1_96sigma"]
        results[name]=result
    return {"channels":results, "n_rows":len(rows),
            "global_reduced_chi_square":float(np.mean(standardized_sq)) if standardized_sq else None,
            "coverage_1_96sigma_by_channel":coverage,
            "status":"INDEPENDENT_DATA_METRICS_REVIEW_REQUIRED",
            "note":"Uncertainty columns must represent combined standard uncertainty (measurement plus prediction); metrics do not imply acceptance or standards compliance."}
