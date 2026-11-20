"""Strict ingestion and descriptive audit for the UCI micro-gas-turbine dataset.

The channels are command voltage and electrical power. This module deliberately
makes no inference about internal temperatures, pressures, mass flow or efficiency.
"""
from __future__ import annotations
import csv, math
from collections import defaultdict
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


def audit_microturbine_dataset(path: str | Path) -> dict:
    dataset = load_microturbine_csv(path)
    groups = defaultdict(list)
    for row in dataset["rows"]:
        groups[(row["ensemble"], row["experience"])].append(row)
    experiments = []
    for (ensemble, experience), rows in sorted(groups.items()):
        times = [r["time"] for r in rows]
        voltages = [r["input_voltage"] for r in rows]
        powers = [r["el_power"] for r in rows]
        dt = [b-a for a,b in zip(times, times[1:])]
        transitions = sum(a != b for a,b in zip(voltages, voltages[1:]))
        experiments.append({
            "ensemble": ensemble, "experience": experience, "n": len(rows),
            "time_min": min(times), "time_max": max(times),
            "time_monotonic_increasing": all(x >= 0 for x in dt),
            "time_monotonic_decreasing": all(x <= 0 for x in dt),
            "time_decreasing_steps": sum(x < 0 for x in dt),
            "time_duplicate_steps": sum(x == 0 for x in dt),
            "command_voltage_min_v": min(voltages), "command_voltage_max_v": max(voltages),
            "command_voltage_levels_v": sorted(set(voltages)),
            "command_transition_count": transitions,
            "electrical_power_min_w": min(powers), "electrical_power_mean_w": sum(powers)/len(powers),
            "electrical_power_max_w": max(powers),
            "scope": "EXPERIMENTAL_INPUT_OUTPUT_DESCRIPTION_ONLY",
        })
    all_v = [r["input_voltage"] for r in dataset["rows"]]
    all_p = [r["el_power"] for r in dataset["rows"]]
    return {
        "source_file": dataset["path"], "row_count": len(dataset["rows"]),
        "experiment_count": len(experiments), "experiments": experiments,
        "input_voltage_range_v": [min(all_v), max(all_v)],
        "electrical_power_range_w": [min(all_p), max(all_p)],
        "time_order_policy": "PRESERVE_SOURCE_ORDER; FLAG_NON_MONOTONIC_EXPERIMENTS; NEVER_SORT_SILENTLY",
        "physical_scope": "COMMAND_TO_ELECTRICAL_POWER_ONLY",
        "not_validated": ["compressor_map", "combustor", "turbine_expansion", "mass_flow", "shaft_torque", "thermal_efficiency", "material_life"],
    }
