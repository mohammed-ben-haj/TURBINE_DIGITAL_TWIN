from pathlib import Path
from scada_data_engineering.scada_importer import inspect_scada_file

def inspect_degradation_dataset(directory):
    root=Path(directory); files=[]
    for pattern in ('*.csv','*.xlsx','*.xls'):
        files.extend(root.rglob(pattern))
    if not files: raise FileNotFoundError(f'No CSV/Excel files found under {root}')
    return {"source_scope":"External degradation dataset; inspect before assigning physical meaning",
            "files":[inspect_scada_file(p)[1] for p in sorted(files)]}
