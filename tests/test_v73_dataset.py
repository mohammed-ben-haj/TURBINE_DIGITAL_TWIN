import pytest
from validation_v73.microturbine_dataset import audit_microturbine_dataset, load_microturbine_csv


def test_uci_loader_preserves_non_monotonic_source_order_and_flags(tmp_path):
    p=tmp_path/'ex.csv'
    p.write_text('ensemble,experience,time,input_voltage,el_power\ntrain,ex_4,2,3,1000\ntrain,ex_4,1,5,1200\n',encoding='utf-8')
    report=audit_microturbine_dataset(p)
    assert report['row_count']==2
    assert report['experiments'][0]['time_monotonic_increasing'] is False
    assert report['experiments'][0]['time_decreasing_steps']==1


def test_uci_loader_rejects_missing_columns(tmp_path):
    p=tmp_path/'bad.csv'; p.write_text('time,input_voltage\n1,3\n')
    with pytest.raises(ValueError,match='Missing required columns'):
        load_microturbine_csv(p)


def test_uci_loader_rejects_voltage_outside_declared_range(tmp_path):
    p=tmp_path/'bad.csv'
    p.write_text('ensemble,experience,time,input_voltage,el_power\ntrain,ex_1,1,12,1000\n')
    with pytest.raises(ValueError,match='outside documented'):
        load_microturbine_csv(p)


def test_classical_fopdt_identification_uses_training_only(tmp_path):
    import csv, math
    from identification.first_order_dead_time import fit_fopdt_from_uci
    p=tmp_path/'synthetic_uci.csv'
    with p.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['ensemble','experience','time','input_voltage','el_power'])
        for exp,offset in [('ex_a',0.0),('ex_b',100.0)]:
            y=950.0
            for i in range(180):
                t=float(i)
                u=3.0 if i<35 or 100<=i<130 else 7.5
                target=950.0+330.0*(u-3.0)/4.5
                y += (1-math.exp(-1/8.0))*(target-y)
                w.writerow(['train',exp,t+offset,u,y])
        for i in range(10):
            w.writerow(['test','ex_holdout',float(i),3.0,950.0])
    report=fit_fopdt_from_uci(p,max_delay_s=15)
    assert report['method']=='CLASSICAL_NONLINEAR_LEAST_SQUARES_NOT_AI_OR_ML'
    assert report['test_experiments_used']==[]
    assert set(report['training_experiments_used'])=={'ex_a','ex_b'}
    assert report['parameters']['time_constant_s']>0
