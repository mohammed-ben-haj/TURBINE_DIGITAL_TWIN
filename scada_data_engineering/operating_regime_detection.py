import pandas as pd

def quantile_regimes(df, variable, q=4):
    """Descriptive regimes only; quantiles are not OEM operating states."""
    x=pd.to_numeric(df[variable],errors='coerce')
    labels=pd.qcut(x,q=q,duplicates='drop')
    out=df.copy(); out[f'{variable}_quantile_regime']=labels.astype(str)
    summary=out.groupby(f'{variable}_quantile_regime',observed=True)[variable].agg(['count','min','median','max']).reset_index()
    return out, summary.to_dict(orient='records')
