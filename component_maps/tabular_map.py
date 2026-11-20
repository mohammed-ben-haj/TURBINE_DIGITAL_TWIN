from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.interpolate import LinearNDInterpolator

class MapDomainError(ValueError): pass

class TabularComponentMap:
    """Strict 2-D interpolation for explicitly normalized CSV map points.

    Required columns are caller-defined; this class does not reinterpret the
    DaRUS exergy-anergy .map format as pressure-ratio/efficiency data.
    """
    def __init__(self, path, x_column, y_column, value_column):
        df=pd.read_csv(path)
        required=[x_column,y_column,value_column]
        if any(c not in df for c in required): raise ValueError(f'Map requires columns {required}')
        vals=df[required].apply(pd.to_numeric,errors='coerce').dropna()
        if len(vals)<3: raise ValueError('At least three finite map points required')
        self.x_column,self.y_column,self.value_column=x_column,y_column,value_column
        self.points=vals[[x_column,y_column]].to_numpy(float)
        self.values=vals[value_column].to_numpy(float)
        if len(np.unique(self.points,axis=0))!=len(self.points): raise ValueError('Duplicate map coordinates')
        self.interpolator=LinearNDInterpolator(self.points,self.values,fill_value=np.nan)
    def evaluate(self,x,y):
        v=float(self.interpolator(float(x),float(y)))
        if not np.isfinite(v): raise MapDomainError('Point outside measured/map convex hull; extrapolation forbidden')
        return {"value":v,"status":"INTERPOLATED_WITHIN_MAP_HULL","x_column":self.x_column,
                "y_column":self.y_column,"value_column":self.value_column}
