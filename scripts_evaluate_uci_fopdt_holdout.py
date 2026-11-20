"""Fit FOPDT on official UCI train experiments and evaluate untouched test experiments."""
from __future__ import annotations
import argparse, json
from collections import defaultdict
from pathlib import Path
import numpy as np
from identification.first_order_dead_time import fit_fopdt_from_uci, _simulate
from validation_v73.microturbine_dataset import load_microturbine_csv

def run(csv_path: str, out_path: str, max_delay_s: float = 30.0):
    fit = fit_fopdt_from_uci(csv_path, max_delay_s=max_delay_s)
    pars = fit["parameters"]
    a, b, c = pars["steady_power_at_3v_w"], pars["linear_gain_w_per_v"], pars["quadratic_gain_w_per_v2"]
    tau, delay = pars["time_constant_s"], pars["dead_time_s"]
    rows = load_microturbine_csv(csv_path)["rows"]
    groups = defaultdict(list)
    for r in rows:
        if r["ensemble"].lower() in {"test", "testing"}:
            groups[r["experience"]].append(r)
    if not groups:
        raise ValueError("No official test experiments found")
    per_exp, all_actual, all_pred = [], [], []
    for name, group in sorted(groups.items()):
        t = np.asarray([r["time"] for r in group], float)
        u = np.asarray([r["input_voltage"] for r in group], float)
        y = np.asarray([r["el_power"] for r in group], float)
        if len(t) < 3 or np.any(np.diff(t) <= 0):
            raise ValueError(f"Test experiment {name} is not strictly time-increasing")
        pred = _simulate(t, u, y[0], a, b, c, tau, delay)
        delayed_u = np.interp(t-delay, t, u, left=u[0], right=u[-1])
        static = a + b*(delayed_u-3.0) + c*(delayed_u-3.0)**2
        err = pred-y
        per_exp.append({"experiment": name, "n": int(len(y)),
            "FOPDT_MAE_W": float(np.mean(np.abs(err))),
            "FOPDT_RMSE_W": float(np.sqrt(np.mean(err**2))),
            "FOPDT_R2": float(1-np.sum(err**2)/max(np.sum((y-y.mean())**2), 1e-12)),
            "static_map_RMSE_W": float(np.sqrt(np.mean((static-y)**2)))})
        all_actual.extend(y.tolist()); all_pred.extend(pred.tolist())
    err = np.asarray(all_pred)-np.asarray(all_actual); actual = np.asarray(all_actual)
    report = {"dataset": "UCI Micro Gas Turbine Electrical Energy Prediction",
        "train_experiments": fit["training_experiments_used"],
        "official_test_experiments": [x["experiment"] for x in per_exp],
        "identified_model": fit,
        "independent_test_metrics": {"n": int(len(actual)), "MAE_W": float(np.mean(np.abs(err)),),
            "RMSE_W": float(np.sqrt(np.mean(err**2))),
            "R2": float(1-np.sum(err**2)/max(np.sum((actual-actual.mean())**2), 1e-12))},
        "per_experiment_test_metrics": per_exp,
        "status": "EXPERIMENTAL_INPUT_OUTPUT_MODEL_ONLY_NOT_INTERNAL_TURBINE_PHYSICS_OR_H100_VALIDATION",
        "interpretation": ["Parameters fitted only on the six official training experiments.",
            "Experiments 4 and 22 were not used for fitting.",
            "The large performance difference between test experiments indicates limited cross-experiment robustness.",
            "The estimated dead time must be checked for proximity to its imposed upper bound."]}
    out = Path(out_path); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("csv_path"); p.add_argument("--out", default="reports/public_data_calibration/UCI_Micro_Gas_Turbine/uci_fopdt_holdout.json"); p.add_argument("--max-delay-s", type=float, default=30.0)
    a = p.parse_args(); print(json.dumps(run(a.csv_path, a.out, a.max_delay_s), indent=2))
