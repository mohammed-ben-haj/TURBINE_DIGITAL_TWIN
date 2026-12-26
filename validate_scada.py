"""Score a V70 model against an independent timestamped SCADA holdout."""
import argparse, json
from pathlib import Path
from core.engineering_model import V70EngineeringModel
from validation.scada_validation import validate_scada_holdout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("train_csv", help="separate historical training/provenance CSV")
    p.add_argument("holdout_csv", help="untouched timestamped SCADA holdout CSV")
    p.add_argument("--combustion-mode",choices=("cantera","reduced"),default="cantera")
    p.add_argument("--config",default=None)
    p.add_argument("--output",default="reports/validation/scada_holdout_report.json")
    a=p.parse_args()
    model=V70EngineeringModel.from_config(a.config,combustion_mode=a.combustion_mode)
    report=validate_scada_holdout(model,a.train_csv,a.holdout_csv)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    with open(a.output,"w",encoding="utf-8") as f: json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(json.dumps({k:v for k,v in report.items() if k!="point_results"},indent=2,ensure_ascii=False))

if __name__=="__main__": main()
