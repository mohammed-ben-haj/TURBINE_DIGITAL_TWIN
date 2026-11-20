from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd

def stratify_existing_holdout(prediction_csv):
    df=pd.read_csv(prediction_csv)
    required={'EP_measured','EP_predicted'}
    if required-set(df): raise ValueError(f'Prediction file requires {sorted(required)}')
    df['absolute_error']=(df.EP_predicted-df.EP_measured).abs()
    df['output_quantile']=pd.qcut(df.EP_measured,4,duplicates='drop').astype(str)
    out=[]
    for regime,g in df.groupby('output_quantile',observed=True):
        e=g.EP_predicted.to_numpy(float)-g.EP_measured.to_numpy(float)
        out.append({"descriptive_output_quantile":str(regime),"n":len(g),"mae":float(np.mean(np.abs(e))),
                    "rmse":float(np.sqrt(np.mean(e**2))),"bias":float(np.mean(e))})
    return {"scope":"SMART-GTPP dataset-specific power surrogate; not H-100 validation",
            "timestamp_available":False,"regime_definition":"Measured EP quantiles; not OEM physical load bands",
            "metrics_by_output_quantile":out}
