#!/usr/bin/env python3
"""H-100 REV6 parametric reconstruction generator (CadQuery, millimetres).

Public architecture is used only for counts: 17 axial compressor stages, 10
combustor cans, 2 HP + 2 LP turbine stages, two coaxial spools. The model
interprets the compressor stages as 17 rotor rows; vane arrangement is estimated.
All internal dimensions, airfoils, blade counts, clearances and details are
engineering reconstruction estimates, not Mitsubishi OEM manufacturing data.
"""
from __future__ import annotations
import json, math, csv, hashlib, argparse
from pathlib import Path
import cadquery as cq
from cadquery import Vector

ROOT = Path(__file__).resolve().parents[1]
STEP_DIR = ROOT / 'step'
PARTS_DIR = STEP_DIR / 'parts'
ASSEMBLY_DIR = STEP_DIR / 'assemblies'
META_DIR = ROOT / 'metadata'

# Reference coordinate system: X = gas path / shaft axis, Y = vertical, Z = transverse.
# The 12,900 mm axial reference is a scaling convention based on the published
# 50-Hz package length, NOT a claim that the package envelope equals the turbine core.
P = {
    'unit': 'mm', 'axis': 'X', 'variant': 'H-100 50 Hz published length used as a coordinate scale reference only; not OEM calibrated',
    'axial': {'compressor_start': -5700.0, 'compressor_end': -900.0,
              'combustor_start': -850.0, 'combustor_end': 1450.0,
              'turbine_start': 1550.0, 'turbine_end': 4400.0,
              'exhaust_end': 6480.0},
    'compressor': {'rotor_stages_public': 17, 'rotor_rows_modelled': 17, 'igv_vanes': 34, 'rotor_blades_per_row': 18,
                   'stator_rows_assumed': 16, 'stator_vanes_per_row': 20,
                   'hub_radius_in': 430.0, 'hub_radius_out': 520.0,
                   'tip_radius_in': 1320.0, 'tip_radius_out': 980.0,
                   'rotor_chord': 155.0, 'stator_chord': 145.0,
                   'disk_thickness': 48.0},
    'combustor': {'canisters': 10, 'can_outer_radius': 255.0,
                  'liner_outer_radius': 205.0, 'can_length': 1750.0,
                  'can_pitch_radius': 920.0},
    'turbine': {'rotor_stages': 4, 'hp_stages': 2, 'lp_stages': 2,
                'rotor_blades_per_row': 24, 'nozzle_rows_assumed': 4,
                'nozzle_vanes_per_row': 24, 'hub_radius': 500.0,
                'tip_radii': [980.0, 1030.0, 1100.0, 1170.0],
                'rotor_chord': 125.0, 'nozzle_chord': 115.0,
                'disk_thickness': 75.0},
    'shafts': {'hp_radius': 155.0, 'lp_outer_radius': 225.0,
               'lp_inner_radius': 175.0},
    'casing': {'compressor_outer_radii': [1400.0, 1080.0],
               'turbine_outer_radii': [1160.0, 1390.0],
               'wall': 35.0},
}

rows=[]
shapes_by_subsystem={}
names_by_subsystem={}
shape_by_name={}

def add_part(name, shape, subsystem, classification='ENGINEERING_ESTIMATE', note=''):
    if shape is None or shape.isNull():
        raise RuntimeError(f'Empty shape: {name}')
    if not shape.isValid():
        raise RuntimeError(f'Invalid B-rep: {name}')
    shape_by_name[name]=shape
    shapes_by_subsystem.setdefault(subsystem, []).append(shape)
    names_by_subsystem.setdefault(subsystem, []).append(name)
    bb=shape.BoundingBox()
    print('built', name, flush=True)
    rows.append({'part_id': name, 'subsystem': subsystem, 'classification': classification,
                 'unit':'mm','bbox_x_mm':round(bb.xlen,3),'bbox_y_mm':round(bb.ylen,3),'bbox_z_mm':round(bb.zlen,3),
                 'volume_mm3':round(shape.Volume(),3),'step_file':f'parts/{name}.step','note':note})
    return shape

