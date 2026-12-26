from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "visualization_3d" / "h100_digital_twin_3d.html"
SERVER = ROOT / "serve_h100_3d.py"


def test_delivered_viewer_is_a_three_js_page_with_read_only_state_bridge():
    source = HTML.read_text(encoding="utf-8")
    assert "three.js" in source.lower() or "three.min.js" in source.lower()
    assert "fetch('/api/h100/state'" in source
    assert "H100_REV6_COUPLED_REFERENCE" in source
    assert "requestAnimationFrame" in source


def test_server_serves_the_existing_viewer_and_local_state_endpoint():
    source = SERVER.read_text(encoding="utf-8")
    assert "parent/'visualization_3d'" in source
    assert "h100_digital_twin_3d.html" in source
    assert "/api/h100/state" in source
    assert "127.0.0.1" in source
