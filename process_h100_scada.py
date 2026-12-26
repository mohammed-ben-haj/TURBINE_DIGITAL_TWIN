#!/usr/bin/env python3
"""Run read-only H-100 dual-shaft coupling from timestamped SCADA CSV."""
import argparse, json
from h100.scada_adapter import run_scada_csv

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("csv", help="SCADA CSV matching templates/h100/h100_scada_measurements_template.csv")
p.add_argument("--variant", choices=["60HZ_3600RPM","50HZ_3000RPM"], required=True)
p.add_argument("--hp-inertia-kg-m2", type=float, required=True)
p.add_argument("--lp-inertia-kg-m2", type=float, required=True)
p.add_argument("--initial-hp-rpm", type=float, required=True)
p.add_argument("--initial-lp-rpm", type=float, required=True)
p.add_argument("--output", default="reports/h100/latest_state.json")
a=p.parse_args()
result=run_scada_csv(a.csv,variant=a.variant,hp_inertia_kg_m2=a.hp_inertia_kg_m2,
                     lp_inertia_kg_m2=a.lp_inertia_kg_m2,
                     initial_hp_speed_rpm=a.initial_hp_rpm,
                     initial_lp_speed_rpm=a.initial_lp_rpm,output_json=a.output)
print(json.dumps({k:v for k,v in result.items() if k!="history"},indent=2,ensure_ascii=False))
