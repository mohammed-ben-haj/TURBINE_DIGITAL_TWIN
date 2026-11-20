"""Reproducible IID regression benchmark; NOT a chronological or plant validation."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from scada.smart_gtpp import FEATURES, TARGET, load_dataset

def run(csv_path, outdir, test_size=.25, seed=42):
    out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    df=load_dataset(csv_path)
    original_n=len(df); df=df.drop_duplicates().reset_index(drop=True)
    X=df[FEATURES]; y=df[TARGET]
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=test_size,random_state=seed)
    models={
        "ExtraTrees":ExtraTreesRegressor(n_estimators=500,min_samples_leaf=2,max_features=1.0,n_jobs=-1,random_state=seed),
        "RandomForest":RandomForestRegressor(n_estimators=500,min_samples_leaf=2,max_features=1.0,n_jobs=-1,random_state=seed),
        "HistGradientBoosting":HistGradientBoostingRegressor(max_iter=300,learning_rate=.06,l2_regularization=1.0,random_state=seed)
    }
    results={}; fitted={}
    for name,model in models.items():
        model.fit(Xtr,ytr); pred=model.predict(Xte)
        results[name]={"MAE":float(mean_absolute_error(yte,pred)),"RMSE":float(np.sqrt(mean_squared_error(yte,pred))),
                       "R2":float(r2_score(yte,pred)),"n_train":len(Xtr),"n_test":len(Xte)}
        fitted[name]=model
    best=min(results,key=lambda k:results[k]["RMSE"])
    model=fitted[best]
    perm=permutation_importance(model,Xte,yte,n_repeats=15,random_state=seed,n_jobs=-1,scoring='neg_root_mean_squared_error')
    importance={f:float(v) for f,v in sorted(zip(FEATURES,perm.importances_mean),key=lambda p:p[1],reverse=True)}
    bundle={"model":model,"features":FEATURES,"target":TARGET,"model_name":best,
            "dataset":"SMART-GTPP","unit_status":"UNVERIFIED","split":"random IID holdout; not temporal",
            "seed":seed,"duplicate_rows_removed":original_n-len(df)}
    joblib.dump(bundle,out/'smart_gtpp_best_model.joblib')
    report={"status":"RESEARCH_BENCHMARK_ONLY_NOT_PHYSICAL_QUALIFICATION","dataset_rows_original":original_n,
      "dataset_rows_after_exact_deduplication":len(df),"duplicates_removed":original_n-len(df),
      "features":FEATURES,"target":TARGET,"split":{"method":"random_train_test_split","test_fraction":test_size,"random_state":seed,
      "chronological":False},"model_metrics":results,"selected_model_by_test_RMSE":best,
      "permutation_importance_test_set":importance,
      "warnings":["Units and sensor definitions must be confirmed before physical interpretation.",
       "Random split is not temporal validation; absent timestamps prevent leakage-resistant chronological testing.",
       "High predictive accuracy does not prove causality, thermodynamic correctness or transfer to another turbine.",
       "Do not use predictions for turbine control, protection or safety decisions."]}
    (out/'smart_gtpp_ml_benchmark.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('csv'); p.add_argument('--outdir',default='reports/ml'); p.add_argument('--test-size',type=float,default=.25); p.add_argument('--seed',type=int,default=42)
 a=p.parse_args(); print(json.dumps(run(a.csv,a.outdir,a.test_size,a.seed),indent=2))
