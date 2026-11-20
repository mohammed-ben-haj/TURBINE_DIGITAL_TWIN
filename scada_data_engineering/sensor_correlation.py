import pandas as pd

def correlation_report(df, columns=None, method='spearman'):
    numeric = df[columns] if columns else df.select_dtypes(include='number')
    corr = numeric.corr(method=method, min_periods=10)
    pairs=[]
    for i, a in enumerate(corr.columns):
        for b in corr.columns[i+1:]:
            v=corr.loc[a,b]
            if pd.notna(v): pairs.append({"variable_a":str(a),"variable_b":str(b),"correlation":float(v),"method":method})
    return sorted(pairs,key=lambda x:abs(x['correlation']),reverse=True)
