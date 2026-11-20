"""Traceable component validation records; never upgrades status without evidence."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json

COMPONENTS=['thermodynamics','compressor','combustion','turbine','cooling','shaft','mass_balance','energy_balance','instrumentation']

def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def create_component_register(output_path, evidence_files=None):
    evidence_files=evidence_files or {}
    records=[]
    for name in COMPONENTS:
        files=evidence_files.get(name,[])
        evidence=[]
        for p in files:
            p=Path(p)
            if p.is_file(): evidence.append({'path':str(p),'sha256':sha256(p)})
        records.append({'component':name,'status':'NOT_VALIDATED' if not evidence else 'EVIDENCE_ATTACHED_REVIEW_REQUIRED',
                        'evidence':evidence,'acceptance_criteria':'Must be defined from OEM specification, traceable reference data and declared uncertainty.',
                        'reviewer':None,'review_date_utc':None,'limitations':[]})
    report={'schema_version':'1.0','created_utc':datetime.now(timezone.utc).isoformat(),
            'project':'TURBINE DIGITAL TWIN V7.2','records':records,
            'global_status':'NOT_INDUSTRIALLY_QUALIFIED','rule':'Evidence presence alone does not constitute validation or qualification.'}
    Path(output_path).parent.mkdir(parents=True,exist_ok=True)
    Path(output_path).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    return report
