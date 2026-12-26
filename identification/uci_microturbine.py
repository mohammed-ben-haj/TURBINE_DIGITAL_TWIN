"""Strict reader for UCI micro-gas-turbine command/output measurements.

Only command voltage and electrical power are represented; no internal H-100
thermodynamic quantities are inferred from this independent-machine dataset.
"""
from __future__ import annotations
import csv
import math
from pathlib import Path

REQUIRED = ("ensemble", "experience", "time", "input_voltage", "el_power")

def load_microturbine_csv(path: str | Path) -> dict:
    path = Path(path)
    rows = []
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError("CSV has no header")
        missing = [name for name in REQUIRED if name not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")
        for line, raw in enumerate(reader, start=2):
            try:
                t = float(raw["time"]); v = float(raw["input_voltage"]); p = float(raw["el_power"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid numeric value at CSV line {line}") from exc
            if not all(math.isfinite(x) for x in (t, v, p)):
                raise ValueError(f"Non-finite numeric value at CSV line {line}")
            if not 3.0 <= v <= 10.0:
                raise ValueError(f"Command voltage outside documented 3–10 V range at line {line}: {v}")
            if p < 0:
                raise ValueError(f"Negative electrical power at line {line}: {p}")
            rows.append({"ensemble": str(raw["ensemble"]).strip(),
                         "experience": str(raw["experience"]).strip(),
                         "time": t, "input_voltage": v, "el_power": p,
                         "source_line": line})
    if not rows:
        raise ValueError("CSV contains no measurement rows")
    return {"path": str(path), "rows": rows, "columns": list(REQUIRED)}
