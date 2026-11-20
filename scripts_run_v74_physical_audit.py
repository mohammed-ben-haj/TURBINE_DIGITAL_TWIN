"""Run V7.4 component equation checks and write a machine-readable report."""
import json
from pathlib import Path
from validation_v74.physical_equation_audit import run_v74_physical_audit

if __name__ == "__main__":
    report = run_v74_physical_audit()
    out = Path("reports/v74")
    out.mkdir(parents=True, exist_ok=True)
    target = out / "physical_equation_audit.json"
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Report written: {target}")
    if report["overall_status"] != "INTERNAL_EQUATION_PASS":
        raise SystemExit(1)
