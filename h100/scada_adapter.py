"""Read-only, provenance-aware H-100 SCADA CSV adapter and holdout validator."""
from __future__ import annotations
import csv, json, math
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Dict, List

from calibration.provenance import load_distinct_csv_pair
from h100.mechanical_drive import H100MechanicalDriveTwin
from h100.thermodynamic_coupling import H100GasPathPoint

NUMERIC_INPUTS = (
    "dt_s", "air_flow_kg_s", "hp_gas_flow_kg_s", "lp_gas_flow_kg_s",
    "t1_k", "t2_k", "t3_hp_in_k", "t4_hp_out_k", "t5_lp_out_k",
    "process_compressor_power_w", "measured_hp_speed_rpm", "measured_lp_speed_rpm",
)
PROVENANCE_FIELDS = (
    "air_flow_kg_s", "hp_gas_flow_kg_s", "lp_gas_flow_kg_s", "t1_k", "t2_k",
    "t3_hp_in_k", "t4_hp_out_k", "t5_lp_out_k", "process_compressor_power_w",
)
REQUIRED_COLUMNS = ("timestamp_utc",) + NUMERIC_INPUTS


def _timestamp(raw: str, row_num: int) -> datetime:
    try:
        value = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except Exception as exc:
        raise ValueError(f"timestamp_utc invalide à la ligne {row_num}: {raw!r}") from exc
    if value.tzinfo is None:
        raise ValueError(f"timestamp_utc doit inclure un fuseau à la ligne {row_num}")
    return value


def read_h100_scada_csv(path) -> List[dict]:
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = set(reader.fieldnames or [])
    missing = set(REQUIRED_COLUMNS) - fields
    missing |= {f"source_{name}" for name in PROVENANCE_FIELDS} - fields
    if missing:
        raise ValueError(f"Colonnes SCADA H-100 manquantes: {sorted(missing)}")
    if len(rows) < 2:
        raise ValueError("Au moins deux lignes horodatées sont nécessaires")
    parsed = []
    previous = None
    for idx, row in enumerate(rows, start=2):
        ts = _timestamp(row["timestamp_utc"], idx)
        if previous is not None and ts <= previous:
            raise ValueError("Les horodatages SCADA doivent être strictement croissants")
        previous = ts
        clean = dict(row)
        clean["_timestamp"] = ts
        for name in NUMERIC_INPUTS:
            try:
                value = float(row[name])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Valeur numérique invalide {name}, ligne {idx}") from exc
            if not math.isfinite(value):
                raise ValueError(f"Valeur non finie {name}, ligne {idx}")
            clean[name] = value
        if clean["dt_s"] <= 0:
            raise ValueError(f"dt_s doit être positif, ligne {idx}")
        clean["_provenance"] = {name: str(row[f"source_{name}"]).strip().upper()
                                for name in PROVENANCE_FIELDS}
        parsed.append(clean)
    return parsed


def point_from_row(row: dict) -> H100GasPathPoint:
    return H100GasPathPoint(
        air_flow_kg_s=row["air_flow_kg_s"],
        hp_gas_flow_kg_s=row["hp_gas_flow_kg_s"],
        lp_gas_flow_kg_s=row["lp_gas_flow_kg_s"],
        t1_k=row["t1_k"], t2_k=row["t2_k"],
        t3_hp_in_k=row["t3_hp_in_k"], t4_hp_out_k=row["t4_hp_out_k"],
        t5_lp_out_k=row["t5_lp_out_k"],
        process_compressor_power_w=row["process_compressor_power_w"],
        provenance=row["_provenance"],
    )