def annulus_x(x0, length, ro, ri, name=None):
    if ro <= ri or length <= 0: raise ValueError((ro,ri,length))
    outer=cq.Solid.makeCylinder(ro,length,Vector(x0,0,0),Vector(1,0,0))
    inner=cq.Solid.makeCylinder(ri,length+2,Vector(x0-1,0,0),Vector(1,0,0))
    return outer.cut(inner)

def cone_shell_x(x0, length, ro1, ro2, ri1, ri2):
    outer=cq.Solid.makeCone(ro1,ro2,length,Vector(x0,0,0),Vector(1,0,0))
    inner=(cq.Solid.makeCylinder(ri1,length+2,Vector(x0-1,0,0),Vector(1,0,0)) if abs(ri1-ri2)<1e-9 else cq.Solid.makeCone(ri1,ri2,length+2,Vector(x0-1,0,0),Vector(1,0,0)))
    return outer.cut(inner)

def airfoil_points(n=12, thickness=0.085, camber=0.035, camber_pos=0.42):
    # Closed polygon, normalized chord; NACA-like analytic profile (not OEM data).
    xs=[0.5*(1-math.cos(math.pi*i/(n-1))) for i in range(n)]
    upper=[]; lower=[]
    for x in xs:
        yt=5*thickness*(0.2969*math.sqrt(max(x,1e-8))-0.1260*x-0.3516*x*x+0.2843*x**3-0.1015*x**4)
        if x < camber_pos:
            yc=camber/(camber_pos**2)*(2*camber_pos*x-x*x)
            dy=2*camber/(camber_pos**2)*(camber_pos-x)
        else:
            yc=camber/((1-camber_pos)**2)*((1-2*camber_pos)+2*camber_pos*x-x*x)
            dy=2*camber/((1-camber_pos)**2)*(camber_pos-x)
        a=math.atan(dy)
        upper.append((x-yt*math.sin(a),yc+yt*math.cos(a)))
        lower.append((x+yt*math.sin(a),yc-yt*math.cos(a)))
    return upper + list(reversed(lower[1:-1]))

def blade_solid(x0, r0, r1, chord, theta, twist_deg, thickness, camber, sweep=0.0):
    wires=[]
    for k,frac in enumerate((0.0,0.52,1.0)):
        r=r0+(r1-r0)*frac
        c=chord*(1.0-0.16*frac)
        twist=math.radians(twist_deg*frac)
        sweep_x=sweep*frac
        pts=[]
        for u,v in airfoil_points(thickness=thickness*(1-0.12*frac),camber=camber):
            # Rotate the local chord/thickness coordinates by spanwise twist.
            xx=sweep_x+c*(u*math.cos(twist)-v*math.sin(twist))
            tt=c*(u*math.sin(twist)+v*math.cos(twist))
            ang=theta
            y=r*math.cos(ang)-tt*math.sin(ang)
            z=r*math.sin(ang)+tt*math.cos(ang)
            pts.append(Vector(x0+xx,y,z))
        wires.append(cq.Wire.makePolygon(pts,close=True))
    return cq.Solid.makeLoft(wires,ruled=False)

def blade_row(x, hub, tip, count, chord, twist, thickness, camber, sweep=0.0, stator=False):
    # Build one parametric airfoil solid, then pattern it around the X shaft axis.
    # This preserves separate blade solids while avoiding repeated expensive lofts.
    base=blade_solid(x,hub,tip,chord,0.0,twist*(-1 if stator else 1),thickness,camber,sweep)
    solids=[base.rotate((0,0,0),(1,0,0),360.0*i/count) for i in range(count)]
    return cq.Compound.makeCompound(solids)

def rotor_disk(x, hub, tip, thickness, shaft_r):
    # Web + hub + rim as one valid solid; annular wheel envelope.
    web=annulus_x(x,thickness,tip-28,shaft_r)
    hub_s=annulus_x(x-0.5*thickness,2*thickness,hub+0.08*(tip-hub),shaft_r)
    rim=annulus_x(x-0.35*thickness,1.7*thickness,tip-28,tip-95)
    return web.fuse(hub_s).fuse(rim)

