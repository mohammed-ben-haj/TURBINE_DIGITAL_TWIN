"""Strict provenance and overlap checks for independent calibration/holdout files."""
from pathlib import Path
import csv, hashlib, math

def file_sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()

def load_distinct_csv_pair(train_path, holdout_path, required_columns):
    train=Path(train_path).expanduser().resolve(strict=True)
    hold=Path(holdout_path).expanduser().resolve(strict=True)
    if train==hold: raise ValueError("Training and holdout resolve to the same file")
    h_train=file_sha256(train); h_hold=file_sha256(hold)
    if h_train==h_hold: raise ValueError("Training and holdout files are byte-identical")
    def read(path):
        with path.open(newline="",encoding="utf-8-sig") as f:
            reader=csv.DictReader(f); rows=list(reader); fields=set(reader.fieldnames or [])
        if not set(required_columns).issubset(fields): raise ValueError(f"{path}: missing columns {sorted(set(required_columns)-fields)}")
        if not rows: raise ValueError(f"{path}: empty dataset")
        keys=[]
        for i,row in enumerate(rows,start=2):
            vals=[]
            for col in required_columns:
                try: v=float(row[col])
                except (TypeError,ValueError) as exc: raise ValueError(f"{path}: invalid {col} at row {i}") from exc
                if not math.isfinite(v): raise ValueError(f"{path}: non-finite {col} at row {i}")
                vals.append(round(v,12))
            keys.append(tuple(vals))
        if len(set(keys))!=len(keys): raise ValueError(f"{path}: duplicate canonical records within dataset")
        return rows,set(keys)
    tr,tk=read(train); ho,hk=read(hold)
    overlap=tk & hk
    if overlap: raise ValueError(f"Training/holdout contain {len(overlap)} overlapping canonical records")
    return tr,ho,{"train_sha256":h_train,"holdout_sha256":h_hold,
                  "train_resolved_path":str(train),"holdout_resolved_path":str(hold),
                  "canonical_record_overlap":0}
