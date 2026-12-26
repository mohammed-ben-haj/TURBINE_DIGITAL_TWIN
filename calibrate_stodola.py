"""Fit turbine Stodola coefficient on train CSV and optionally score a separate holdout."""
import argparse
import json
from pathlib import Path
from calibration.fit_stodola import fit_stodola_csv
from calibration.holdout_validation import validate_stodola_external_holdout

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("train_csv")
    parser.add_argument("--holdout-csv",default=None)
    parser.add_argument("--output",default="reports/calibration/stodola_calibration.json")
    args=parser.parse_args()
    report=fit_stodola_csv(args.train_csv)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    if args.holdout_csv:
        report["external_holdout"]=validate_stodola_external_holdout(args.train_csv,args.holdout_csv)
        report["status"]="TRAIN_FIT_WITH_SEPARATE_HOLDOUT_METRICS_REVIEW_REQUIRED"
    else:
        report["status"]="TRAIN_FIT_ONLY_HOLDOUT_NOT_PROVIDED"
    with open(args.output,"w",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
    print(json.dumps(report,indent=2,ensure_ascii=False))
