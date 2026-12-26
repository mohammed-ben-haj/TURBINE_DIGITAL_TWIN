"""SMART-GTPP benchmark with train-only CV and a locked random IID holdout.

This identifies a dataset-specific EP surrogate only. It does not calibrate H-100
thermodynamic/mechanical parameters. Units and channel definitions must be verified
before physical interpretation; no timestamp exists for chronological validation.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["AT", "AP", "DF", "CH", "GP", "CPR", "CPD", "TTXM"]
TARGET = "EP"
EXPECTED = FEATURES + [TARGET]

def run(csv_path: str, outdir: str, *, test_size: float = .25, seed: int = 42, cv_folds: int = 3):
    source = Path(csv_path)
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(source)
    if list(df.columns) != EXPECTED:
        raise ValueError(f"Unexpected SMART-GTPP columns: {list(df.columns)}")
    df = df.apply(pd.to_numeric, errors="coerce")
    if df.isna().any().any() or not np.isfinite(df.to_numpy(float)).all():
        raise ValueError("Missing, non-numeric or non-finite values found")
    n_original = len(df)
    duplicates = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    X, y = df[FEATURES], df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=seed)
    models = {
        "Ridge_scaled": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "ExtraTrees": ExtraTreesRegressor(n_estimators=120, min_samples_leaf=2, max_features=1.0, n_jobs=-1, random_state=seed),
        "RandomForest": RandomForestRegressor(n_estimators=120, min_samples_leaf=2, max_features=1.0, n_jobs=-1, random_state=seed),
        "HistGradientBoosting": HistGradientBoostingRegressor(max_iter=180, learning_rate=.06, l2_regularization=1.0, random_state=seed),
    }
    cv = KFold(n_splits=cv_folds, shuffle=True, random_state=2026)
    cv_metrics, fitted = {}, {}
    for name, model in models.items():
        scores = cross_validate(model, X_train, y_train, cv=cv,
            scoring={"rmse": "neg_root_mean_squared_error", "mae": "neg_mean_absolute_error", "r2": "r2"},
            n_jobs=1)
        cv_metrics[name] = {
            "cv_rmse_mean": float(-scores["test_rmse"].mean()),
            "cv_rmse_std": float(scores["test_rmse"].std(ddof=1)),
            "cv_mae_mean": float(-scores["test_mae"].mean()),
            "cv_r2_mean": float(scores["test_r2"].mean()),
        }
        model.fit(X_train, y_train); fitted[name] = model
    selected = min(cv_metrics, key=lambda k: cv_metrics[k]["cv_rmse_mean"])
    model = fitted[selected]
    pred = model.predict(X_test)
    holdout = {"MAE": float(mean_absolute_error(y_test, pred)),
               "RMSE": float(np.sqrt(mean_squared_error(y_test, pred))),
               "R2": float(r2_score(y_test, pred)), "n_test": int(len(y_test))}
    mean_pred = np.full(len(y_test), float(y_train.mean()))
    baseline = {"MAE": float(mean_absolute_error(y_test, mean_pred)),
                "RMSE": float(np.sqrt(mean_squared_error(y_test, mean_pred))),
                "R2": float(r2_score(y_test, mean_pred))}
    permutation = permutation_importance(model, X_test, y_test, n_repeats=20,
        random_state=seed, scoring="neg_root_mean_squared_error", n_jobs=1)
    importance = {f: float(v) for f, v in sorted(zip(FEATURES, permutation.importances_mean), key=lambda x: x[1], reverse=True)}
    predictions = pd.DataFrame({"row_index_after_dedup": X_test.index, "EP_measured": y_test.values,
                                "EP_predicted": pred, "residual_pred_minus_measured": pred-y_test.values})
    predictions.to_csv(out / "smart_gtpp_holdout_predictions.csv", index=False)
    bundle = {"model": model, "features": FEATURES, "target": TARGET, "model_name": selected,
              "dataset": "SMART-GTPP", "scope": "dataset-specific EP surrogate; NOT H-100 calibration",
              "units": "unverified except EP described as MW in dataset landing-page description"}
    joblib.dump(bundle, out / "smart_gtpp_selected_model.joblib", compress=3)
    report = {
        "dataset": "SMART-GTPP", "source_file": source.name,
        "rows_original": int(n_original), "exact_duplicates_removed": duplicates, "rows_used": int(len(df)),
        "features": FEATURES, "target": TARGET,
        "unit_and_sensor_status": "Most field units/stations/definitions require original data dictionary; do not convert or assign physical meaning beyond published descriptions.",
        "timestamp_present": False,
        "split": {"outer": "random IID holdout", "test_fraction": test_size, "seed": seed,
                  "inner": f"{cv_folds}-fold shuffled CV on training partition only", "cv_seed": 2026,
                  "chronological": False},
        "cv_model_selection": cv_metrics, "selected_model_by_training_CV_RMSE": selected,
        "locked_holdout_metrics": holdout, "mean_baseline_holdout_metrics": baseline,
        "permutation_importance_holdout": importance,
        "status": "DATASET_SPECIFIC_REGRESSION_BENCHMARK_ONLY_NOT_PHYSICAL_OR_H100_QUALIFICATION",
        "limitations": ["No timestamp: no chronological validation or transient/degradation analysis.",
            "Unknown units/station definitions prevent first-principles thermodynamic parameter identification.",
            "EP is an electrical-power target; this does not identify shaft torque or internal component efficiencies.",
            "Random IID metrics may be optimistic if nearby/related operating records are correlated.",
            "No fitted model or coefficient is transferred to H-100."],
    }
    (out / "smart_gtpp_benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    parser.add_argument("--outdir", default="reports/public_data_calibration/SMART-GTPP")
    parser.add_argument("--test-size", type=float, default=.25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cv-folds", type=int, default=3)
    args = parser.parse_args()
    print(json.dumps(run(args.csv_path, args.outdir, test_size=args.test_size, seed=args.seed, cv_folds=args.cv_folds), indent=2))
