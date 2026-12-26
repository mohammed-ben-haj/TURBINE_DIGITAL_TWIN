#!/usr/bin/env python3
"""Score a chronologically independent H-100 SCADA holdout (no fitting)."""
import argparse, json
from pathlib import Path
from h100.scada_adapter import validate_independent_holdout

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("train_csv")
p.add_argument("holdout_csv")
p.add_argument("--variant", choices=["60HZ_3600RPM","50HZ_3000RPM"], required=True)
p.add_argument("--hp-inertia-kg-m2", type=float, required=True)
p.add_argument("--lp-inertia-kg-m2", type=float, required=True)
p.add_argument("--output", default="reports/h100/holdout_validation.json")
a=p.parse_args()
report=validate_independent_holdout(a.train_csv,a.holdout_csv,variant=a.variant,
                                    hp_inertia_kg_m2=a.hp_inertia_kg_m2,
                                    lp_inertia_kg_m2=a.lp_inertia_kg_m2)
Path(a.output).parent.mkdir(parents=True,exist_ok=True)
Path(a.output).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k!="predictions"},indent=2,ensure_ascii=False))
