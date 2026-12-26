from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "public_data_calibration"
SMART = ROOT / "data" / "public" / "SMART-GTPP" / "GTPP-DATASET.csv"
UCI = ROOT / "data" / "public" / "UCI_Micro_Gas_Turbine" / "combined_train_test.csv"


def _json_dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def audit_smart():
    df = pd.read_csv(SMART)
    expected = ["AT", "AP", "DF", "CH", "GP", "CPR", "CPD", "TTXM", "EP"]
    if list(df.columns) != expected:
        raise ValueError(f"SMART-GTPP schema mismatch: {df.columns.tolist()}")
    num = df.apply(pd.to_numeric, errors="coerce")
    cols = {}
    for c in expected:
        vals = num[c].dropna()
        cols[c] = {"missing": int(num[c].isna().sum()), "min": float(vals.min()), "median": float(vals.median()), "max": float(vals.max()), "std": float(vals.std(ddof=1))}
    return {"source": SMART.name, "rows": len(df), "columns": expected,
            "exact_duplicates": int(df.duplicated().sum()), "missing_cells": int(num.isna().sum().sum()),
            "nonfinite_cells": int((~np.isfinite(num.to_numpy(float))).sum()),
            "timestamp_available": False, "column_summary_unscaled_source_units": cols,
            "unit_and_tag_dictionary": "NOT_PRESENT_OR_NOT_VERIFIED; no physical unit conversion permitted",
            "regime_method": "EP quartiles used only for descriptive holdout error stratification, not predictor inputs"}


def audit_uci():
    df = pd.read_csv(UCI)
    req = ["ensemble", "experience", "time", "input_voltage", "el_power"]
    if list(df.columns) != req:
        raise ValueError(f"UCI schema mismatch: {df.columns.tolist()}")
    out = {"source": UCI.name, "rows": len(df), "columns": req,
           "missing_cells": int(df.isna().sum().sum()), "exact_duplicates": int(df.duplicated().sum()),
           "train_rows": int(df.ensemble.astype(str).str.lower().eq("train").sum()),
           "test_rows": int(df.ensemble.astype(str).str.lower().eq("test").sum()),
           "experiments": {}}
    for name, g in df.groupby(["ensemble", "experience"], sort=True):
        t = pd.to_numeric(g.time, errors="coerce").to_numpy(float)
        out["experiments"][f"{name[0]}_ex_{name[1]}"] = {
            "n": int(len(g)), "time_strictly_increasing": bool(len(t) >= 2 and np.all(np.diff(t) > 0)),
            "time_start_s": float(t[0]), "time_end_s": float(t[-1]),
            "voltage_min_v": float(g.input_voltage.min()), "voltage_max_v": float(g.input_voltage.max()),
            "power_min_w": float(g.el_power.min()), "power_max_w": float(g.el_power.max())}
    return out


def bootstrap_metrics(y, pred, seed=20261112, n_boot=1000):
    rng = np.random.default_rng(seed)
    y, pred = np.asarray(y, float), np.asarray(pred, float)
    vals = {"MAE": [], "RMSE": [], "R2": []}
    n = len(y)
    for _ in range(n_boot):
        ix = rng.integers(0, n, n)
        yy, pp = y[ix], pred[ix]
        vals["MAE"].append(float(mean_absolute_error(yy, pp)))
        vals["RMSE"].append(float(np.sqrt(mean_squared_error(yy, pp))))
        vals["R2"].append(float(r2_score(yy, pp)))
    return {k: {"p2_5": float(np.quantile(v, .025)), "median": float(np.quantile(v, .5)), "p97_5": float(np.quantile(v, .975)),
                "interpretation": "IID bootstrap conditional on random holdout; not a time/campaign confidence interval"} for k,v in vals.items()}


def h100_reference_derived():
    # Published shaft-end ratings and LP speeds; torque is derived by P/omega.
    variants = [
        {"variant": "60HZ_3600RPM", "power_kw": 107650.0, "lp_speed_rpm": 3600.0},
        {"variant": "50HZ_3000RPM", "power_kw": 119900.0, "lp_speed_rpm": 3000.0},
    ]
    for x in variants:
        omega = 2.0 * math.pi * x["lp_speed_rpm"] / 60.0
        x["omega_rad_s"] = omega
        x["derived_lp_shaft_end_torque_kNm"] = (x["power_kw"] * 1000.0 / omega) / 1000.0
        x["provenance"] = "DERIVED_FROM_OEM_PUBLISHED_RATING_AND_LP_SPEED; not measured torque and not a fitted parameter"
    return {"source_boundary": "MHI published reference values already registered in config/h100_parameter_register.json",
            "points": variants,
            "not_identified": ["HP rotor inertia", "LP rotor inertia", "HP/LP internal turbine torque split", "process compressor torque", "compressor/turbine maps", "gas-path mass flows"]}


