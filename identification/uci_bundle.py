"""Load the official UCI train/test experiment ZIPs without mixing the split.

Expected experiment filenames are ex_1.csv, ex_9.csv, ... in train.zip and
ex_4.csv, ex_22.csv in test.zip. Each raw experiment has time,input_voltage,el_power.
"""
from __future__ import annotations
import csv, io, math, re, zipfile
from pathlib import Path

TRAIN_IDS = {1, 9, 20, 21, 23, 24}
TEST_IDS = {4, 22}
REQUIRED = ("time", "input_voltage", "el_power")


def _read_experiment(stream, filename: str, ensemble: str) -> dict:
    match = re.search(r"ex[_-]?(\d+)", Path(filename).stem, re.IGNORECASE)
    if not match:
        raise ValueError(f"Cannot infer experiment ID from filename: {filename}")
    exp_id = int(match.group(1))
    expected = TRAIN_IDS if ensemble == "train" else TEST_IDS
    if exp_id not in expected:
        raise ValueError(f"Experiment ex_{exp_id} is not part of the declared {ensemble} split")
    reader = csv.DictReader(stream)
    if reader.fieldnames is None:
        raise ValueError(f"CSV has no header: {filename}")
    missing = [c for c in REQUIRED if c not in reader.fieldnames]
    if missing:
        raise ValueError(f"{filename}: missing columns {missing}")
    rows = []
    for line, row in enumerate(reader, 2):
        try:
            t, u, y = (float(row[k]) for k in REQUIRED)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{filename}:{line}: invalid numeric measurement") from exc
        if not all(math.isfinite(v) for v in (t, u, y)):
            raise ValueError(f"{filename}:{line}: non-finite measurement")
        if not 3.0 <= u <= 10.0 or y < 0:
            raise ValueError(f"{filename}:{line}: measurement outside documented physical bounds")
        rows.append({"time": t, "input_voltage": u, "el_power": y})
    if len(rows) < 3:
        raise ValueError(f"{filename}: fewer than 3 rows")
    dt = [b["time"] - a["time"] for a, b in zip(rows, rows[1:])]
    if any(d <= 0 for d in dt):
        raise ValueError(f"{filename}: timestamps are not strictly increasing in source order")
    return {"experience": f"ex_{exp_id}", "ensemble": ensemble,
            "rows": rows, "row_count": len(rows), "source_name": filename}


def load_uci_train_test_archives(train_zip: str | Path, test_zip: str | Path) -> dict:
    """Load the official train.zip/test.zip, verifying experiment IDs and counts."""
    def load_one(path, ensemble):
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(path)
        results = []
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".csv") and not n.endswith("/")]
            if not names:
                raise ValueError(f"No CSV files found in {path}")
            for name in sorted(names):
                with archive.open(name) as raw:
                    with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                        results.append(_read_experiment(stream, name, ensemble))
        return results
    train = load_one(train_zip, "train")
    test = load_one(test_zip, "test")
    train_ids = {int(x["experience"].split("_")[1]) for x in train}
    test_ids = {int(x["experience"].split("_")[1]) for x in test}
    if train_ids != TRAIN_IDS:
        raise ValueError(f"Training ZIP experiment set mismatch: expected {sorted(TRAIN_IDS)}, got {sorted(train_ids)}")
    if test_ids != TEST_IDS:
        raise ValueError(f"Test ZIP experiment set mismatch: expected {sorted(TEST_IDS)}, got {sorted(test_ids)}")
    return {"train": train, "test": test,
            "train_rows": sum(x["row_count"] for x in train),
            "test_rows": sum(x["row_count"] for x in test),
            "split_policy": "OFFICIAL_UCI_EXPERIMENT_SPLIT_NO_CROSS_SPLIT_FITTING"}
