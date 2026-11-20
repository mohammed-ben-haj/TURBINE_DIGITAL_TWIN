"""Audit one UCI micro-gas-turbine CSV file without changing its row order."""
import argparse, json
from pathlib import Path
from validation_v73.microturbine_dataset import audit_microturbine_dataset

parser = argparse.ArgumentParser()
parser.add_argument("csv_path")
parser.add_argument("--out", default="reports/v73/uci_microturbine_audit.json")
args = parser.parse_args()
report = audit_microturbine_dataset(args.csv_path)
out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False))
print(f"Report written: {out}")
