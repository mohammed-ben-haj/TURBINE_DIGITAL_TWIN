import numpy as np
import pytest
from reliability.measurement_quality import summarize_channel,residual_health
from scada.smart_gtpp import load_dataset, FEATURES, TARGET

def test_measurement_quality_flags_nonfinite():
    r=summarize_channel([1,2,3,float('nan')])
    assert r['non_finite_n']==1 and r['status'].startswith('STATISTICAL')

def test_residual_health():
    r=residual_health([2,4],[1,5])
    assert r['bias']==0 and r['mae']==1 and r['rmse']==1

def test_residual_rejects_bad_shape():
    with pytest.raises(ValueError): residual_health([1,2],[1])

def test_smart_gtpp_schema_and_rows():
    d=load_dataset('data/public/SMART-GTPP/GTPP-DATASET.csv')
    assert len(d)==7893 and list(d.columns)==FEATURES+[TARGET]
