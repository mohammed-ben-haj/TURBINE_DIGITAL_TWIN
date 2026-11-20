"""Deterministic holdout validation for the Stodola flow-capacity law."""
from __future__ import annotations
import csv
import math
import random
import tempfile
from pathlib import Path
from calibration.fit_stodola import fit_stodola_csv

REQUIRED = ("mass_flow_kg_s", "t3_k", "p3_pa", "p4_pa")

def validate_stodola_holdout(csv_path, *, holdout_fraction=0.20, seed=2026):
    if not 0.20 <= float(holdout_fraction) < 0.50:
        raise ValueError("holdout_fraction must be in [0.20, 0.50)")
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fields = set(reader.fieldnames or [])
    if not set(REQUIRED).issubset(fields):
        raise ValueError(f"CSV must contain {list(REQUIRED)}")
    if len(rows) < 5:
        raise ValueError("At least five independent points are required for a 20% holdout")
    # Validate all values before splitting; no silently discarded records.
    for i, row in enumerate(rows, start=2):
        try:
            vals = [float(row[k]) for k in REQUIRED]
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid numeric data at row {i}") from exc
        m, t, p3, p4 = vals
        if not all(math.isfinite(v) for v in vals) or min(m, t, p4) <= 0 or p3 <= p4:
            raise ValueError(f"Non-physical measurement at row {i}")
    indices = list(range(len(rows)))
    random.Random(seed).shuffle(indices)
    n_hold = max(1, math.ceil(len(rows) * float(holdout_fraction)))
    hold_idx = set(indices[:n_hold])
    train = [r for i, r in enumerate(rows) if i not in hold_idx]
    hold = [r for i, r in enumerate(rows) if i in hold_idx]
    if len(train) < 2:
        raise ValueError("Insufficient training points after holdout split")
    with tempfile.TemporaryDirectory(prefix="v704_stodola_") as tmp:
        train_path = Path(tmp) / "train.csv"
        with open(train_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=REQUIRED)
            writer.writeheader(); writer.writerows(train)
        fit = fit_stodola_csv(train_path)
    k = float(fit["stodola_k"])
    residuals = []
    for row in hold:
        m, t, p3, p4 = (float(row[x]) for x in REQUIRED)
        pred = k * p3 / math.sqrt(t) * math.sqrt(1.0 - (p4 / p3) ** 2)
        residuals.append(pred - m)
    rmse = math.sqrt(sum(x*x for x in residuals) / len(residuals))
    mean_flow = sum(float(r["mass_flow_kg_s"]) for r in hold) / len(hold)
    bias = sum(residuals) / len(residuals)
    return {
        "method": "DETERMINISTIC_RANDOM_HOLDOUT_STODOLA",
        "seed": int(seed), "holdout_fraction_requested": float(holdout_fraction),
        "n_total": len(rows), "n_train": len(train), "n_holdout": len(hold),
        "stodola_k_train_only": k,
        "holdout_rmse_kg_s": rmse,
        "holdout_rmse_percent": 100.0 * rmse / mean_flow,
        "holdout_bias_kg_s": bias,
        "holdout_max_abs_error_kg_s": max(abs(x) for x in residuals),
        "status": "INTERNAL_RANDOM_SPLIT_NOT_EXTERNAL_VALIDATION",
        "source_file": str(Path(csv_path)),
    }


def validate_stodola_external_holdout(train_csv, holdout_csv):
    """Fit k on a training file and score a distinct, untouched holdout file."""
    def read_rows(path, min_rows):
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader=csv.DictReader(f); rows=list(reader); fields=set(reader.fieldnames or [])
        if not set(REQUIRED).issubset(fields) or len(rows)<min_rows:
            raise ValueError(f"{path}: required columns {list(REQUIRED)} and at least {min_rows} rows")
        for i,row in enumerate(rows,start=2):
            vals=[float(row[k]) for k in REQUIRED]
            m,t,p3,p4=vals
            if not all(math.isfinite(v) for v in vals) or min(m,t,p4)<=0 or p3<=p4:
                raise ValueError(f"{path}: invalid physical point at row {i}")
        return rows
    from calibration.provenance import load_distinct_csv_pair
    train,hold,provenance=load_distinct_csv_pair(train_csv,holdout_csv,REQUIRED)
    # Preserve physical validation on every row in both files.
    for path,rows in ((train_csv,train),(holdout_csv,hold)):
        for i,row in enumerate(rows,start=2):
            vals=[float(row[k]) for k in REQUIRED]; m,t,p3,p4=vals
            if min(m,t,p4)<=0 or p3<=p4: raise ValueError(f"{path}: invalid physical point at row {i}")
    fit=fit_stodola_csv(train_csv); k=float(fit["stodola_k"])
    residuals=[]
    for row in hold:
        m,t,p3,p4=(float(row[x]) for x in REQUIRED)
        pred=k*p3/math.sqrt(t)*math.sqrt(1.0-(p4/p3)**2)
        residuals.append(pred-m)
    mean_flow=sum(float(r["mass_flow_kg_s"]) for r in hold)/len(hold)
    rmse=math.sqrt(sum(e*e for e in residuals)/len(residuals))
    return {"method":"EXTERNAL_HOLDOUT_TRAIN_ONLY_FIT", "n_train":len(train),
            "n_holdout":len(hold), "stodola_k_train_only":k,
            "holdout_rmse_kg_s":rmse,"holdout_rmse_percent":100.0*rmse/mean_flow,
            "holdout_bias_kg_s":sum(residuals)/len(residuals),
            "train_file":str(Path(train_csv)),"holdout_file":str(Path(holdout_csv)),
            "provenance":provenance,
            "status":"EXTERNAL_HOLDOUT_METRICS_ONLY_ENGINEERING_ACCEPTANCE_REQUIRED"}
