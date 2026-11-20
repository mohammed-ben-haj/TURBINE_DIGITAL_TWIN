from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / 'frontend_reference' / 'gas_turbine_3d_reference.html'
MAPPING = ROOT / 'visualization_3d' / 'component_mapping.json'


def test_three_independent_visual_views_are_wired():
    source = HTML.read_text(encoding='utf-8')
    for view in ('exterior', 'cutaway', 'exploded'):
        assert f"setCameraView('{view}')" in source
    assert 'function setCameraView(type)' in source


def test_hp_lp_rotors_use_separate_state_variables():
    source = HTML.read_text(encoding='utf-8')
    assert 'hpRotorGroup.rotation.x' in source
    assert 'lpRotorGroup.rotation.x' in source
    assert 'Number.isFinite(state.hp_rpm)' in source
    assert 'Number.isFinite(state.rpm)' in source
    assert 'ROTOR_VISUAL_SPEED_SCALE' in source


def test_stationary_and_rotating_stage_groups_are_separate():
    source = HTML.read_text(encoding='utf-8')
    assert 'statorGroup.add(vaneRow)' in source
    assert 'nozzleRow' in source and 'statorGroup.add(nozzleRow)' in source
    assert 'spool.add(bladeGroup)' in source
    assert 'hpRotorGroup.add(bladeGroup)' in source


def test_combustor_injector_and_swirler_details_exist():
    source = HTML.read_text(encoding='utf-8')
    assert 'Fuel injector head and swirler ring details' in source
    assert 'swirlerVaneMat' in source
    assert 'combustorGroup.add(canGroup)' in source


def test_inlet_and_exhaust_flow_tracers_are_separate_and_documented():
    source = HTML.read_text(encoding='utf-8')
    assert 'inletParticleSystem' in source
    assert 'particleSystem' in source
    assert 'state.air_flow' in source
    mapping = json.loads(MAPPING.read_text(encoding='utf-8'))
    assert 'flow_visualization' in mapping
    assert mapping['flow_visualization']['inlet_air']['meaning'].lower().find('not cfd') >= 0


def test_exploded_offsets_are_visual_only_for_both_spools_and_casings():
    source = HTML.read_text(encoding='utf-8')
    for token in ('casingGroup.position.y', 'combustorGroup.position.y',
                  'statorGroup.position.y', 'hpRotorGroup.position.y',
                  'lpRotorGroup.position.y', 'compressorGroup.position.y',
                  'turbineGroup.position.y'):
        assert token in source
    assert 'presentation only, never fed back to physics' in source


def test_rev3_uses_lofted_three_dimensional_airfoil_geometry():
    source = HTML.read_text(encoding='utf-8')
    assert 'const sections = 9, pointsPerSection = 32' in source
    assert 'const twist = (t - 0.5) * 0.34' in source
    assert 'geo.computeVertexNormals()' in source


def test_rev3_adds_mechanical_detail_without_removing_major_modules():
    source = HTML.read_text(encoding='utf-8')
    for token in ('Casing_Flanges_And_Ribs', 'Bearing housings', 'coolingBand',
                  'wheelWeb', 'addBoltCircle', 'Exhaust diffuser stiffening ribs'):
        assert token in source
    for token in ('for (let s = 0; s < 10; s++)', 'for (let t = 0; t < 4; t++)',
                  'for (let c = 0; c < 10; c++)'):
        assert token in source
