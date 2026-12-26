"""Evaluate compressor/turbine performance maps on a separate holdout CSV."""
import argparse
import json
from pathlib import Path
from calibration.map_calibration import validate_performance_map_holdout

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind",choices=("compressor","turbine"))
    parser.add_argument("train_csv")
    parser.add_argument("holdout_csv")
    parser.add_argument("--output",default="reports/validation/map_holdout_report.json")
    args=parser.parse_args()
    report=validate_performance_map_holdout(args.train_csv,args.holdout_csv,kind=args.kind)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output,"w",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
    print(json.dumps(report,indent=2,ensure_ascii=False))
