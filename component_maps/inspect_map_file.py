from pathlib import Path
import json

def inspect_map_file(path, max_lines=40):
    """Inventory raw map syntax; no physical columns are inferred."""
    p=Path(path)
    raw=p.read_text(encoding='utf-8',errors='replace')
    lines=raw.splitlines()
    numeric=[]
    for i,line in enumerate(lines[:max_lines],1):
        stripped=line.strip()
        if stripped and not stripped.startswith(('#','!','%',';')):
            numeric.append({"line":i,"text":stripped[:240]})
    return {"file":p.name,"bytes":p.stat().st_size,"line_count":len(lines),
            "first_content_lines":numeric[:max_lines],
            "status":"FORMAT_INSPECTED_ONLY; column semantics and units require source documentation"}