def radial_hole_markers(x, radius, theta0, count, hole_r=5.0, length=18.0):
    solids=[]
    for i in range(count):
        th=theta0+2*math.pi*i/count
        direction=Vector(0,math.cos(th),math.sin(th))
        start=Vector(x,radius*math.cos(th),radius*math.sin(th))
        solids.append(cq.Solid.makeCylinder(hole_r,length,start,direction))
    return cq.Compound.makeCompound(solids)

# -------------------- COMPRESSOR --------------------
x0=P['axial']['compressor_start']; x1=P['axial']['compressor_end']
# Separate inlet guide-vane row; its existence/count/geometry is an engineering layout assumption.
igv=blade_row(x0-120,P['compressor']['hub_radius_in']+15,P['compressor']['tip_radius_in']-15,
              P['compressor']['igv_vanes'],140.0,-31.0,0.10,0.03,0.0,True)
add_part('COMP_IGV_VANES',igv,'COMPRESSOR',note='Inlet guide vane row; layout/count estimated, not established by public stage-count table.')
for i in range(17):
    f=i/16
    x=x0+f*(x1-x0)
    rh=P['compressor']['hub_radius_in']+f*(P['compressor']['hub_radius_out']-P['compressor']['hub_radius_in'])
    rt=P['compressor']['tip_radius_in']+f*(P['compressor']['tip_radius_out']-P['compressor']['tip_radius_in'])
    chord=P['compressor']['rotor_chord']*(1-0.12*f)
    disk=rotor_disk(x-32,rh,rt, P['compressor']['disk_thickness'],P['shafts']['hp_radius'])
    add_part(f'COMP_ROTOR_DISK_STAGE_{i+1:02d}',disk,'COMPRESSOR',note='Disk dimensions estimated; not OEM drawing.')
    blades=blade_row(x,rh+25,rt-20,P['compressor']['rotor_blades_per_row'],chord,27-8*f,0.105-0.02*f,0.035,35*f)
    add_part(f'COMP_ROTOR_BLADES_STAGE_{i+1:02d}',blades,'COMPRESSOR',note='NACA-like parametric airfoil estimate; count and profile not OEM data.')
    if i<16:
        xs=x+0.5*(x1-x0)/16
        fs=min(1.0,(i+0.5)/16)
        rhs=P['compressor']['hub_radius_in']+fs*(P['compressor']['hub_radius_out']-P['compressor']['hub_radius_in'])
        rts=P['compressor']['tip_radius_in']+fs*(P['compressor']['tip_radius_out']-P['compressor']['tip_radius_in'])
        stat=blade_row(xs,rhs+20,rts-18,P['compressor']['stator_vanes_per_row'],P['compressor']['stator_chord'], -24+7*fs,0.095-0.015*fs,0.03,25*fs,True)
        add_part(f'COMP_STATOR_VANES_ROW_{i+1:02d}',stat,'COMPRESSOR',note='Interstage stator row count/layout estimated.')
# Compressor casing, split flange rings and inlet bellmouth
add_part('CASING_COMPRESSOR_MAIN',cone_shell_x(x0-120, x1-x0+260, 1450,1110,1360,1020),'CASING')
add_part('CASING_COMPRESSOR_INLET_FLANGE',annulus_x(x0-160,55,1455,1160),'CASING')
add_part('CASING_COMPRESSOR_EXIT_FLANGE',annulus_x(x1+85,55,1120,900),'CASING')
add_part('INLET_BELLMOUTH',cone_shell_x(x0-650,520,1570,1450,1160,1160),'AIR_SYSTEM')

# -------------------- SHAFTS --------------------
add_part('SHAFT_HP',annulus_x(-5750,9000,P['shafts']['hp_radius'],105),'ROTOR_SYSTEM',note='Solid-equivalent hollow shaft proxy; dimensions estimated.')
add_part('SHAFT_LP_HOLLOW',annulus_x(2100,3900,P['shafts']['lp_outer_radius'],P['shafts']['lp_inner_radius']),'ROTOR_SYSTEM',note='Coaxial hollow LP shaft proxy; dimensions estimated.')

