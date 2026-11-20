"""Classical first-order-plus-dead-time (FOPDT) identification.

Fits only the empirical command-voltage -> electrical-power channel. It is not
an internal thermodynamic component model and is not an AI/ML model.
"""
from __future__ import annotations
import math
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from validation_v73.microturbine_dataset import load_microturbine_csv


def _simulate(times, command, initial_power, a, b, c, tau, delay):
    t = np.asarray(times, dtype=float); u = np.asarray(command, dtype=float)
    if len(t) < 3 or np.any(np.diff(t) <= 0):
        raise ValueError("Each training experiment must have at least 3 strictly increasing timestamps")
    delayed_u = np.interp(t-delay, t, u, left=u[0], right=u[-1])
    target = a + b*(delayed_u-3.0) + c*(delayed_u-3.0)**2
    y = np.empty_like(t); y[0] = float(initial_power)
    for i in range(1, len(t)):
        dt = t[i]-t[i-1]
        alpha = -math.expm1(-dt/tau)
        y[i] = y[i-1] + alpha*(target[i-1]-y[i-1])
    return y


def fit_fopdt_from_uci(csv_path: str | Path, *, max_delay_s: float = 30.0) -> dict:
    """Fit shared static quadratic gain, time constant and delay on ensemble=train.

    Test ensemble rows are never used. Source row order is preserved and any
    non-increasing training experiment causes an explicit error instead of a
    silent sort/reversal.
    """
    if not math.isfinite(float(max_delay_s)) or max_delay_s < 0:
        raise ValueError("max_delay_s must be finite and non-negative")
    rows = load_microturbine_csv(csv_path)["rows"]
    groups = defaultdict(list)
    for row in rows:
        if row["ensemble"].strip().lower() in {"train", "training"}:
            groups[row["experience"]].append(row)
    if not groups:
        raise ValueError("No training ensemble found (expected ensemble=train)")
    experiments=[]
    for name, group in sorted(groups.items()):
        times=np.asarray([r["time"] for r in group], dtype=float)
        if len(times)<3 or np.any(np.diff(times)<=0):
            raise ValueError(f"Training experiment {name} is not strictly increasing; inspect source ordering before identification")
        experiments.append((name, times,
            np.asarray([r["input_voltage"] for r in group],dtype=float),
            np.asarray([r["el_power"] for r in group],dtype=float)))
    all_p=np.concatenate([x[3] for x in experiments])
    all_v=np.concatenate([x[2] for x in experiments])
    # Start from least-squares static fit; dynamic parameters are then estimated jointly.
    x=all_v-3.0
    static=np.polyfit(x,all_p,2) if len(np.unique(x))>=3 else np.array([0.0, (all_p.max()-all_p.min())/max(all_v.max()-all_v.min(),1e-9), all_p.mean()])
    c0,b0,a0=static
    span=max(float(all_p.max()-all_p.min()),100.0)
    min_dt=min(float(np.min(np.diff(e[1]))) for e in experiments)
    total=max(float(e[1][-1]-e[1][0]) for e in experiments)
    tau_lo=max(min_dt/20.0,1e-3); tau_hi=max(total*2.0, tau_lo*10)
    delay_hi=min(float(max_delay_s), max(total/3.0, 0.0))
    x0=np.array([a0,b0,c0,max(1.0,min(total/10.0,tau_hi/2)),min(0.1,delay_hi)])
    lower=np.array([all_p.min()-3*span,-10*span,-10*span,tau_lo,0.0])
    upper=np.array([all_p.max()+3*span,10*span,10*span,tau_hi,max(delay_hi,1e-9)])
    x0=np.minimum(np.maximum(x0,lower+1e-9),upper-1e-9)
    def residual(params):
        a,b,c,tau,delay=params
        return np.concatenate([(_simulate(t,u,p[0],a,b,c,tau,delay)-p)/span for _,t,u,p in experiments])
    result=least_squares(residual,x0,bounds=(lower,upper),max_nfev=3000,loss="soft_l1")
    a,b,c,tau,delay=map(float,result.x)
    actual=[]; predicted=[]; per_experiment=[]
    for name,t,u,p in experiments:
        pred=_simulate(t,u,p[0],a,b,c,tau,delay)
        err=pred-p
        actual.extend(p.tolist()); predicted.extend(pred.tolist())
        per_experiment.append({"experience":name,"n":len(p),"mae_w":float(np.mean(np.abs(err))),"rmse_w":float(np.sqrt(np.mean(err**2)))})
    err=np.asarray(predicted)-np.asarray(actual)
    return {
        "model":"FOPDT_WITH_QUADRATIC_STATIC_COMMAND_POWER_MAP",
        "method":"CLASSICAL_NONLINEAR_LEAST_SQUARES_NOT_AI_OR_ML",
        "parameters":{"steady_power_at_3v_w":a,"linear_gain_w_per_v":b,"quadratic_gain_w_per_v2":c,"time_constant_s":tau,"dead_time_s":delay},
        "metrics_training_only":{"n":len(actual),"mae_w":float(np.mean(np.abs(err))),"rmse_w":float(np.sqrt(np.mean(err**2))),"r2":float(1-np.sum(err**2)/max(np.sum((np.asarray(actual)-np.mean(actual))**2),1e-12))},
        "experiments":per_experiment,
        "optimizer":{"success":bool(result.success),"status":int(result.status),"message":str(result.message),"cost":float(result.cost)},
        "training_experiments_used":[x[0] for x in experiments],
        "test_experiments_used":[],
        "scope":"EMPIRICAL_COMMAND_TO_ELECTRICAL_POWER_ONLY_NOT_COMPONENT_PHYSICS_VALIDATION",
    }
