from __future__ import annotations
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')

def main():
    from h100.reference_performance import load_lp_curves, predict_shaft_output_mw
    curves=load_lp_curves()
    h100={"status":"REFERENCE_CURVES_LOADED_APPROXIMATE_DIGITIZATION",
          "points":len(curves),"variants":sorted(curves.variant.unique().tolist()),
          "loads_pct":sorted(curves.load_pct.unique().tolist()),
          "source":"MHI H-100 Mechanical Drive brochure; plotted curves at 15 C",
          "warning":"Graph readings manually digitized; not OEM tabulated data; no temperature/pressure correction applied.",
          "nominal_curve_checks":{
             "60Hz_3600RPM_100pct":predict_shaft_output_mw('60HZ_3600RPM',3600,100),
             "50Hz_3000RPM_100pct":predict_shaft_output_mw('50HZ_3000RPM',3000,100)}}
    h100["environmental_correction_curves"]={
        "status":"OFFICIAL_CURVES_IDENTIFIED_DIGITIZATION_PENDING",
        "temperature_image_url":"https://power.mhi.com/products/gasturbines/lineup/h100/img/index_im05.jpg",
        "barometric_pressure_image_url":"https://power.mhi.com/products/gasturbines/lineup/h100/img/index_im06.jpg",
        "local_images_present":all((ROOT/'data/public/MHI_H100'/n).exists() for n in ('index_im05.jpg','index_im06.jpg')),
        "correction_applied":False}
    h100["simple_cycle_reference"]={"status":"REGISTERED_SEPARATELY_NOT_MIXED_WITH_MECHANICAL_DRIVE",
        "source":"MHI H-100 official product page",
        "60Hz_output_mw":105.7,"50Hz_output_mw":116.4,
        "warning":"Simple-cycle power-generation rating is distinct from mechanical-drive shaft-end output."}
    report={"release":"7.8-PUBLIC-DATA-INTEGRATION","h100_reference_curves":h100,
            "external_datasets":{},"core_model_modified":False,
            "transfer_policy":"No external-machine coefficient or model parameter is transferred to H-100."}
    uci_zip=ROOT/'data/public/UCI_CO_NOx/uci_gas_turbine_co_nox.zip'
    if uci_zip.exists():
        from combustion_emissions.uci_co_nox import load_uci_co_nox,chronological_emission_benchmark
        df=load_uci_co_nox(uci_zip)
        report['external_datasets']['UCI_CO_NOx']={"status":"LOADED",
          "rows":len(df),"years":sorted(df.year.unique().tolist()),
          "missing_cells":int(df.isna().sum().sum()),
          "benchmark":chronological_emission_benchmark(df)}
    else: report['external_datasets']['UCI_CO_NOx']={"status":"NOT_DOWNLOADED","action":"python scripts_download_v78_public_data.py --source uci"}
    mend=ROOT/'data/public/Mendeley_5_68MW'
    if mend.exists() and any(mend.glob('*.xlsx')):
        from scada_data_engineering.mendeley_5_68mw import inspect_mendeley_dataset
        report['external_datasets']['Mendeley_5_68MW']=inspect_mendeley_dataset(mend)
        report['external_datasets']['Mendeley_5_68MW']['status']='INSPECTED_SCHEMA_ONLY_TAGS_REQUIRE_MAPPING'
    else: report['external_datasets']['Mendeley_5_68MW']={"status":"NOT_DOWNLOADED","action":"python scripts_download_v78_public_data.py --source mendeley"}
    darus=ROOT/'data/public/DaRUS_HPC_HPT'
    maps=[]
    if darus.exists():
        from component_maps.inspect_map_file import inspect_map_file
        for p in sorted(darus.glob('*.map')): maps.append(inspect_map_file(p))
    report['external_datasets']['DaRUS_HPC_HPT']={"status":"FORMAT_INSPECTED" if maps else "NOT_DOWNLOADED",
       "files":maps,"action":None if maps else "python scripts_download_v78_public_data.py --source darus"}
    smart_pred=ROOT/'reports/v77/SMART-GTPP/smart_gtpp_holdout_predictions.csv'
    if smart_pred.exists():
        from energy_performance_validation.smart_gtpp_diagnostics import stratify_existing_holdout
        report['external_datasets']['SMART_GTPP']=stratify_existing_holdout(smart_pred)
        report['external_datasets']['SMART_GTPP']['status']='EXISTING_V77_HOLDOUT_REANALYZED'
    # Dataset-specific adapters are ready but must be given NASA/Strathclyde/PIV files.
    for key,rel in [("NASA_CMAPSS","data/public/NASA_CMAPSS"),("Strathclyde_CODLAG","data/public/Strathclyde_CODLAG"),("NASA_JHU_PIV","data/public/NASA_JHU_PIV")]:
        folder=ROOT/rel
        report['external_datasets'][key]={"status":"DATA_NOT_PRESENT","files":len(list(folder.glob('*'))) if folder.exists() else 0,
          "integration":"Adapter/framework included; source files not supplied or downloaded."}
    report['release_status']="PARTIAL_INTEGRATION; H100_REFERENCE_CURVES_ADDED; EXTERNAL_DATASETS_REQUIRE_DOWNLOAD_OR_FORMAT_REVIEW"
    dump(ROOT/'reports/v78/public_data_integration.json',report)
    print(json.dumps(report,indent=2,ensure_ascii=False))
    return 0
if __name__=='__main__': raise SystemExit(main())
