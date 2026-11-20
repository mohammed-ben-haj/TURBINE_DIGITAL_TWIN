"""Independent holdout metrics, operating-regime metrics and balance residuals."""
from __future__ import annotations
import csv, math
from pathlib import Path
import numpy as np

def _read(path):
    with open(path,newline='',encoding='utf-8-sig') as f:
        reader=csv.DictReader(f); rows=list(reader); fields=set(reader.fieldnames or [])
    return rows,fields

def validate_prediction_holdout(csv_path, *, measured_col='measured', predicted_col='predicted', regime_col='regime'):
    rows,fields=_read(csv_path)
    if not rows or not {measured_col,predicted_col}.issubset(fields):
        raise ValueError(f"CSV must contain rows and columns {measured_col}, {predicted_col}")
    y=[]; p=[]; regimes=[]
    for i,r in enumerate(rows,start=2):
        a,b=float(r[measured_col]),float(r[predicted_col])
        if not math.isfinite(a) or not math.isfinite(b): raise ValueError(f"Non-finite value at row {i}")
        y.append(a); p.append(b); regimes.append(r.get(regime_col,'UNLABELLED'))
    y=np.asarray(y); p=np.asarray(p); e=p-y
    denom=float(np.sum((y-y.mean())**2)); r2=float(1-np.sum(e*e)/denom) if denom>0 else None
    result={"n":len(y),"mae":float(np.mean(np.abs(e))),"rmse":float(np.sqrt(np.mean(e*e))),
            "bias_pred_minus_measured":float(np.mean(e)),"max_abs_error":float(np.max(np.abs(e))),
            "r2":r2,"status":"INDEPENDENT_HOLDOUT_METRICS_ENGINEERING_REVIEW_REQUIRED",
            "source_file":str(Path(csv_path))}
    by={}
    for label in sorted(set(regimes)):
        ix=np.asarray([v==label for v in regimes]); er=e[ix]
        by[label]={"n":int(ix.sum()),"mae":float(np.mean(np.abs(er))),"rmse":float(np.sqrt(np.mean(er*er))),"bias":float(np.mean(er))}
    result['by_regime']=by
    return result

def validate_balance_csv(csv_path, *, mass_in='mass_in_kg_s', mass_out='mass_out_kg_s', energy_in='energy_in_W', energy_out='energy_out_W'):
    rows,fields=_read(csv_path)
    required={mass_in,mass_out,energy_in,energy_out}
    if not rows or not required.issubset(fields): raise ValueError(f"CSV missing required balance columns: {sorted(required-fields)}")
    out=[]
    for i,r in enumerate(rows,start=2):
        mi,mo,ei,eo=(float(r[k]) for k in (mass_in,mass_out,energy_in,energy_out))
        if not all(math.isfinite(v) for v in (mi,mo,ei,eo)): raise ValueError(f"Non-finite balance input row {i}")
        if min(mi,mo,ei,eo)<0: raise ValueError(f"Negative flow/power row {i}; use signed terms explicitly if required")
        mr=mi-mo; er=ei-eo
        out.append({"row":i,"mass_residual_kg_s":mr,"mass_residual_pct_of_in":100*abs(mr)/max(abs(mi),1e-12),
                    "energy_residual_W":er,"energy_residual_pct_of_in":100*abs(er)/max(abs(ei),1e-12)})
    return {"n":len(out),"rows":out,"max_mass_residual_pct":max(x['mass_residual_pct_of_in'] for x in out),
            "max_energy_residual_pct":max(x['energy_residual_pct_of_in'] for x in out),
            "status":"RESIDUALS_COMPUTED_ACCEPTANCE_THRESHOLDS_MUST_BE_ENGINEERING_SPECIFIED"}