# -------------------- COMBUSTOR --------------------
can_x=P['axial']['combustor_start']
can_r=P['combustor']['can_pitch_radius']
for i in range(P['combustor']['canisters']):
    th=2*math.pi*i/P['combustor']['canisters']
    cy=can_r*math.cos(th); cz=can_r*math.sin(th)
    def shifted(shape): return shape.translate(Vector(0,cy,cz))
    ro=P['combustor']['can_outer_radius']; ri=P['combustor']['liner_outer_radius']
    shell=annulus_x(can_x,P['combustor']['can_length'],ro,ro-28).translate(Vector(0,cy,cz))
    liner=annulus_x(can_x+65,P['combustor']['can_length']-130,ri,ri-12).translate(Vector(0,cy,cz))
    dome=cq.Solid.makeCone(ri*0.82,ri,100,Vector(can_x+P['combustor']['can_length']-65,cy,cz),Vector(1,0,0))
    injector=annulus_x(can_x-80,140,75,24).translate(Vector(0,cy,cz))
    add_part(f'COMB_CAN_{i+1:02d}_OUTER_SHELL',shell,'COMBUSTOR')
    add_part(f'COMB_CAN_{i+1:02d}_LINER',liner,'COMBUSTOR',note='Cooling liner simplified; perforations are not flow-validated.')
    add_part(f'COMB_CAN_{i+1:02d}_DOME',dome,'COMBUSTOR')
    add_part(f'COMB_CAN_{i+1:02d}_INJECTOR',injector,'FUEL_SYSTEM')
    # Swirler vanes as small radial plates around injector axis.
    vanes=[]
    for j in range(8):
        a=2*math.pi*j/8
        plate=cq.Workplane('XY').box(55,8,38).val().translate(Vector(can_x-5,cy+55*math.cos(a),cz+55*math.sin(a)))
        plate=plate.rotate((can_x,cy,cz),(can_x+1,cy,cz),a*180/math.pi)
        vanes.append(plate)
    add_part(f'COMB_CAN_{i+1:02d}_SWIRLER_VANES',cq.Compound.makeCompound(vanes),'FUEL_SYSTEM',note='Swirler geometry is a simplified manufacturable proxy.')

# Combustor outer casing (annular shell around all cans)
add_part('CASING_COMBUSTOR',annulus_x(can_x-100, P['combustor']['can_length']+250, 1270,1160),'CASING')

# -------------------- TURBINE --------------------
turb_x=[1750.0,2350.0,3300.0,4050.0]
for i,x in enumerate(turb_x):
    tip=P['turbine']['tip_radii'][i]; hub=P['turbine']['hub_radius']+i*35
    spool='HPT' if i<2 else 'LPT'
    disk=rotor_disk(x-42,hub,tip,P['turbine']['disk_thickness'],P['shafts']['hp_radius'] if i<2 else P['shafts']['lp_outer_radius'])
    add_part(f'{spool}_ROTOR_DISK_STAGE_{(i%2)+1:02d}',disk,'TURBINE_ROTOR')
    blades=blade_row(x,hub+28,tip-22,P['turbine']['rotor_blades_per_row'],P['turbine']['rotor_chord'],34-5*i,0.13-0.012*i,0.045,22*i)
    add_part(f'{spool}_ROTOR_BLADES_STAGE_{(i%2)+1:02d}',blades,'TURBINE_ROTOR',note='Hot-section airfoil and count are estimated, not OEM data.')
    # One upstream nozzle row per rotor stage (assumed architecture).
    nx=x-180
    nozz=blade_row(nx,hub+18,tip-14,P['turbine']['nozzle_vanes_per_row'],P['turbine']['nozzle_chord'], -29+4*i,0.12-0.01*i,0.04,18*i,True)
    add_part(f'{spool}_NOZZLE_VANES_STAGE_{(i%2)+1:02d}',nozz,'TURBINE_STATOR',note='Nozzle row count and placement are reconstruction assumptions.')

