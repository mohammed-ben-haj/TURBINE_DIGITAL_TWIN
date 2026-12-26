#!/usr/bin/env python3
"""Download independent public datasets used by research adapters (network required).

The script never overwrites an existing file unless --overwrite is supplied.
Mendeley/Dataverse APIs can change; failures are reported without fabricating data.
"""
from __future__ import annotations
import argparse, json, os, re, sys, urllib.request, urllib.error, urllib.parse
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'data'/'public'

def request_bytes(url, timeout=90):
    req=urllib.request.Request(url,headers={'User-Agent':'TurbineDigitalTwin-7.8-REV6/1.0'})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        return r.read(),r.headers.get('Content-Type','')

def save(url,path,overwrite=False):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and not overwrite: return {"status":"ALREADY_EXISTS","path":str(path)}
    payload,ctype=request_bytes(url)
    if len(payload)<100: raise RuntimeError(f"Unexpectedly small response from {url}: {payload[:100]!r}")
    path.write_bytes(payload)
    return {"status":"DOWNLOADED","path":str(path),"bytes":len(payload),"content_type":ctype,"url":url}

def download_uci(overwrite=False):
    url='https://archive.ics.uci.edu/static/public/551/gas%2Bturbine%2Bco%2Band%2Bnox%2Bemission%2Bdata%2Bset.zip'
    return save(url,OUT/'UCI_CO_NOx'/'uci_gas_turbine_co_nox.zip',overwrite)

def download_mendeley(overwrite=False):
    dataset='6w3vy3ybhg'; version='3'
    listing=f'https://data.mendeley.com/public-files/datasets/{dataset}/files?folder=all&version={version}'
    raw,ctype=request_bytes(listing)
    try: obj=json.loads(raw.decode('utf-8'))
    except Exception as e: raise RuntimeError(f'Mendeley public file listing was not JSON ({ctype}); API response changed') from e
    files=(obj.get('files',[]) if isinstance(obj,dict) else obj)
    if not files: raise RuntimeError('Mendeley returned no file records; inspect current dataset page and update API adapter')
    results=[]
    for f in files:
        fid=str(f.get('id') or f.get('fileId') or '')
        name=f.get('filename') or f.get('name') or (fid+'.bin')
        if not fid: continue
        url=f'https://data.mendeley.com/public-files/datasets/{dataset}/files/{fid}/file_downloaded'
        safe=re.sub(r'[^A-Za-z0-9._ -]','_',Path(name).name)
        results.append(save(url,OUT/'Mendeley_5_68MW'/safe,overwrite))
    if not results: raise RuntimeError('Mendeley file listing did not expose recognized file IDs')
    return results

def download_mhi_corrections(overwrite=False):
    base='https://power.mhi.com/products/gasturbines/lineup/h100/img/'
    return [save(base+name,OUT/'MHI_H100'/name,overwrite) for name in ('index_im05.jpg','index_im06.jpg')]

def download_darus(overwrite=False):
    pid='doi:10.18419/DARUS-6532'
    api='https://darus.uni-stuttgart.de/api/datasets/:persistentId/versions/:latest/files?persistentId='+urllib.parse.quote(pid,safe='')
    raw,_=request_bytes(api); obj=json.loads(raw.decode('utf-8'))
    records=obj.get('data',[])
    results=[]
    for item in records:
        data=item.get('dataFile',{})
        fid=data.get('id'); name=data.get('filename') or f'datafile_{fid}'
        if fid is None: continue
        url=f'https://darus.uni-stuttgart.de/api/access/datafile/{fid}'
        results.append(save(url,OUT/'DaRUS_HPC_HPT'/Path(name).name,overwrite))
    if not results: raise RuntimeError('DaRUS API returned no file IDs')
    return results

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',choices=['uci','mendeley','darus','mhi-corrections','all'],default='all')
    ap.add_argument('--overwrite',action='store_true')
    args=ap.parse_args(); selected=['uci','mendeley','darus','mhi-corrections'] if args.source=='all' else [args.source]
    funcs={'uci':download_uci,'mendeley':download_mendeley,'darus':download_darus,'mhi-corrections':download_mhi_corrections}
    report={"network_required":True,"results":{}}
    for name in selected:
        try: report['results'][name]={"status":"OK","files":funcs[name](args.overwrite)}
        except Exception as e: report['results'][name]={"status":"FAILED_OR_API_CHANGED","error":f'{type(e).__name__}: {e}'}
    out=ROOT/'reports'/'downloads'/'download_attempt.json'; out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2,ensure_ascii=False))
    if any(v['status']!='OK' for v in report['results'].values()): return 2
    return 0
if __name__=='__main__': sys.exit(main())
