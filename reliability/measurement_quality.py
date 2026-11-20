"""Generic sensor-data quality checks; statistical limits are not trip limits."""
from __future__ import annotations
import math
import numpy as np

def summarize_channel(values):
    x=np.asarray(list(values),dtype=float)
    if x.size==0: raise ValueError('Empty channel')
    finite=np.isfinite(x); v=x[finite]
    if not v.size: raise ValueError('No finite values')
    q1,med,q3=np.quantile(v,[.25,.5,.75]); iqr=q3-q1
    flags=(v<q1-1.5*iqr)|(v>q3+1.5*iqr)
    return {'n':int(x.size),'finite_n':int(v.size),'non_finite_n':int((~finite).sum()),
      'min':float(v.min()),'max':float(v.max()),'median':float(med),'iqr':float(iqr),
      'iqr_screen_flags':int(flags.sum()),'status':'STATISTICAL_SCREEN_ONLY_NOT_ENGINEERING_ALARM'}

def residual_health(measured, predicted, uncertainty=None):
    y=np.asarray(measured,dtype=float); p=np.asarray(predicted,dtype=float)
    if y.shape!=p.shape or y.size==0 or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError('Measured/predicted arrays must be finite, non-empty and same shape')
    r=y-p; result={'bias':float(r.mean()),'mae':float(np.abs(r).mean()),
      'rmse':float(np.sqrt(np.mean(r*r))),'max_abs_residual':float(np.abs(r).max()),
      'n':int(r.size),'status':'RESIDUAL_DIAGNOSTIC_NOT_FAULT_CLASSIFICATION'}
    if uncertainty is not None:
        s=np.asarray(uncertainty,dtype=float)
        if s.shape!=r.shape or not np.isfinite(s).all() or (s<=0).any(): raise ValueError('Uncertainty must be positive, finite and same shape')
        z=r/s; result['normalized_residual_rms']=float(np.sqrt(np.mean(z*z)))
    return result
