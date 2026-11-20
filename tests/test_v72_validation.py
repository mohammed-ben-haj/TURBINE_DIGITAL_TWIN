import csv
import pytest
from validation_v72.thermo_reference import dry_air_reference, compare_internal_air_model
from validation_v72.uncertainty import propagate_uncertainty, local_sensitivity
from validation_v72.experimental_validation import validate_prediction_holdout, validate_balance_csv
from validation_v72.component_record import create_component_register

def test_reference_air_properties_are_physical():
    r=dry_air_reference(300)
    assert 990 < r['cp_J_kgK'] < 1020
    assert 1.3 < r['gamma'] < 1.5

def test_internal_cp_crosscheck_runs():
    r=compare_internal_air_model([250,300,500,800])
    assert r['n_points']==4 and r['max_abs_cp_error_pct']<10

def test_uncertainty_and_sensitivity():
    f=lambda x: 2*x
    u=propagate_uncertainty(f,{'x':3.0},{'x':0.1},samples=2000)
    assert abs(u['mean']-6)<0.03
    s=local_sensitivity(f,{'x':3.0},{'x':1.0})
    assert abs(s['sensitivities']['x']['normalized_elasticity']-1)<1e-5

def test_holdout_metrics(tmp_path):
    p=tmp_path/'holdout.csv'; p.write_text('regime,measured,predicted\na,1,1.1\nb,2,1.9\n')
    r=validate_prediction_holdout(p)
    assert r['n']==2 and r['rmse']>0 and len(r['by_regime'])==2

def test_balance_residuals(tmp_path):
    p=tmp_path/'bal.csv'; p.write_text('mass_in_kg_s,mass_out_kg_s,energy_in_W,energy_out_W\n10,9.9,1000,990\n')
    r=validate_balance_csv(p)
    assert r['max_mass_residual_pct']==pytest.approx(1.0)
    assert r['max_energy_residual_pct']==pytest.approx(1.0)

def test_component_register_stays_unqualified(tmp_path):
    r=create_component_register(tmp_path/'register.json')
    assert r['global_status']=='NOT_INDUSTRIALLY_QUALIFIED'
    assert all(x['status']=='NOT_VALIDATED' for x in r['records'])
