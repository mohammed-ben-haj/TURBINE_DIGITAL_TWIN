"""Fit Stodola swallowing coefficient from independent measured/OEM points."""
import csv, math
from pathlib import Path

def fit_stodola_csv(path):
    required={"mass_flow_kg_s","t3_k","p3_pa","p4_pa"}
    with open(path,newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    if len(rows)<2: raise ValueError("At least two independent measured points are required")
    if not required.issubset(rows[0]): raise ValueError(f"CSV must contain {sorted(required)}")
    estimates=[]
    factors=[]
    for i,row in enumerate(rows,2):
        m,t,p3,p4=(float(row[k]) for k in ("mass_flow_kg_s","t3_k","p3_pa","p4_pa"))
        if not all(math.isfinite(v) for v in (m,t,p3,p4)) or min(m,t,p4)<=0 or p3<=p4:
            raise ValueError(f"Invalid measurement at CSV row {i}")
        factor=p3/math.sqrt(t)*math.sqrt(1-(p4/p3)**2)
        factors.append(factor)
        estimates.append(m/factor)
    k=sum(x*float(r["mass_flow_kg_s"]) for x,r in zip(factors,rows))/sum(x*x for x in factors)
    residuals=[]
    for row in rows:
        m,t,p3,p4=(float(row[x]) for x in ("mass_flow_kg_s","t3_k","p3_pa","p4_pa"))
        pred=k*p3/math.sqrt(t)*math.sqrt(1-(p4/p3)**2)
        residuals.append(pred-m)
    rmse=math.sqrt(sum(x*x for x in residuals)/len(residuals))
    mean_flow=sum(float(r["mass_flow_kg_s"]) for r in rows)/len(rows)
    fmin=min(factors); fmax=max(factors)
    factor_span_relative=(fmax-fmin)/max(abs(sum(factors)/len(factors)),1e-12)
    return {"stodola_k":k,"n_points":len(rows),"flow_rmse_kg_s":rmse,
            "flow_rmse_percent":100*rmse/mean_flow,
            "operating_factor_span_relative":factor_span_relative,
            "operating_factor_coverage":"BROAD_ENOUGH_FOR_IDENTIFICATION_SCREEN" if factor_span_relative>=0.01 else "NARROW_RANGE_REQUIRES_MORE_DIVERSE_POINTS",
            "source_file":str(Path(path)),
            "status":"TRAIN_FIT_REQUIRES_SEPARATE_HOLDOUT_ACCEPTANCE"}