def run_scada_csv(path, *, variant: str, hp_inertia_kg_m2: float,
                  lp_inertia_kg_m2: float, initial_hp_speed_rpm: float,
                  initial_lp_speed_rpm: float, output_json=None) -> dict:
    rows = read_h100_scada_csv(path)
    twin = H100MechanicalDriveTwin(
        variant, hp_inertia_kg_m2=hp_inertia_kg_m2,
        lp_inertia_kg_m2=lp_inertia_kg_m2,
        initial_hp_speed_rpm=initial_hp_speed_rpm,
        initial_lp_speed_rpm=initial_lp_speed_rpm,
    )
    history = []
    for row in rows:
        result = twin.step_from_gas_path(point_from_row(row), row["dt_s"])
        powers = result["component_powers"]
        state = {
            "model_id": "H100_V7.6.2_COUPLED_REFERENCE",
            "timestamp_utc": row["timestamp_utc"],
            "variant": variant,
            "hp_speed_rpm": twin.hp.speed_rpm,
            "lp_speed_rpm": twin.lp.speed_rpm,
            "t1_k": row["t1_k"], "t2_k": row["t2_k"],
            "t3_hp_in_k": row["t3_hp_in_k"],
            "t4_hp_out_k": row["t4_hp_out_k"],
            "t5_lp_out_k": row["t5_lp_out_k"],
            "air_flow_kg_s": row["air_flow_kg_s"],
            "compressor_power_w": powers["compressor_power_w"],
            "hp_turbine_power_w": powers["hp_turbine_power_w"],
            "lp_turbine_power_w": powers["lp_turbine_power_w"],
            "process_compressor_power_w": powers["process_compressor_power_w"],
            "hp_net_torque_nm": result["derived_torques_nm"]["hp_turbine"] - result["derived_torques_nm"]["hp_compressor"],
            "lp_net_torque_nm": result["derived_torques_nm"]["lp_turbine"] - result["derived_torques_nm"]["process_compressor"],
            "hp_accel_rad_s2": result["rotor_step"]["hp_rotor"]["acceleration_rad_s2"],
            "lp_accel_rad_s2": result["rotor_step"]["lp_rotor"]["acceleration_rad_s2"],
            "lp_speed_range_status": result["rotor_step"]["lp_speed_range_status"],
            "provenance": dict(row["_provenance"]),
            "model_property_status": powers["property_model"],
            "data_mode": "READ_ONLY_SCADA_CSV_PLAYBACK_OR_SNAPSHOT",
        }
        history.append(state)
        if output_json:
            target = Path(output_json)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"status": "SIMULATED_FROM_SCADA_INPUTS_NOT_EXPERIMENTAL_VALIDATION",
            "rows_processed": len(rows), "history": history,
            "final_state": history[-1], "output_json": str(output_json) if output_json else None}


def validate_independent_holdout(train_csv, holdout_csv, *, variant: str,
                                 hp_inertia_kg_m2: float, lp_inertia_kg_m2: float) -> dict:
    train = read_h100_scada_csv(train_csv)
    hold = read_h100_scada_csv(holdout_csv)
    numeric_overlap = list(NUMERIC_INPUTS)
    _, _, provenance = load_distinct_csv_pair(train_csv, holdout_csv, numeric_overlap)
    if train[-1]["_timestamp"] >= hold[0]["_timestamp"]:
        raise ValueError("Le holdout doit être strictement postérieur au fichier de référence/train")
    for sequence_name, sequence in (("train", train), ("holdout", hold)):
        for i in range(len(sequence) - 1):
            actual_dt = (sequence[i + 1]["_timestamp"] - sequence[i]["_timestamp"]).total_seconds()
            if abs(actual_dt - sequence[i]["dt_s"]) > max(1e-3, 0.01 * actual_dt):
                raise ValueError(f"dt_s incohérent avec les horodatages dans {sequence_name}, ligne {i+2}")
    errors = {"hp": [], "lp": []}
    details = []
    for i in range(len(hold) - 1):
        row = hold[i]
        nxt = hold[i + 1]
        twin = H100MechanicalDriveTwin(
            variant, hp_inertia_kg_m2=hp_inertia_kg_m2,
            lp_inertia_kg_m2=lp_inertia_kg_m2,
            initial_hp_speed_rpm=row["measured_hp_speed_rpm"],
            initial_lp_speed_rpm=row["measured_lp_speed_rpm"],
        )
        result = twin.step_from_gas_path(point_from_row(row), row["dt_s"])
        hp_error = twin.hp.speed_rpm - nxt["measured_hp_speed_rpm"]
        lp_error = twin.lp.speed_rpm - nxt["measured_lp_speed_rpm"]
        errors["hp"].append(hp_error); errors["lp"].append(lp_error)
        details.append({"timestamp_utc": nxt["timestamp_utc"],
                        "hp_predicted_rpm": twin.hp.speed_rpm,
                        "hp_measured_rpm": nxt["measured_hp_speed_rpm"],
                        "hp_error_rpm": hp_error,
                        "lp_predicted_rpm": twin.lp.speed_rpm,
                        "lp_measured_rpm": nxt["measured_lp_speed_rpm"],
                        "lp_error_rpm": lp_error})
    metrics = {}
    for shaft, values in errors.items():
        metrics[shaft] = {"n": len(values), "bias_rpm": mean(values),
                          "mae_rpm": mean(abs(x) for x in values),
                          "rmse_rpm": math.sqrt(mean(x*x for x in values)),
                          "max_abs_error_rpm": max(abs(x) for x in values)}
    return {"status": "INDEPENDENT_ONE_STEP_HOLDOUT_METRICS_REVIEW_REQUIRED",
            "validation_type": "CHRONOLOGICAL_ONE_STEP_AHEAD_HP_LP_SPEED_VALIDATION",
            "calibration_performed": False,
            "training_rows_used_for_fitting": 0,
            "holdout_intervals": len(details), "provenance": provenance,
            "metrics": metrics, "predictions": details,
            "limitations": [
                "This is teacher-forced one-step validation initialized with measured speeds at each interval start, not free-run long-horizon validation.",
                "Acceptance thresholds must be defined before evaluating the holdout.",
                "Inertias and process-compressor power must be independently established.",
                "A good speed fit does not validate unmeasured internal gas-path states.",
            ]}
