import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

ROOT=Path(__file__).resolve().parents[1]

def test_h100_brochure_curve_interpolation_and_domain():
    from h100.reference_performance import predict_shaft_output_mw,H100ReferenceDomainError,apply_environmental_correction
    a=predict_shaft_output_mw('60HZ_3600RPM',3600,100)
    assert 106.0 < a['shaft_output_mw_estimated_from_brochure_graph'] < 109.0
    assert a['status']=='APPROXIMATE_GRAPH_REFERENCE_NOT_OEM_TABULATED'
    mid=predict_shaft_output_mw('60HZ_3600RPM',2700,75)
    assert 70 < mid['shaft_output_mw_estimated_from_brochure_graph'] < 90
    with pytest.raises(H100ReferenceDomainError):
        predict_shaft_output_mw('60HZ_3600RPM',3800,100)
    corr=apply_environmental_correction(100,25,99.0)
    assert corr['corrected_output_mw'] is None
    assert corr['status']=='NOT_EVALUATED_NO_H100_CORRECTION_TABLE'

def test_scada_quality_and_outliers():
    from scada_data_engineering.scada_quality_control import quality_report,robust_outlier_flags
    df=pd.DataFrame({'timestamp':['2024-01-01','2024-01-02','bad'],'p':[1.,1.1,100.]})
    q=quality_report(df,'timestamp')
    assert q['timestamp']['invalid']==1
    f=robust_outlier_flags(df,['p'])
    assert bool(f.iloc[2]['p__outlier'])

def test_uci_co_nox_chronological_split(tmp_path):
    from combustion_emissions.uci_co_nox import load_uci_co_nox,chronological_emission_benchmark
    cols=['AT','AP','AH','AFDP','GTEP','TIT','TAT','CDP','CO','NOX','TEY']
    for year in range(2011,2016):
        x=np.arange(30,dtype=float)
        df=pd.DataFrame({c:(x+i+1) for i,c in enumerate(cols)})
        df.to_csv(tmp_path/f'gt_{year}.csv',index=False)
    data=load_uci_co_nox(tmp_path)
    assert len(data)==150 and set(data.year)==set(range(2011,2016))
    report=chronological_emission_benchmark(data)
    assert report['split']['test_years']==[2014,2015]
    assert report['models']['CO']['n_test']==60
    assert 'NOT H-100' in report['machine_scope']

def test_component_map_interpolation_and_no_extrapolation(tmp_path):
    from component_maps.tabular_map import TabularComponentMap,MapDomainError
    p=tmp_path/'map.csv'
    pd.DataFrame({'speed':[0,1,0,1], 'flow':[0,0,1,1], 'eta':[0,1,1,2]}).to_csv(p,index=False)
    m=TabularComponentMap(p,'speed','flow','eta')
    assert m.evaluate(.5,.5)['value']==pytest.approx(1.0)
    with pytest.raises(MapDomainError): m.evaluate(2,2)

def test_cmapss_grouped_rul_benchmark():
    from prognostics_engine.cmapss import benchmark_rul
    rows=[]
    for unit in range(1,9):
        for cycle in range(1,13):
            row={'unit':unit,'cycle':cycle,'setting_1':0.1,'setting_2':0.2,'setting_3':0.3,
                 'RUL':12-cycle}
            row.update({f'sensor_{i:02d}':float(unit+cycle*i/100) for i in range(1,22)})
            rows.append(row)
    r=benchmark_rul(pd.DataFrame(rows))
    assert r['validation']=='GROUP_HOLDOUT_BY_ENGINE_ID'
    assert r['engine_train_count']+r['engine_test_count']==8

def test_source_registry_provenance_policy():
    obj=json.loads((ROOT/'external_data/registry.json').read_text())
    ids={x['id'] for x in obj['sources']}
    assert {'MHI_H100_BROCHURE','MENDELEY_5_68MW','UCI_CO_NOX_551','DARUS_HPC_HPT','NASA_CMAPSS'} <= ids
    assert 'No parameter' in obj['policy']


def test_piv_vector_field_comparison(tmp_path):
    from flow_validation.piv_validation import compare_velocity_fields
    p=tmp_path/'piv.csv'
    pd.DataFrame({'x':[0,1,0],'y':[0,0,1],'z':[0,0,0],
      'u_measured':[1.,2.,3.],'v_measured':[0.,0.,0.],'w_measured':[0.,0.,0.],
      'u_model':[1.1,1.9,3.0],'v_model':[0.,0.,0.],'w_model':[0.,0.,0.]}).to_csv(p,index=False)
    r=compare_velocity_fields(p)
    assert r['n_matched_vectors']==3 and r['vector_component_rmse']>0
    assert 'no H100' in r['status']
