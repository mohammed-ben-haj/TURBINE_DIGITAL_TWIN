from __future__ import annotations
from pathlib import Path
from .scada_importer import inspect_scada_file

def inspect_mendeley_dataset(directory):
    """Inspect the version-3 workbook set without guessing tag semantics."""
    root=Path(directory)
    files=sorted(list(root.glob('*.xlsx'))+list(root.glob('*.xls')))
    if not files: raise FileNotFoundError(f'No Mendeley Excel workbooks found in {root}')
    result={"dataset":"Mendeley 5.68 MW independent gas turbine","machine_scope":"5.68 MW machine; not H-100",
            "workbooks":[]}
    for path in files:
        sheets,report=inspect_scada_file(path)
        result['workbooks'].append(report)
    return result