add_part('CASING_TURBINE_MAIN',cone_shell_x(1500,3000,1190,1430,1080,1310),'CASING')
add_part('CASING_TURBINE_SPLIT_FLANGE_FRONT',annulus_x(1480,65,1205,1080),'CASING')
add_part('CASING_TURBINE_SPLIT_FLANGE_REAR',annulus_x(4420,65,1445,1300),'CASING')
add_part('EXHAUST_DIFFUSER',cone_shell_x(4500,1980,1430,1650,1310,1530),'EXHAUST_SYSTEM')
add_part('EXHAUST_OUTLET_FLANGE',annulus_x(6480,70,1660,1530),'EXHAUST_SYSTEM')

# -------------------- BEARINGS / SUPPORTS / HARDWARE --------------------
for idx,x in enumerate((-5350,-250,2850,5650),1):
    outer=cq.Solid.makeCylinder(390,240,Vector(x-120,0,0),Vector(1,0,0))
    inner=cq.Solid.makeCylinder(230,242,Vector(x-121,0,0),Vector(1,0,0))
    housing=outer.cut(inner)
    add_part(f'BEARING_HOUSING_{idx:02d}',housing,'BEARING_SYSTEM')
    foot=cq.Workplane('XY').box(520,180,720).val().translate(Vector(x, -430,0))
    add_part(f'BEARING_PEDESTAL_{idx:02d}',foot,'BEARING_SYSTEM',note='Support envelope is estimated; not a load-rated design.')
# Skid rails (reference supports only)
for z in (-900,900):
    rail=cq.Workplane('XY').box(11200,220,180).val().translate(Vector(0,-1450,z))
    add_part(f'SKID_RAIL_Z{int(z):+05d}',rail,'BASE_FRAME')

# Export each named geometric component as an independent STEP file. Rotor/stator
# blade rows are compounds of separate blade solids; disks, casings, liners,
# injectors, bearings and shafts remain separate named STEP parts.
STEP_DIR.mkdir(parents=True,exist_ok=True)
PARTS_DIR.mkdir(parents=True,exist_ok=True)
for name, shape in shape_by_name.items():
    out_step=PARTS_DIR/f'{name}.step'
    if out_step.exists() and out_step.stat().st_size>1024:
        print('STEP exists, skip', name, flush=True)
        continue
    print('exporting component', name, flush=True)
    cq.exporters.export(shape,str(out_step),exportType='STEP',unit='MM',tolerance=0.1,angularTolerance=1.0)

# Export STEP assemblies with individually named child solids. This is the preferred
# STAR-CCM+ transfer path when the importer preserves STEP product structure.
ASSEMBLY_DIR.mkdir(parents=True, exist_ok=True)
assembly_tree=[]

def add_named_shape(assembly, part_id, shape, split_solids=False, child_prefix=None):
    if split_solids:
        solids=shape.Solids()
        for idx, solid in enumerate(solids,1):
            child_name=f'{child_prefix or part_id}_BLADE_{idx:03d}'
            assembly.add(solid,name=child_name)
            assembly_tree.append({'assembly_id':assembly.name,'child_id':child_name,'source_component':part_id})
    else:
        assembly.add(shape,name=part_id)
        assembly_tree.append({'assembly_id':assembly.name,'child_id':part_id,'source_component':part_id})

def save_named_assembly(assembly_id, child_specs):
    a=cq.Assembly(name=assembly_id)
    start=len(assembly_tree)
    for part_id, split, prefix in child_specs:
        add_named_shape(a,part_id,shape_by_name[part_id],split,prefix)
    out=ASSEMBLY_DIR/f'{assembly_id}.step'
    if not out.exists() or out.stat().st_size<1024:
        print('exporting named STEP assembly',assembly_id,flush=True)
        a.save(str(out),exportType='STEP',mode='default',tolerance=0.1,angularTolerance=1.0)
    return len(assembly_tree)-start

