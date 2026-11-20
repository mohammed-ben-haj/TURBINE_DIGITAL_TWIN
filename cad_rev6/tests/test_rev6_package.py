import csv, json, re, hashlib
from pathlib import Path
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
STEP = ROOT / 'step' / 'parts'


def test_bom_has_135_named_step_components():
    rows = list(csv.DictReader(open(ROOT/'metadata'/'BOM_REV6.csv', encoding='utf-8')))
    assert len(rows) == 135
    assert len({r['part_id'] for r in rows}) == 135
    assert len({r['step_file'] for r in rows}) == 135
    assert all((ROOT/'step'/r['step_file']).is_file() for r in rows)
    for r in rows:
        data = (ROOT/'step'/r['step_file']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == r['sha256']


def test_all_step_files_have_iso_header_and_mm_units():
    files = sorted(STEP.glob('*.step'))
    assert len(files) == 135
    for p in files:
        data = p.read_text(encoding='latin-1', errors='ignore')
        assert data.startswith('ISO-10303-21;'), p.name
        assert 'SI_UNIT(.MILLI.,.METRE.)' in data, p.name
        assert "FILE_SCHEMA(('AUTOMOTIVE_DESIGN" in data, p.name


def test_public_architecture_counts():
    p = json.loads((ROOT/'metadata'/'GEOMETRY_PARAMETERS_REV6.json').read_text())
    q = p['parameters']
    assert q['compressor']['rotor_stages_public'] == 17
    assert q['combustor']['canisters'] == 10
    assert q['turbine']['hp_stages'] == 2
    assert q['turbine']['lp_stages'] == 2
    assert p['component_count'] == 135
    assert p['step_file_count'] == 135


def test_representative_step_breps_reimport_valid():
    samples = [
        'COMP_ROTOR_BLADES_STAGE_01.step',
        'COMP_STATOR_VANES_ROW_01.step',
        'COMP_IGV_VANES.step',
        'COMB_CAN_01_LINER.step',
        'HPT_ROTOR_BLADES_STAGE_01.step',
        'CASING_TURBINE_MAIN.step',
    ]
    for name in samples:
        shape = cq.importers.importStep(str(STEP/name)).val()
        assert shape.isValid(), name
        assert shape.Volume() > 0, name


def test_rotor_disk_is_continuous_solid():
    shape = cq.importers.importStep(str(STEP/'COMP_ROTOR_DISK_STAGE_01.step')).val()
    assert shape.isValid()
    assert len(shape.Solids()) == 1


def test_named_step_assembly_tree():
    files = sorted((ROOT/'step'/'assemblies').glob('*.step'))
    assert len(files) == 48
    for p in files:
        data = p.read_text(encoding='latin-1', errors='ignore')
        assert data.startswith('ISO-10303-21;'), p.name
        assert "FILE_SCHEMA(('AUTOMOTIVE_DESIGN" in data, p.name
        assert 'SI_UNIT(.MILLI.,.METRE.)' in data, p.name
    rotor = (ROOT/'step'/'assemblies'/'COMP_ROTOR_STAGE_01_ASSEMBLY.step').read_text(encoding='latin-1', errors='ignore')
    assert "PRODUCT('COMP_ROTOR_STAGE_01_BLADE_001'" in rotor
    assert "PRODUCT('COMP_ROTOR_DISK_STAGE_01'" in rotor
    tree = list(csv.DictReader(open(ROOT/'metadata'/'ASSEMBLY_TREE_REV6.csv', encoding='utf-8')))
    assert len(tree) == 993


def test_import_automation_files_exist():
    assert (ROOT/'freecad'/'Import_H100_REV6_STEP_Assemblies.FCMacro').is_file()
    assert (ROOT/'starccm'/'Import_H100_REV6_STEP_Assemblies.java').is_file()
