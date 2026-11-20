import csv
import math
from pathlib import Path
import pytest
from physics.fuel_properties import estimate_gas_lhv_mj_kg, estimate_gas_lhv_from_string
from identification.gas_path_analysis import analyze_gas_path_csv
from validation.multivariate_validation import validate_multivariate_csv
from calibration.map_calibration import load_adaptive_compressor_map
from materials.thermomechanical_history import ThermomechanicalHistoryEvaluator
from physics.thermodynamics import FluidThermodynamics as T
from ml.physics_constrained_residual import BoundedResidualCorrector


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)


def test_methane_lhv_and_composition_validation():
    r=estimate_gas_lhv_mj_kg({"CH4":1.0})
    assert r["lhv_mj_kg"] == pytest.approx(50.0)
    assert r["status"].startswith("COMPOSITION_BASED")
    assert estimate_gas_lhv_from_string("CH4:0.95, C2H6:0.05")["lhv_mj_kg"] > 47
    with pytest.raises(ValueError): estimate_gas_lhv_mj_kg({"CH4":0.9})


def test_gas_path_analysis_from_station_measurements(tmp_path):
    rows=[]
    for i in range(7):
        ta=285.0+i*1.5; pa=100000.0+i*250.0; prc=10.0; prt=8.0
        t2s=T.temp_from_entropy_air(ta,prc)
        h2=T.enthalpy_air(ta)+(T.enthalpy_air(t2s)-T.enthalpy_air(ta))/0.86
        t2=T.temp_from_enthalpy_air(h2)
        t3=1400.0+i*2; p3=pa*prc*0.96; p4=p3/prt
        t4s=T.temp_from_entropy_gas(t3,prt)
        h4=T.enthalpy_gas(t3)-0.89*(T.enthalpy_gas(t3)-T.enthalpy_gas(t4s))
        t4=T.temp_from_enthalpy_gas(h4)
        rows.append(dict(T_amb_k=ta,P_amb_pa=pa,T2_k=t2,P2_pa=pa*prc,T3_k=t3,P3_pa=p3,T4_k=t4,P4_pa=p4))
    p=tmp_path/"stations.csv"; write_csv(p,list(rows[0]),rows)
    r=analyze_gas_path_csv(p)
    assert r["parameter_estimates"]["compressor_efficiency"]["mean"] == pytest.approx(0.86, abs=1e-4)
    assert r["parameter_estimates"]["turbine_efficiency"]["mean"] == pytest.approx(0.89, abs=1e-4)


def test_multivariate_validation_metrics(tmp_path):
    p=tmp_path/"holdout.csv"
    write_csv(p,["p_meas","p_pred","p_u","t_meas","t_pred"],[
        {"p_meas":10,"p_pred":11,"p_u":1,"t_meas":500,"t_pred":502},
        {"p_meas":12,"p_pred":11,"p_u":1,"t_meas":510,"t_pred":508},
    ])
    r=validate_multivariate_csv(p,channels={"power":("p_meas","p_pred","p_u"),"temperature":("t_meas","t_pred",None)})
    assert r["channels"]["power"]["rmse"] == pytest.approx(1.0)
    assert r["global_reduced_chi_square"] == pytest.approx(1.0)


def test_adaptive_map_never_extrapolates(tmp_path):
    p=tmp_path/"map.csv"; rows=[]
    for n in (0.8,1.0,1.1):
        for m in (0.8,1.0,1.2):
            rows.append({"corrected_speed_rel":n,"corrected_flow_rel":m,
                         "pressure_ratio":1+8*n*n*(1.2-.2*m),"efficiency":.86-.03*(m-n)**2})
    write_csv(p,list(rows[0]),rows)
    model=load_adaptive_compressor_map(p)
    pr,eta=model.evaluate(.95,1.0)
    assert pr>1 and 0<eta<=1
    with pytest.raises(ValueError): model.evaluate(1.5,1.5)


def test_thermomechanical_history_does_not_claim_rul_without_calibration():
    ev=ThermomechanicalHistoryEvaluator()
    r=ev.evaluate([{"duration_hours":10,"metal_temperature_k":1100,"stress_mpa":100,"strain_range":.004,"cycles":5}])
    assert r["parameter_status"] == "ILLUSTRATIVE_UNCALIBRATED"
    assert r["rul_status"].startswith("NOT_ESTIMATED")


def test_bounded_residual_corrector_uses_separate_holdout(tmp_path):
    fields=["load","ambient","residual"]
    train=[{"load":i,"ambient":280+i,"residual":0.1*i+0.02*(280+i)} for i in range(20)]
    hold=[{"load":i+30,"ambient":310+i,"residual":0.1*(i+30)+0.02*(310+i)} for i in range(5)]
    a=tmp_path/"train.csv"; b=tmp_path/"hold.csv"
    write_csv(a,fields,train); write_csv(b,fields,hold)
    model=BoundedResidualCorrector(["load","ambient"],max_abs_correction=0.5)
    report=model.fit_csv(a,b)
    assert report["n_holdout"] == 5
    out=model.correction({"load":1,"ambient":281},physical_validator=lambda c: abs(c)<=.5)
    assert abs(out["applied_correction"])<=.5
    assert out["accepted"]
