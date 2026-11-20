from pathlib import Path
import argparse, json
from validation_v72.thermo_reference import compare_internal_air_model
from validation_v72.component_record import create_component_register

p=argparse.ArgumentParser(description='Run V7.2 validation readiness checks')
p.add_argument('--outdir',default='reports/v72')
a=p.parse_args(); out=Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
thermo=compare_internal_air_model()
(out/'thermodynamic_reference_crosscheck.json').write_text(json.dumps(thermo,indent=2),encoding='utf-8')
register=create_component_register(out/'component_validation_register.json')
summary={'project':'TURBINE DIGITAL TWIN V7.2','thermodynamic_reference':thermo,
         'component_register_status':register['global_status'],
         'experimental_validation':'PENDING_EXTERNAL_INDEPENDENT_MEASUREMENTS',
         'map_calibration':'PENDING_OEM_OR_TEST_MAP_CSV',
         'uncertainty':'API_AVAILABLE_REQUIRES_ENGINEERING_INPUT_DISTRIBUTIONS',
         'multi_regime':'EXISTING_SYNTHETIC_SCREENING_CAMPAIGN_IS_NOT_PLANT_VALIDATION'}
(out/'V72_VALIDATION_READINESS.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps({'outdir':str(out),'thermo_max_abs_cp_error_pct':thermo['max_abs_cp_error_pct'],'status':summary['experimental_validation']},indent=2))
