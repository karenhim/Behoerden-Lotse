"""Startseite, statische Auslieferung, Pfadschutz, Gestaltung (Plan 01-05: FUND-05, FUND-06, D-07, D-09)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "web" / "static" / "fonts"


# --- Aufgabe 1: statische Dateien und Schrift ---------------------------------------------

def test_fonts_are_woff2():
    for name in ("PublicSans-Regular.woff2", "PublicSans-Bold.woff2"):
        data = (FONTS / name).read_bytes()
        assert data[:4] == b"wOF2", name
        assert len(data) > 10_000, name
    assert "SIL Open Font License" in (FONTS / "OFL.txt").read_text(encoding="utf-8")


def test_font_served_with_type(web):
    status, headers, body = web.request("GET", "/static/fonts/PublicSans-Regular.woff2")
    assert status == 200
    assert headers["content-type"] == "font/woff2"
    assert body[:4] == b"wOF2"
    assert "content-security-policy" in headers


@pytest.mark.parametrize("path", [
    "/static/../app.py",
    "/static/%2e%2e/app.py",
    "/static/fonts/../../app.py",
    "/static/..%5capp.py",
])
def test_static_traversal_is_blocked(web, path):
    status, _, body = web.request("GET", path)
    assert status == 404
    assert b"import" not in body


def test_static_unknown_suffix_is_404(web, tmp_path, monkeypatch):
    import app
    (tmp_path / "x.py").write_text("import os\n", encoding="utf-8")
    (tmp_path / "x.css").write_text("body{}\n", encoding="utf-8")
    monkeypatch.setattr(app, "STATIC", tmp_path)
    assert web.request("GET", "/static/x.py")[0] == 404
    assert web.request("GET", "/static/x.css")[0] == 200


def test_static_missing_file_is_404(web):
    assert web.request("GET", "/static/fehlt.css")[0] == 404