def main():
    global REPORT
    parser = argparse.ArgumentParser(
        description="Reproduire la campagne de calibration sur les jeux publics SMART-GTPP et UCI."
    )
    parser.add_argument(
        "--output-dir", type=Path, default=REPORT,
        help="Dossier de sortie des résultats (défaut : reports/public_data_calibration)."
    )
    args = parser.parse_args()
    REPORT = args.output_dir.resolve()
    REPORT.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT))
    from calibrate_smart_gtpp import run as run_smart
    from evaluate_uci_holdout import run as run_uci

    smart_audit = audit_smart()
    uci_audit = audit_uci()
    _json_dump(REPORT / "smart_gtpp_data_quality.json", smart_audit)
    _json_dump(REPORT / "uci_microturbine_data_quality.json", uci_audit)

    smart_dir = REPORT / "SMART-GTPP"
    smart_fit = run_smart(str(SMART), str(smart_dir), test_size=.25, seed=42, cv_folds=3)
    smart_pred = pd.read_csv(smart_dir / "smart_gtpp_holdout_predictions.csv")
    y = smart_pred.EP_measured.to_numpy(float); p = smart_pred.EP_predicted.to_numpy(float)
    boot = bootstrap_metrics(y, p)
    # Output quartile stratification is diagnostic only; it does not claim physical load regimes.
    bins = pd.qcut(smart_pred.EP_measured, q=4, duplicates="drop")
    regime = []
    for label, ix in smart_pred.groupby(bins, observed=True).groups.items():
        z = smart_pred.loc[ix]
        regime.append({"output_band": str(label), "n": int(len(z)),
                       "mae": float(np.mean(np.abs(z.EP_predicted-z.EP_measured))),
                       "rmse": float(np.sqrt(np.mean((z.EP_predicted-z.EP_measured)**2)))})
    smart_fit["bootstrap_iid_holdout_intervals"] = boot
    smart_fit["descriptive_output_quartile_metrics"] = regime
    _json_dump(smart_dir / "smart_gtpp_extended_report.json", smart_fit)

    uci_dir = REPORT / "UCI-Micro-Gas-Turbine"
    uci = run_uci(str(UCI), str(uci_dir / "uci_fopdt_holdout.json"), max_delay_s=30.0)
    # Explicitly record bound contact, as it limits parameter interpretation.
    delay = uci["identified_model"]["parameters"]["dead_time_s"]
    uci["identified_model"]["dead_time_bound_check"] = {
        "upper_bound_s": 30.0, "estimate_s": delay,
        "near_upper_bound": bool(delay >= 29.0),
        "interpretation": "If near bound, delay is weakly identified/censored by the chosen search bound; increase bound only with physical justification and rerun holdout."}
    _json_dump(uci_dir / "uci_fopdt_holdout.json", uci)

    h100 = h100_reference_derived()
    _json_dump(REPORT / "h100_reference_derived_points.json", h100)

    status = {
      "release": "7.8-REV6-RESEARCH-PROTOTYPE",
      "overall_status": "PARTIAL_CALIBRATION_AND_IDENTIFICATION; NOT_H100_EXPERIMENTALLY_CALIBRATED",
      "phase_status": {
        "1_data_preparation": "EXECUTED_FOR_SMART_GTTP_AND_UCI; H100_SCADA_NOT_AVAILABLE",
        "2_thermodynamic_calibration": "NOT_IDENTIFIABLE_FOR_H100; no synchronized H100 gas-path states/maps/flows",
        "3_energy_calibration": "PARTIAL: SMART-GTPP EP surrogate benchmark; H100 internal component powers and fuel efficiency NOT_IDENTIFIED",
        "4_mechanical_calibration": "PARTIAL: LP shaft-end rated torque DERIVED from published P and n; HP/LP inertias and torque split NOT_IDENTIFIED",
        "5_dynamic_calibration": "EXECUTED_FOR_UCI_MICROTURBINE_VOLTAGE_TO_ELECTRICAL_POWER_ONLY; NOT_TRANSFERABLE_TO_H100",
        "6_independent_validation": "EXECUTED_ON_UCI_EXPERIMENTS_4_AND_22; SMART random IID holdout only; no independent H100 validation"
      },
      "calibrated_or_identified_scope": [
        "SMART-GTPP dataset-specific electrical-power surrogate",
        "UCI microturbine empirical command-voltage-to-electrical-power FOPDT model",
        "H100 LP shaft-end rated torque reference derived from OEM-published power and speed"
      ],
      "explicitly_not_calibrated": [
        "H100 compressor efficiency/map", "H100 HP turbine efficiency/map", "H100 LP turbine efficiency/map",
        "H100 combustor pressure loss and efficiency", "H100 air/fuel/cooling/bleed/extraction flows",
        "H100 shaft inertias", "H100 HP/LP transient torque balance", "H100 heat-transfer time constants"
      ],
      "transfer_rule": "No SMART-GTPP or UCI coefficient, model weight, efficiency, inertia or dynamic constant is transferred to H100.",
      "uncertainty_rule": "SMART intervals are IID bootstrap diagnostics only. UCI time-correlated holdout does not receive IID bootstrap intervals. H100 derived torque has no uncertainty interval because source uncertainties were not supplied.",
      "data_paths_relative": ["data/public/SMART-GTPP/GTPP-DATASET.csv", "data/public/UCI_Micro_Gas_Turbine/combined_train_test.csv", "config/h100_parameter_register.json"]
    }
    _json_dump(REPORT / "campaign_status.json", status)

    lines = [
      "# Calibration sur les données publiques disponibles",
      "",
      "## Périmètre et règle de provenance",
      "Cette campagne utilise SMART-GTPP, UCI Micro Gas Turbine et les références nominales H-100 déjà enregistrées. SMART-GTPP et UCI sont des machines distinctes de la H-100. Aucun coefficient, rendement, poids ML, inertie ou constante de temps issu de ces jeux n'est transféré à la H-100.",
      "",
      "## 1. Préparation des données",
      f"- SMART-GTPP : {smart_audit['rows']} lignes brutes, {smart_audit['exact_duplicates']} doublons exacts, {smart_audit['missing_cells']} cellules manquantes. Pas d'horodatage; unités et définitions de tags non entièrement vérifiées.",
      f"- UCI : {uci_audit['rows']} lignes, {uci_audit['train_rows']} train, {uci_audit['test_rows']} test; temps contrôlé par expérience. Les expériences officielles test sont conservées hors ajustement.",
      "- Les régimes SMART ci-dessous sont des quartiles de la sortie EP pour analyser les erreurs, pas des états physiques certifiés.",
      "",
      "## 2. Calibration thermodynamique",
      "**Non réalisée pour H-100.** Les rendements compresseur/HP/LP, cartes, débit d'air, débit combustible, refroidissement et pertes combustor ne sont pas identifiables sans mesures de stations et données OEM détaillées. Les propriétés Cp(T) génériques restent des approximations, pas des coefficients calibrés.",
      "",
      "## 3. Calibration énergétique",
      f"- SMART-GTPP : modèle sélectionné {smart_fit['selected_model_by_training_CV_RMSE']}; holdout aléatoire MAE={smart_fit['locked_holdout_metrics']['MAE']:.4f}, RMSE={smart_fit['locked_holdout_metrics']['RMSE']:.4f}, R²={smart_fit['locked_holdout_metrics']['R2']:.4f}. Unité EP non confirmée par dictionnaire complet.",
      "- Ce résultat calibre un surrogate statistique EP propre au jeu SMART-GTPP; il ne donne pas les puissances internes compresseur/HP/LP ni le rendement thermique H-100.",
      f"- Bootstrap IID à 95 % sur le holdout : MAE [{smart_fit['bootstrap_iid_holdout_intervals']['MAE']['p2_5']:.3f} ; {smart_fit['bootstrap_iid_holdout_intervals']['MAE']['p97_5']:.3f}], RMSE [{smart_fit['bootstrap_iid_holdout_intervals']['RMSE']['p2_5']:.3f} ; {smart_fit['bootstrap_iid_holdout_intervals']['RMSE']['p97_5']}], R² [{smart_fit['bootstrap_iid_holdout_intervals']['R2']['p2_5']:.4f} ; {smart_fit['bootstrap_iid_holdout_intervals']['R2']['p97_5']:.4f}]. Ces bornes sont conditionnelles à l'hypothèse IID et ne couvrent pas l'incertitude de campagne.",
      "- RMSE descriptives par quartile de EP mesurée : " + "; ".join(f"{x['rmse']:.3f}" for x in regime) + ". Ces quartiles de sortie ne sont pas des régimes physiques certifiés.",
      "- Importance par permutation non causale : " + ", ".join(list(smart_fit['permutation_importance_holdout'])[:4]) + ". Les unités et définitions de tags doivent être confirmées avant interprétation physique.",
      "",
      "## 4. Calibration mécanique",
      "- Couple nominal LP côté arbre de sortie calculé par T=P/ω à partir de la puissance et vitesse nominales publiées. C'est un point de référence dérivé, pas une mesure ni un ajustement d'inertie.",
    ]
    for x in h100['points']:
      lines.append(f"- {x['variant']}: {x['derived_lp_shaft_end_torque_kNm']:.2f} kN·m à {x['lp_speed_rpm']:.0f} rpm (P={x['power_kw']:.0f} kW).")
    lines += [
      "- Inerties HP/LP, couples internes, couple compresseur procédé et accélérations transitoires restent non identifiés.",
      "",
      "## 5. Calibration dynamique",
      f"- UCI : FOPDT empirique tension de commande → puissance électrique. Paramètres: P(3V)={uci['identified_model']['parameters']['steady_power_at_3v_w']:.2f} W, gain linéaire={uci['identified_model']['parameters']['linear_gain_w_per_v']:.2f} W/V, gain quadratique={uci['identified_model']['parameters']['quadratic_gain_w_per_v2']:.4f} W/V², tau={uci['identified_model']['parameters']['time_constant_s']:.2f} s, retard={delay:.2f} s.",
      f"- Holdout officiel (expériences 4 et 22): MAE={uci['independent_test_metrics']['MAE_W']:.2f} W, RMSE={uci['independent_test_metrics']['RMSE_W']:.2f} W, R²={uci['independent_test_metrics']['R2']:.4f}.",
      "- Détail par expérience : " + "; ".join(f"ex. {x['experiment']}, RMSE {x['FOPDT_RMSE_W']:.2f} W / R² {x['FOPDT_R2']:.4f} (statique RMSE {x['static_map_RMSE_W']:.2f} W)" for x in uci['per_experiment_test_metrics']) + ".",
      "- L'écart marqué entre expériences montre une robustesse inter-expériences limitée. Ce modèle ne représente pas les dynamiques HP/LP H-100.",
      "",
      "## 6. Validation indépendante et incertitudes",
      "- UCI : expériences 4 et 22 non utilisées pour l'ajustement; métriques calculées séparément et globalement.",
      "- SMART : holdout IID aléatoire et bootstrap IID des métriques; l'absence d'horodatage empêche une validation chronologique.",
      "- Les intervalles bootstrap ne sont pas des intervalles de confiance de campagne ni des incertitudes de capteur. Aucun intervalle H-100 n'est déclaré sans incertitudes sources.",
      "",
      "## Décision technique",
      "La campagne apporte une campagne reproductible et des résultats quantifiés sur les données réellement disponibles. Le statut reste PARTIAL_CALIBRATION. Une calibration thermodynamique et dynamique H-100 exige des tags SCADA synchronisés, des unités, des incertitudes, des cartes OEM et un holdout H-100 indépendant.",
      "",
      "## Reproduction",
      "```bash",
      "python -m calibration.public_data_campaign",
      "python -m pytest -q -ra",
      "```",
      ""
    ]
    (REPORT / "PUBLIC_DATA_CALIBRATION_REPORT_FR.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"smart": smart_fit["locked_holdout_metrics"], "uci": uci["independent_test_metrics"], "h100_torque": [x["derived_lp_shaft_end_torque_kNm"] for x in h100["points"]], "status": status["overall_status"]}, indent=2))

if __name__ == "__main__":
    main()
