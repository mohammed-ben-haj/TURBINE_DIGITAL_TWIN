from __future__ import annotations
from pathlib import Path
import zipfile
import pandas as pd
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

EXPECTED={'AT','AP','AH','AFDP','GTEP','TIT','TAT','CDP','CO','NOX','TEY'}

def load_uci_co_nox(source):
    """Load extracted UCI ZIP or directory; preserves year order for holdout."""
    source=Path(source); frames=[]
    if source.is_file() and source.suffix.lower()=='.zip':
        with zipfile.ZipFile(source) as z:
            names=[n for n in z.namelist() if Path(n).name.lower().startswith('gt_') and n.lower().endswith('.csv')]
            for name in sorted(names):
                df=pd.read_csv(z.open(name)); df['source_year_file']=Path(name).stem
                frames.append(df)
    elif source.is_dir():
        for p in sorted(source.glob('gt_*.csv')):
            df=pd.read_csv(p); df['source_year_file']=p.stem; frames.append(df)
    else: raise FileNotFoundError(source)
    if not frames: raise ValueError('No gt_YYYY.csv files found in UCI archive/directory')
    data=pd.concat(frames,ignore_index=True)
    missing=EXPECTED-set(data.columns)
    if missing: raise ValueError(f'UCI CO/NOx schema mismatch; missing {sorted(missing)}; found {list(data.columns)}')
    for c in EXPECTED: data[c]=pd.to_numeric(data[c],errors='coerce')
    data['year']=data['source_year_file'].str.extract(r'(20\d{2})').astype(int)
    return data

def chronological_emission_benchmark(data, targets=('CO','NOX'), train_year_max=2013):
    """Fit separate external-machine models; 2014-15 are untouched test years."""
    features=['AT','AP','AH','AFDP','GTEP','TIT','TAT','CDP','TEY']
    train=data[data.year<=train_year_max].dropna(subset=features+list(targets))
    test=data[data.year>train_year_max].dropna(subset=features+list(targets))
    if train.empty or test.empty: raise ValueError('Chronological train/test split is empty')
    report={"machine_scope":"UCI gas turbine in Turkey; NOT H-100 calibration",
            "split":{"train_years":sorted(train.year.unique().tolist()),"test_years":sorted(test.year.unique().tolist()),
                    "train_rows":len(train),"test_rows":len(test)},"models":{}}
    for target in targets:
        model=HistGradientBoostingRegressor(max_iter=200,learning_rate=.06,max_leaf_nodes=15,l2_regularization=1.0,random_state=42)
        model.fit(train[features],train[target]); pred=model.predict(test[features]); y=test[target].to_numpy(float)
        report['models'][target]={"model":"HistGradientBoostingRegressor","features":features,
          "mae":float(mean_absolute_error(y,pred)),"rmse":float(np.sqrt(mean_squared_error(y,pred))),
          "r2":float(r2_score(y,pred)),"n_test":len(y),"status":"EXTERNAL_MACHINE_CHRONOLOGICAL_HOLDOUT"}
    return report
