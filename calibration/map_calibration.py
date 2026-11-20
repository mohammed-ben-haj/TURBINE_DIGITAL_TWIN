"""CSV-backed component maps with strict domain checks.

CSV columns for compressor: corrected_speed_rel, corrected_flow_rel,
pressure_ratio, efficiency. Turbine: corrected_speed_rel, expansion_pressure_ratio,
corrected_flow_rel, efficiency. Points must be independently measured/OEM data.
"""
from __future__ import annotations
import csv
from pathlib import Path
import math
import numpy as np
from scipy.interpolate import LinearNDInterpolator

class CSVPerformanceMap:
    def __init__(self, path, *, kind):
        self.path=str(path); self.kind=kind.lower()
        if self.kind not in {"compressor","turbine"}: raise ValueError("kind must be compressor or turbine")
        with open(path,newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
        required=( ["corrected_speed_rel","corrected_flow_rel","pressure_ratio","efficiency"]
                   if self.kind=="compressor" else
                   ["corrected_speed_rel","expansion_pressure_ratio","corrected_flow_rel","efficiency"] )
        if len(rows)<4: raise ValueError("At least four independent map points are required")
        missing=set(required)-set(rows[0])
        if missing: raise ValueError(f"Missing CSV columns: {sorted(missing)}")
        data=np.asarray([[float(r[k]) for k in required] for r in rows],dtype=float)
        if not np.isfinite(data).all(): raise ValueError("Map contains non-finite values")
        eta=data[:,-1]
        if np.any((eta<=0)|(eta>1)): raise ValueError("Map efficiencies must be in (0,1]")
        if np.any(data[:,:-1] <= 0): raise ValueError("Corrected map coordinates and pressure ratios must be positive")
        self.source="OEM_OR_TEST_CSV"
        if self.kind=="compressor":
            self.points=data[:,:2]
            if np.unique(self.points,axis=0).shape[0] != len(self.points): raise ValueError("Duplicate compressor map coordinates")
            if np.linalg.matrix_rank(self.points-self.points.mean(axis=0)) < 2: raise ValueError("Compressor map points must span a 2D operating domain")
            if np.any(data[:,2] <= 1.0): raise ValueError("Compressor pressure ratio must exceed 1")
            self.pressure_ratio=LinearNDInterpolator(self.points,data[:,2],fill_value=np.nan)
            self.efficiency=LinearNDInterpolator(self.points,eta,fill_value=np.nan)
        else:
            self.points=data[:,:3]
            if np.unique(self.points,axis=0).shape[0] != len(self.points): raise ValueError("Duplicate turbine map coordinates")
            if np.linalg.matrix_rank(self.points-self.points.mean(axis=0)) < 3: raise ValueError("Turbine map points must span a 3D operating domain")
            if np.any(data[:,1] <= 1.0): raise ValueError("Turbine expansion pressure ratio must exceed 1")
            self.efficiency=LinearNDInterpolator(self.points,eta,fill_value=np.nan)
    def evaluate(self,*args):
        if self.kind=="compressor":
            if len(args)!=2: raise TypeError("compressor map expects corrected speed and flow")
            n,m=map(float,args); query=[n,m]
            pr=float(np.asarray(self.pressure_ratio(query)).item()); eta=float(np.asarray(self.efficiency(query)).item())
            if not np.isfinite(pr) or not np.isfinite(eta): raise ValueError("Operating point outside measured compressor map hull")
            return pr,eta
        if len(args)!=3: raise TypeError("turbine map expects corrected speed, pressure ratio and corrected flow")
        n,pr,flow=map(float,args); query=[n,pr,flow]
        eta=float(np.asarray(self.efficiency(query)).item())
        if not np.isfinite(eta): raise ValueError("Operating point outside measured turbine map hull")
        return eta


def load_compressor_map(path): return CSVPerformanceMap(path,kind="compressor")
def load_turbine_map(path): return CSVPerformanceMap(path,kind="turbine")


def validate_performance_map_holdout(train_csv, holdout_csv, *, kind):
    """Score a map on separate holdout points; no extrapolation is allowed."""
    import math
    from calibration.provenance import load_distinct_csv_pair
    required=( ["corrected_speed_rel","corrected_flow_rel","pressure_ratio","efficiency"]
               if kind.lower()=="compressor" else
               ["corrected_speed_rel","expansion_pressure_ratio","corrected_flow_rel","efficiency"] )
    train_rows,rows,provenance=load_distinct_csv_pair(train_csv,holdout_csv,required)
    model=CSVPerformanceMap(train_csv,kind=kind)
    errors={"efficiency":[]}
    if kind.lower()=="compressor": errors["pressure_ratio"]=[]
    for index,row in enumerate(rows,start=2):
        try:
            if kind.lower()=="compressor":
                n=float(row["corrected_speed_rel"]); flow=float(row["corrected_flow_rel"])
                measured_pr=float(row["pressure_ratio"]); measured_eta=float(row["efficiency"])
                if not math.isfinite(measured_pr) or measured_pr <= 1.0:
                    raise ValueError("Non-physical holdout pressure ratio")
                pred_pr,pred_eta=model.evaluate(n,flow)
                errors["pressure_ratio"].append(pred_pr-measured_pr)
            else:
                n=float(row["corrected_speed_rel"]); pr=float(row["expansion_pressure_ratio"])
                flow=float(row["corrected_flow_rel"]); measured_eta=float(row["efficiency"])
                pred_eta=model.evaluate(n,pr,flow)
            if not all(math.isfinite(v) for v in (measured_eta,pred_eta)) or not 0<measured_eta<=1:
                raise ValueError("Non-physical holdout measurement")
            errors["efficiency"].append(pred_eta-measured_eta)
        except Exception as exc:
            raise ValueError(f"Holdout point row {index} invalid or outside training map hull: {exc}") from exc
    metrics={}
    for key,values in errors.items():
        metrics[key+"_rmse"]=math.sqrt(sum(e*e for e in values)/len(values))
        metrics[key+"_bias"]=sum(values)/len(values)
        metrics[key+"_max_abs_error"]=max(abs(e) for e in values)
    return {"kind":kind.lower(),"n_train_map_points":len(model.points),"n_holdout":len(rows),
            "metrics":metrics,"train_csv":str(train_csv),"holdout_csv":str(holdout_csv),
            "provenance":provenance,
            "status":"EXTERNAL_HOLDOUT_METRICS_ONLY_ENGINEERING_ACCEPTANCE_REQUIRED"}

class AdaptiveCompressorMap(CSVPerformanceMap):
    """Select a measured-data interpolator using leave-one-out error.

    Candidate models are linear Delaunay and Clough-Tocher. Predictions are
    restricted to the measured convex hull; no synthetic map points are created.
    """
    def __init__(self, path):
        super().__init__(path, kind="compressor")
        from scipy.interpolate import CloughTocher2DInterpolator
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.pressure_ratio_values = np.asarray([float(r["pressure_ratio"]) for r in rows])
        self.efficiency_values = np.asarray([float(r["efficiency"]) for r in rows])
        candidates = {"linear": [], "clough_tocher": []}
        for i in range(len(self.points)):
            mask = np.arange(len(self.points)) != i
            if np.linalg.matrix_rank(self.points[mask] - self.points[mask].mean(axis=0)) < 2:
                continue
            for name in candidates:
                try:
                    cls = LinearNDInterpolator if name == "linear" else CloughTocher2DInterpolator
                    p = cls(self.points[mask], self.pressure_ratio_values[mask], fill_value=np.nan)
                    e = cls(self.points[mask], self.efficiency_values[mask], fill_value=np.nan)
                    ph = float(np.asarray(p(self.points[i])).item())
                    eh = float(np.asarray(e(self.points[i])).item())
                    if math.isfinite(ph) and math.isfinite(eh):
                        candidates[name].append((ph-self.pressure_ratio_values[i])**2 + (eh-self.efficiency_values[i])**2)
                except Exception:
                    continue
        scores = {k: float(np.mean(v)) for k, v in candidates.items() if v}
        self.interpolation_method = min(scores, key=scores.get) if scores else "linear"
        cls = LinearNDInterpolator if self.interpolation_method == "linear" else CloughTocher2DInterpolator
        self.pressure_ratio = cls(self.points, self.pressure_ratio_values, fill_value=np.nan)
        self.efficiency = cls(self.points, self.efficiency_values, fill_value=np.nan)
        self.cross_validation_scores = scores
        self.source = "MEASURED_MAP_ADAPTIVE_INTERPOLATION"


def load_adaptive_compressor_map(path):
    return AdaptiveCompressorMap(path)
