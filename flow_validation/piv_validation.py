from __future__ import annotations
import numpy as np
import pandas as pd

REQUIRED={'x','y','z','u_measured','v_measured','w_measured','u_model','v_model','w_model'}

def compare_velocity_fields(path):
    """Compare matched PIV/CFD vectors in a normalized CSV coordinate frame.

    The caller must document coordinate and velocity units and ensure rows are
    spatially registered. This utility does not perform PIV image processing.
    """
    df=pd.read_csv(path)
    missing=REQUIRED-set(df.columns)
    if missing: raise ValueError(f'PIV comparison CSV missing columns: {sorted(missing)}')
    a=df[['u_measured','v_measured','w_measured']].to_numpy(float)
    b=df[['u_model','v_model','w_model']].to_numpy(float)
    good=np.isfinite(a).all(axis=1)&np.isfinite(b).all(axis=1)
    if good.sum()<3: raise ValueError('At least three finite matched velocity vectors are required')
    err=b[good]-a[good]
    speed_a=np.linalg.norm(a[good],axis=1); speed_b=np.linalg.norm(b[good],axis=1)
    return {"n_matched_vectors":int(good.sum()),"excluded_nonfinite_rows":int((~good).sum()),
            "vector_component_mae":float(np.mean(np.abs(err))),
            "vector_component_rmse":float(np.sqrt(np.mean(err**2))),
            "speed_magnitude_mae":float(np.mean(np.abs(speed_b-speed_a))),
            "speed_magnitude_rmse":float(np.sqrt(np.mean((speed_b-speed_a)**2))),
            "status":"PIV_CFD_FIELD_COMPARISON_ONLY; no H100 compressor validation implied",
            "required_metadata":["coordinate units","velocity units","measurement plane","spatial registration method","uncertainty"]}
