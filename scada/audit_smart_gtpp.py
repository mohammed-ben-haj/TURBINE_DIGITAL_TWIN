import argparse, json
from scada.smart_gtpp import audit_dataset
p=argparse.ArgumentParser(description='Audit SMART-GTPP data quality and metadata limitations')
p.add_argument('csv'); p.add_argument('--output',default='reports/smart_gtpp_data_audit.json')
a=p.parse_args(); print(json.dumps(audit_dataset(a.csv,a.output),indent=2))
