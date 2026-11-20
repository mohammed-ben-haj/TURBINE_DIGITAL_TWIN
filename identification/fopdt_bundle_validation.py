"""Fit a shared classical FOPDT command-to-power model and evaluate UCI holdouts."""
from __future__ import annotations
import csv, json, tempfile
from pathlib import Path
import numpy as np
from identification.uci_bundle import load_uci_train_test_archives
from identification.first_order_dead_time import fit_fopdt_from_uci, _simulate


def identify_and_validate_uci_archives(train_zip, test_zip, *, max_delay_s=30.0) -> dict:
    bundle = load_uci_train_test_archives(train_zip, test_zip)
    # Materialize only the training experiments into the existing, tested fitter.
    with tempfile.TemporaryDirectory(prefix="turbine_uci_train_") as tmp:
        train_csv = Path(tmp) / "uci_train_only.csv"
        with train_csv.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["ensemble", "experience", "time", "input_voltage", "el_power"])
            for exp in bundle["train"]:
                for row in exp["rows"]:
                    writer.writerow(["train", exp["experience"], row["time"],
                                     row["input_voltage"], row["el_power"]])
        fit = fit_fopdt_from_uci(train_csv, max_delay_s=max_delay_s)
    params = fit["parameters"]
    a, b, c = (params[k] for k in ("steady_power_at_3v_w", "linear_gain_w_per_v", "quadratic_gain_w_per_v2"))
    tau, delay = params["time_constant_s"], params["dead_time_s"]
    test_metrics = []
    actual_all, predicted_all = [], []
    for exp in bundle["test"]:
        rows = exp["rows"]
        times = np.asarray([r["time"] for r in rows], dtype=float)
        command = np.asarray([r["input_voltage"] for r in rows], dtype=float)
        measured = np.asarray([r["el_power"] for r in rows], dtype=float)
        predicted = _simulate(times, command, measured[0], a, b, c, tau, delay)
        error = predicted - measured
        actual_all.extend(measured.tolist()); predicted_all.extend(predicted.tolist())
        test_metrics.append({"experience": exp["experience"], "n": len(measured),
                             "mae_w": float(np.mean(np.abs(error))),
                             "rmse_w": float(np.sqrt(np.mean(error**2))),
                             "bias_w": float(np.mean(error))})
    err = np.asarray(predicted_all) - np.asarray(actual_all)
    test_rmse = float(np.sqrt(np.mean(err**2)))
    test_mae = float(np.mean(np.abs(err)))
    return {"version": "7.4", "dataset": "UCI_994_MICRO_GAS_TURBINE_ELECTRICAL_ENERGY_PREDICTION",
            "dataset_rows": {"train": bundle["train_rows"], "test": bundle["test_rows"]},
            "identification": fit,
            "holdout_validation": {"experiments": test_metrics, "n": len(actual_all),
                                   "mae_w": test_mae, "rmse_w": test_rmse,
                                   "status": "INDEPENDENT_EXPERIMENT_HOLDOUT_EVALUATED"},
            "split_integrity": {"training_experiments": [x["experience"] for x in bundle["train"]],
                                "test_experiments": [x["experience"] for x in bundle["test"]],
                                "test_used_for_fit": False},
            "scope": "EXPERIMENTAL_COMMAND_VOLTAGE_TO_ELECTRICAL_POWER_ONLY_NOT_INTERNAL_COMPONENT_VALIDATION",
            "interpretation_note": "The initial measured power of each held-out experiment is used only as its initial condition; no held-out samples are used to estimate model parameters."}
