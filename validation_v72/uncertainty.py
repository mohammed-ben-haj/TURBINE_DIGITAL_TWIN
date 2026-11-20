"""Monte-Carlo uncertainty propagation and local normalized sensitivity."""
from __future__ import annotations
import math
import numpy as np

def propagate_uncertainty(model, inputs: dict, standard_uncertainties: dict, *, samples=20000, seed=2026):
    if samples < 1000: raise ValueError("Use at least 1000 Monte-Carlo samples")
    if set(inputs) != set(standard_uncertainties): raise ValueError("Inputs and uncertainty keys must match exactly")
    rng=np.random.default_rng(seed); names=list(inputs)
    draws={k:rng.normal(float(inputs[k]),float(standard_uncertainties[k]),samples) for k in names}
    if any(not math.isfinite(float(standard_uncertainties[k])) or float(standard_uncertainties[k])<0 for k in names):
        raise ValueError("Standard uncertainties must be finite and non-negative")
    outputs=[]; failures=0
    for i in range(samples):
        try:
            y=float(model(**{k:float(draws[k][i]) for k in names}))
            if not math.isfinite(y): raise ValueError("non-finite output")
            outputs.append(y)
        except Exception:
            failures+=1
    if len(outputs)<0.95*samples: raise RuntimeError(f"Only {len(outputs)}/{samples} samples valid; uncertainty result rejected")
    a=np.asarray(outputs)
    return {"samples_requested":samples,"samples_valid":len(a),"samples_rejected":failures,
            "mean":float(a.mean()),"standard_deviation":float(a.std(ddof=1)),
            "p2_5":float(np.quantile(a,.025)),"median":float(np.quantile(a,.5)),"p97_5":float(np.quantile(a,.975)),
            "seed":seed,"method":"MONTE_CARLO_INDEPENDENT_NORMAL_INPUTS",
            "limitations":"Input distributions and correlations must be justified; independent normal assumptions are not automatic sensor facts."}

def local_sensitivity(model, inputs: dict, scales: dict, *, relative_step=1e-4):
    """Dimensionless local elasticity dY/dX * X/Y using central differences."""
    if set(inputs)!=set(scales): raise ValueError("Inputs and scales keys must match")
    y0=float(model(**inputs))
    if not math.isfinite(y0) or abs(y0)<1e-15: raise ValueError("Nominal output must be finite and non-zero")
    result={}
    for key,x in inputs.items():
        x=float(x); scale=float(scales[key])
        if not math.isfinite(x) or not math.isfinite(scale) or scale<=0: raise ValueError(f"Invalid input/scale: {key}")
        step=max(abs(x)*relative_step,scale*relative_step)
        plus=dict(inputs); minus=dict(inputs); plus[key]=x+step; minus[key]=x-step
        yp=float(model(**plus)); ym=float(model(**minus))
        derivative=(yp-ym)/(2*step)
        result[key]={"dY_dX":derivative,"normalized_elasticity":derivative*x/y0,
                     "input_scale":scale,"local_step":step}
    return {"nominal_output":y0,"sensitivities":result,"method":"CENTRAL_FINITE_DIFFERENCE_LOCAL_NOT_GLOBAL"}
