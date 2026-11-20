from __future__ import annotations
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / 'frontend_reference' / 'assets' / 'h100_rev6_body.glb'
MANIFEST = ROOT / 'frontend_reference' / 'assets' / 'h100_rev6_manifest.json'
HTML = ROOT / 'frontend_reference' / 'gas_turbine_3d_reference.html'
EXPECTED_GROUPS = {'HP_ROTOR','LP_ROTOR','STATOR','CASING','COMBUSTOR','COMPRESSOR','TURBINE','SKID'}


def glb_json(path: Path):
    data = path.read_bytes()
    magic, version, total = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF' and version == 2 and total == len(data)
    chunk_len, chunk_type = struct.unpack_from('<I4s', data, 12)
    assert chunk_type == b'JSON'
    return json.loads(data[20:20+chunk_len])


def test_rev6_glb_contains_all_named_component_meshes_and_groups():
    assert ASSET.is_file() and ASSET.stat().st_size > 1_000_000
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    gltf = glb_json(ASSET)
    names = {node.get('name') for node in gltf['nodes']}
    assert manifest['component_count'] == 135
    assert len(manifest['parts']) == 135
    assert set(manifest['groups']) == EXPECTED_GROUPS
    assert EXPECTED_GROUPS.issubset(names)
    assert len(gltf['meshes']) == 135
    assert manifest['triangle_count'] == 112520
    assert manifest['display_transform']['scale'] == 0.001


def test_frontend_loads_rev6_and_binds_two_spools_to_model_rpm():
    html = HTML.read_text(encoding='utf-8')
    assert 'GLTFLoader.js' in html
    assert "loader.load('assets/h100_rev6_body.glb'" in html
    assert 'rev6HpRotorGroup.rotation.x' in html and 'hpRPM' in html
    assert 'rev6LpRotorGroup.rotation.x' in html and 'lpRPM' in html
    assert "window.H100_REV6_BODY_AUDIT" in html
    assert "if (!externalTelemetryMode) updatePhysicsSimulation(dt)" in html


def test_rev6_groups_cover_the_expected_component_mapping():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    groups = {row['display_group'] for row in manifest['parts']}
    assert groups == EXPECTED_GROUPS
    assert sum(1 for row in manifest['parts'] if row['display_group'] == 'HP_ROTOR') == 39
    assert sum(1 for row in manifest['parts'] if row['display_group'] == 'LP_ROTOR') == 5
