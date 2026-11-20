#!/usr/bin/env python3
"""Convert the REV6 neutral STEP parts into one grouped GLB for the web viewer.

Coordinates are converted from millimetres to metres in the browser scene.
This is a visualization mesh export; STEP remains the authoritative B-rep source.
"""
from __future__ import annotations
import argparse, csv, json, math
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STEP = ROOT / 'cad_rev6' / 'step' / 'parts'
DEFAULT_BOM = ROOT / 'cad_rev6' / 'metadata' / 'BOM_REV6.csv'
OUT = ROOT / 'frontend_reference' / 'assets' / 'h100_rev6_body.glb'
MANIFEST = ROOT / 'frontend_reference' / 'assets' / 'h100_rev6_manifest.json'

GROUPS = ['HP_ROTOR','LP_ROTOR','STATOR','CASING','COMBUSTOR','COMPRESSOR','TURBINE','SKID']

def group_for(name: str, subsystem: str) -> str:
    if name == 'SHAFT_HP' or name.startswith('COMP_ROTOR_') or name.startswith('HPT_ROTOR_'):
        return 'HP_ROTOR'
    if name == 'SHAFT_LP_HOLLOW' or name.startswith('LPT_ROTOR_'):
        return 'LP_ROTOR'
    if name == 'COMP_IGV_' or name.startswith('COMP_IGV_') or name.startswith('COMP_STATOR_') or name.startswith('HPT_NOZZLE_') or name.startswith('LPT_NOZZLE_'):
        return 'STATOR'
    if name.startswith('CASING_'):
        return 'CASING'
    if name.startswith('COMB_CAN_'):
        return 'COMBUSTOR'
    if name == 'INLET_BELLMOUTH':
        return 'COMPRESSOR'
    if name.startswith('EXHAUST_'):
        return 'TURBINE'
    if name.startswith('BEARING_') or name.startswith('SKID_'):
        return 'SKID'
    raise ValueError(f'No display group mapping for {name} ({subsystem})')

def mesh_one(task):
    name, path, tolerance, angular = task
    shape=cq.importers.importStep(str(path)).val()
    if shape.isNull() or not shape.isValid():
        raise RuntimeError(f'Invalid STEP geometry: {name}')
    verts,faces=shape.tessellate(tolerance,angular)
    if not faces: raise RuntimeError(f'Empty tessellation: {name}')
    return name, np.asarray([v.toTuple() for v in verts],dtype=np.float64), np.asarray(faces,dtype=np.int64)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--step-dir',type=Path,default=DEFAULT_STEP)
    ap.add_argument('--bom',type=Path,default=DEFAULT_BOM)
    ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--tolerance-mm',type=float,default=1.25)
    ap.add_argument('--angular-tolerance-rad',type=float,default=0.35)
    ap.add_argument('--workers',type=int,default=8)
    ap.add_argument('--cache-dir',type=Path,default=ROOT/'visualization_3d'/'mesh_cache')
    args=ap.parse_args()
    rows=list(csv.DictReader(args.bom.open(encoding='utf-8-sig',newline='')))
    scene=trimesh.Scene()
    scene.graph.update(frame_to='H100_REV6_ROOT', matrix=np.eye(4))
    for group in GROUPS:
        scene.graph.update(frame_to=group, frame_from='H100_REV6_ROOT', matrix=np.eye(4))
    manifest=[]
    args.cache_dir.mkdir(parents=True,exist_ok=True)
    tasks=[]
    for row in rows:
        name=row['part_id']; path=args.step_dir/f'{name}.step'
        if not path.is_file(): raise FileNotFoundError(path)
        cache=args.cache_dir/f'{name}.npz'
        if not cache.is_file(): tasks.append((name,path,args.tolerance_mm,args.angular_tolerance_rad))
    by_name={r['part_id']:r for r in rows}
    completed={}
    with ProcessPoolExecutor(max_workers=max(1,args.workers)) as pool:
        futures={pool.submit(mesh_one,t):t[0] for t in tasks}
        for i,fut in enumerate(as_completed(futures),1):
            name,vertices,faces=fut.result()
            np.savez_compressed(args.cache_dir/f'{name}.npz',vertices=vertices,faces=faces)
            completed[name]=(vertices,faces)
            print(f'[{i:03d}/{len(tasks):03d}] tessellated {name}: {len(faces):,} triangles',flush=True)
    for i,row in enumerate(rows,1):
        name=row['part_id']
        if name in completed: vertices,faces=completed[name]
        else:
            with np.load(args.cache_dir/f'{name}.npz') as cached: vertices,faces=cached['vertices'],cached['faces']
        mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=True)
        if mesh.is_empty: raise RuntimeError(f'Empty triangle mesh: {name}')
        group=group_for(name,row['subsystem'])
        scene.add_geometry(mesh,geom_name=name,node_name=name,parent_node_name=group)
        manifest.append({'part_id':name,'subsystem':row['subsystem'],'display_group':group,
                         'source_step':row['step_file'],'vertices':int(len(mesh.vertices)),
                         'triangles':int(len(mesh.faces)),'bbox_mm':np.round(mesh.bounds,3).tolist(),
                         'classification':row['classification']})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    blob=scene.export(file_type='glb')
    args.output.write_bytes(blob)
    result={'model':'H100_REV6','format':'glTF 2.0 binary (GLB)','source':'REV6 STEP component B-reps',
            'source_unit':'mm','browser_unit':'m','display_transform':{'scale':0.001,'translate_m':[-0.065,0,0]},
            'mesh_tolerance_mm':args.tolerance_mm,'angular_tolerance_rad':args.angular_tolerance_rad,
            'component_count':len(manifest),'triangle_count':sum(x['triangles'] for x in manifest),
            'groups':GROUPS,'parts':manifest,
            'provenance':'Geometry dimensions and internal profiles are REV6 engineering estimates, not OEM-certified dimensions.'}
    MANIFEST.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'GLB: {args.output} ({len(blob)/1024/1024:.2f} MiB)')
    print(f'Components: {len(manifest)}; triangles: {result["triangle_count"]:,}')

if __name__=='__main__': main()
