"""Run V7.3 numerical physical-integrity checks and write a JSON report."""
import json
from pathlib import Path
from validation_v72.thermodynamic_integrity import run_integrity_audit

if __name__ == "__main__":
    report = run_integrity_audit()
    out = Path("reports/v73")
    out.mkdir(parents=True, exist_ok=True)
    target = out / "thermodynamic_integrity_audit.json"
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nReport written: {target}")
    if report["overall_status"] != "IMPLEMENTATION_CONSISTENCY_PASS":
        raise SystemExit(1)
