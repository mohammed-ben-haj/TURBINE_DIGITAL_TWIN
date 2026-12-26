"""Identify command-to-power FOPDT model from official UCI train/test ZIPs."""
import argparse, json
from pathlib import Path
from identification.fopdt_bundle_validation import identify_and_validate_uci_archives

parser = argparse.ArgumentParser()
parser.add_argument("train_zip")
parser.add_argument("test_zip")
parser.add_argument("--max-delay-s", type=float, default=30.0)
parser.add_argument("--out", default="reports/public_data_calibration/uci_archive_holdout.json")
args = parser.parse_args()
report = identify_and_validate_uci_archives(args.train_zip, args.test_zip, max_delay_s=args.max_delay_s)
out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False))
print(f"Report written: {out}")