# Inlet guide vanes
save_named_assembly('COMP_IGV_ASSEMBLY',[('COMP_IGV_VANES',True,'COMP_IGV')])
# Compressor: one rotor wheel assembly per stage and one separate stator row assembly.
for i in range(1,18):
    n=f'{i:02d}'
    save_named_assembly(f'COMP_ROTOR_STAGE_{n}_ASSEMBLY',[
        (f'COMP_ROTOR_DISK_STAGE_{n}',False,None),
        (f'COMP_ROTOR_BLADES_STAGE_{n}',True,f'COMP_ROTOR_STAGE_{n}')])
    if i<=16:
        save_named_assembly(f'COMP_STATOR_ROW_{n}_ASSEMBLY',[
            (f'COMP_STATOR_VANES_ROW_{n}',True,f'COMP_STATOR_ROW_{n}')])
# Turbine stages: each assembly includes its nozzle row, rotor wheel and rotor blades.
for i in range(1,3):
    n=f'{i:02d}'
    save_named_assembly(f'HPT_STAGE_{n}_ASSEMBLY',[
        (f'HPT_NOZZLE_VANES_STAGE_{n}',True,f'HPT_STAGE_{n}_NOZZLE'),
        (f'HPT_ROTOR_DISK_STAGE_{n}',False,None),
        (f'HPT_ROTOR_BLADES_STAGE_{n}',True,f'HPT_STAGE_{n}_ROTOR')])
    save_named_assembly(f'LPT_STAGE_{n}_ASSEMBLY',[
        (f'LPT_NOZZLE_VANES_STAGE_{n}',True,f'LPT_STAGE_{n}_NOZZLE'),
        (f'LPT_ROTOR_DISK_STAGE_{n}',False,None),
        (f'LPT_ROTOR_BLADES_STAGE_{n}',True,f'LPT_STAGE_{n}_ROTOR')])
# Combustor cans: separate shells/liners/domes/injectors and separately named swirler vanes.
for i in range(1,11):
    n=f'{i:02d}'
    save_named_assembly(f'COMB_CAN_{n}_ASSEMBLY',[
        (f'COMB_CAN_{n}_OUTER_SHELL',False,None),
        (f'COMB_CAN_{n}_LINER',False,None),
        (f'COMB_CAN_{n}_DOME',False,None),
        (f'COMB_CAN_{n}_INJECTOR',False,None),
        (f'COMB_CAN_{n}_SWIRLER_VANES',True,f'COMB_CAN_{n}_SWIRLER')])

with open(META_DIR/'ASSEMBLY_TREE_REV6.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=['assembly_id','child_id','source_component'])
    w.writeheader(); w.writerows(assembly_tree)

# Nomenclature and geometry provenance.
META_DIR.mkdir(exist_ok=True)
for row in rows:
    step_path = STEP_DIR / row['step_file']
    row['sha256'] = hashlib.sha256(step_path.read_bytes()).hexdigest()
with open(META_DIR/'BOM_REV6.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(META_DIR/'GEOMETRY_PARAMETERS_REV6.json','w',encoding='utf-8') as f:
    json.dump({'project':'H100_REV6','parameters':P,'provenance':{
        'public_facts':['17 axial compressor stages','10 multi-can combustors','4 axial turbine stages: 2 HP + 2 LP','two-shaft architecture'],
        'engineering_estimates':['all internal dimensions','interpretation as 17 modelled rotor rows','one inlet guide-vane row and 16 interstage stator rows','blade profiles and counts','stator row arrangement','disk geometry','shaft diameters','casing wall thicknesses','bearing and support dimensions','combustor internal details'],
        'not_certified':['OEM equivalence','manufacturing release','CFD','FEA','rotordynamics','thermal validation','material specification']},
        'component_count':len(rows),'step_file_count':len(shape_by_name),'assembly_count':len(list(ASSEMBLY_DIR.glob('*.step'))) },f,indent=2)
with open(META_DIR/'COMPONENT_NAMES.txt','w',encoding='utf-8') as f:
    f.write('\n'.join(r['part_id'] for r in rows)+'\n')
print(f'Generated {len(rows)} named geometric components / STEP files')
print(f'Named STEP components: {PARTS_DIR}')
