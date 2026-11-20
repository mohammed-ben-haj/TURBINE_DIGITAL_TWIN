"""Regression utilities for material laws using certified coupon/test datasets.

The functions intentionally require measured CSV data; no synthetic defaults are
silently generated. Results are fits, not material allowables or certification.
"""
import csv, math
import numpy as np
from scipy.optimize import least_squares

def _read(path, required):
    with open(path,newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    if len(rows)<5: raise ValueError("At least five independent test rows are required")
    if not set(required).issubset(rows[0]): raise ValueError(f"CSV columns required: {required}")
    a=np.asarray([[float(r[k]) for k in required] for r in rows],dtype=float)
    if not np.isfinite(a).all(): raise ValueError("Non-finite material test data")
    return a

def fit_larson_miller_csv(path):
    a=_read(path,["stress_mpa","temperature_k","rupture_time_hours"])
    s,t,tr=a.T
    if np.any(s<=0)|np.any(t<=0)|np.any(tr<=0): raise ValueError("Stress, temperature and rupture time must be positive")
    y=np.log10(tr)
    def residual(p):
        A,B,C=p
        return (1000.0*(A-B*np.log10(s))/t-C)-y
    fit=least_squares(residual,[32.5,4.8,20.0],bounds=([0,0,0],[100,30,60]))
    return {"A":float(fit.x[0]),"B":float(fit.x[1]),"C":float(fit.x[2]),
            "n":len(a),"log10_time_rmse":float(np.sqrt(np.mean(fit.fun**2))),
            "status":"FITTED_TEST_DATA_REQUIRES_HOLDOUT_AND_MATERIAL_TRACEABILITY"}

def fit_paris_csv(path):
    a=_read(path,["delta_k_mpa_sqrt_m","da_dn_m_per_cycle"])
    dk,rate=a.T
    if np.any(dk<=0)|np.any(rate<=0): raise ValueError("DeltaK and crack growth rate must be positive")
    slope,intercept=np.polyfit(np.log(dk),np.log(rate),1)
    pred=intercept+slope*np.log(dk)
    return {"C":float(np.exp(intercept)),"m":float(slope),"n":len(a),
            "log_rate_rmse":float(np.sqrt(np.mean((pred-np.log(rate))**2))),
            "status":"FITTED_TEST_DATA_REQUIRES_R_CURVE_AND_THRESHOLD_REVIEW"}

def fit_manson_coffin_csv(path, young_modulus_25c_gpa):
    """Fit Coffin-Manson strain-life constants from strain-controlled fatigue tests."""
    a=_read(path,["temperature_k","total_strain_range","cycles_to_failure"])
    t,dr,nf=a.T
    if young_modulus_25c_gpa<=0 or np.any(t<=0)|np.any(dr<=0)|np.any(nf<=0):
        raise ValueError("Temperature, strain, cycles and Young modulus must be positive")
    E=young_modulus_25c_gpa*1000.0*(1.0-3.5e-4*(t-298.15))
    if np.any(E<=0): raise ValueError("Temperature outside valid modulus correlation")
    target=dr/2.0
    def residual(p):
        sf,ef,b,c=np.exp(p[0]),np.exp(p[1]),-np.exp(p[2]),-np.exp(p[3])
        n2=2.0*nf
        pred=(sf/E)*(n2**b)+ef*(n2**c)
        return np.log(np.maximum(pred,1e-15))-np.log(target)
    x0=np.log([1000.0,0.5,0.08,0.6])
    fit=least_squares(residual,x0,bounds=(np.log([1.0,1e-5,0.005,0.05]),np.log([5000.0,5.0,0.5,1.5])))
    sf,ef,b,c=np.exp(fit.x[0]),np.exp(fit.x[1]),-np.exp(fit.x[2]),-np.exp(fit.x[3])
    return {"sigma_f_prime_mpa":float(sf),"epsilon_f_prime":float(ef),
            "b_elastic_exp":float(b),"c_plastic_exp":float(c),"n":len(a),
            "log_strain_rmse":float(np.sqrt(np.mean(fit.fun**2))),
            "status":"FITTED_TEST_DATA_REQUIRES_HOLDOUT_AND_STRAIN_CONTROL_REVIEW"}
