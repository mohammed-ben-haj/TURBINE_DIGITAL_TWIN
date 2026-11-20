"""Bounded residual learning; the physical model remains the primary predictor."""
from __future__ import annotations
import csv, math
from pathlib import Path
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from calibration.provenance import load_distinct_csv_pair

class BoundedResidualCorrector:
    def __init__(self, feature_columns, target_column="residual", *, alpha=1.0, max_abs_correction=1.0):
        self.features=tuple(feature_columns); self.target=target_column
        self.alpha=float(alpha); self.bound=float(max_abs_correction); self.model=None
        if not self.features or len(set(self.features)) != len(self.features): raise ValueError("Feature columns must be non-empty and unique")
        if not math.isfinite(self.alpha) or self.alpha < 0 or not math.isfinite(self.bound) or self.bound <= 0: raise ValueError("Invalid Ridge regularization or correction bound")
    def fit_csv(self, train_csv, holdout_csv):
        required=list(self.features)+[self.target]
        train,hold,provenance=load_distinct_csv_pair(train_csv,holdout_csv,required)
        def matrix(rows, source):
            try: x=np.asarray([[float(r[c]) for c in self.features] for r in rows],dtype=float); y=np.asarray([float(r[self.target]) for r in rows],dtype=float)
            except (TypeError,ValueError) as exc: raise ValueError(f"Invalid residual dataset: {source}") from exc
            if not np.isfinite(x).all() or not np.isfinite(y).all(): raise ValueError(f"Non-finite residual dataset: {source}")
            return x,y
        x,y=matrix(train,train_csv); xh,yh=matrix(hold,holdout_csv)
        if len(train) < max(8, len(self.features)+2) or len(hold) < 3: raise ValueError("Insufficient train/holdout rows for residual model")
        self.model=make_pipeline(StandardScaler(),Ridge(alpha=self.alpha))
        self.model.fit(x,y)
        raw=self.model.predict(xh); pred=np.clip(raw,-self.bound,self.bound); err=pred-yh
        return {"n_train":len(train),"n_holdout":len(hold),"features":list(self.features),
                "holdout_rmse":float(np.sqrt(np.mean(err**2))),"holdout_mae":float(np.mean(np.abs(err))),
                "holdout_bias":float(np.mean(err)),"fraction_clipped":float(np.mean(np.abs(raw)>self.bound)),
                "correction_bound":self.bound,"provenance":provenance,
                "status":"SEPARATE_HOLDOUT_RESIDUAL_METRICS_REVIEW_REQUIRED"}
    def correction(self, features: dict, *, physical_validator=None) -> dict:
        if self.model is None: raise RuntimeError("Residual corrector must be trained before prediction")
        if set(features) != set(self.features): raise ValueError("Prediction feature keys must exactly match training features")
        x=np.asarray([[float(features[k]) for k in self.features]],dtype=float)
        if not np.isfinite(x).all(): raise ValueError("Non-finite ML features")
        raw=float(self.model.predict(x)[0]); bounded=float(np.clip(raw,-self.bound,self.bound))
        accepted=True; reason=None
        if physical_validator is not None:
            accepted=bool(physical_validator(bounded))
            if not accepted: reason="PHYSICAL_VALIDATOR_REJECTED_CORRECTION"; bounded=0.0
        return {"raw_correction":raw,"applied_correction":bounded,"bound":self.bound,
                "accepted":accepted,"rejection_reason":reason,
                "status":"BOUNDED_RESIDUAL_CORRECTION_ONLY_NOT_PRIMARY_PHYSICS"}
