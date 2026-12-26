"""Identify a classical FOPDT model from the UCI training experiments only."""
import argparse, json
from pathlib import Path
from identification.first_order_dead_time import fit_fopdt_from_uci
parser=argparse.ArgumentParser()
parser.add_argument("csv_path")
parser.add_argument("--max-delay-s",type=float,default=30.0)
parser.add_argument("--out",default="reports/public_data_calibration/uci_fopdt_identification.json")
args=parser.parse_args()
report=fit_fopdt_from_uci(args.csv_path,max_delay_s=args.max_delay_s)
out=Path(args.out); out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(report,indent=2,ensure_ascii=False)); print(f"Report written: {out}")
