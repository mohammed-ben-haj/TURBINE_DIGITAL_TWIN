from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import GroupShuffleSplit

COLUMNS=['unit','cycle','setting_1','setting_2','setting_3']+[f'sensor_{i:02d}' for i in range(1,22)]

def load_cmapss_directory(path, subset='FD001'):
    p=Path(path); train=p/f'train_{subset}.txt'; test=p/f'test_{subset}.txt'; rul=p/f'RUL_{subset}.txt'
    for f in (train,test,rul):
        if not f.exists(): raise FileNotFoundError(f'Expected NASA C-MAPSS file: {f}')
    tr=pd.read_csv(train,sep=r'\s+',header=None,names=COLUMNS)
    te=pd.read_csv(test,sep=r'\s+',header=None,names=COLUMNS)
    r=pd.read_csv(rul,sep=r'\s+',header=None,names=['RUL'])
    tr['RUL']=tr.groupby('unit').cycle.transform('max')-tr.cycle
    return tr,te,r

def benchmark_rul(train, random_state=42):
    """Engine-wise holdout: never split rows from same engine across sets."""
    features=[c for c in train.columns if c.startswith('sensor_')]+['setting_1','setting_2','setting_3']
    split=GroupShuffleSplit(n_splits=1,test_size=.25,random_state=random_state)
    i,j=next(split.split(train[features],train.RUL,groups=train.unit))
    model=RandomForestRegressor(n_estimators=250,min_samples_leaf=2,n_jobs=-1,random_state=random_state)
    model.fit(train.iloc[i][features],train.iloc[i].RUL)
    pred=model.predict(train.iloc[j][features]); y=train.iloc[j].RUL.to_numpy(float)
    return {"machine_scope":"NASA simulated turbofan; not H-100 life calibration",
            "engine_train_count":int(train.iloc[i].unit.nunique()),"engine_test_count":int(train.iloc[j].unit.nunique()),
            "row_test_count":len(j),"mae_cycles":float(mean_absolute_error(y,pred)),
            "rmse_cycles":float(np.sqrt(mean_squared_error(y,pred))),
            "validation":"GROUP_HOLDOUT_BY_ENGINE_ID","model":"RandomForestRegressor"}
