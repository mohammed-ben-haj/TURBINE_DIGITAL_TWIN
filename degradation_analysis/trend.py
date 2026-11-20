from __future__ import annotations
import numpy as np
import pandas as pd

def rolling_health_indicators(df, columns, window=24):
    """Generic rolling median/MAD drift indicators; no H-100 failure threshold."""
    out=pd.DataFrame(index=df.index)
    for c in columns:
        x=pd.to_numeric(df[c],errors='coerce')
        med=x.rolling(window,min_periods=max(3,window//3)).median()
        baseline=x.expanding(min_periods=max(5,window)).median()
        scale=(x.expanding(min_periods=max(5,window)).apply(lambda z: np.nanmedian(np.abs(z-np.nanmedian(z))),raw=True)*1.4826)
        out[f'{c}_rolling_median']=med
        out[f'{c}_robust_drift_score']=(med-baseline)/scale.replace(0,np.nan)
    return out
