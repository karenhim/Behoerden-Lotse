"""Startseite, statische Auslieferung, Pfadschutz, Gestaltung (Plan 01-05: FUND-05, FUND-06, D-07, D-09)."""
import os
import pathlib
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


def _record_fs_calls(m):
    """Record every Path.resolve/stat/is_file/read_bytes call while `m` is active (CR-01).

    Each call is stored as (name, path, inside). `inside` is purely lexical (normpath, no
    file system). A path outside app.STATIC is blocked with OSError and never reaches the
    original method, so even a red run cannot contact a foreign host over SMB.
    """
    import app
    calls = []

    def wrap(name, original):
        def recorder(self, *args, **kwargs):
            path = os.fspath(self)
            inside = pathlib.Path(os.path.normpath(path)).is_relative_to(app.STATIC)
            calls.append((name, path, inside))
            if not inside:
                raise OSError("vom Test blockiert")
            return original(self, *args, **kwargs)
        return recorder

    for name in ("resolve", "stat", "is_file", "read_bytes"):
        m.setattr(pathlib.Path, name, wrap(name, getattr(pathlib.Path, name)))
    return calls


def test_static_recorder_sees_inside_calls(web, monkeypatch):
    import app
    with monkeypatch.context() as m:
        calls = _record_fs_calls(m)
        status, _, _ = web.request("GET", "/static/app.css")
    assert status == 200
    assert calls, "Rekorder hat keinen Aufruf aus dem Server-Thread gesehen"
    assert all(inside for _, _, inside in calls), calls
    assert all(Path(p).is_relative_to(app.STATIC) for _, p, _ in calls), calls


@pytest.mark.parametrize("path", [
    "/static///host/share/x.css",
    "/static/%5c%5chost%5cshare%5cx.css",
    "/static//x.css",
    "/static/C:/Windows/win.ini",
    "/static/./app.css",
    "/static/",
    "/static/../app.py",
    "/static/%2e%2e/app.py",
    "/static/fonts/../../app.py",
    "/static/..%5capp.py",
], ids=lambda p: p)
def test_static_rejects_before_filesystem_access(web, monkeypatch, path):
    with monkeypatch.context() as m:
        calls = _record_fs_calls(m)
        status, _, body = web.request("GET", path)
    assert status == 404, (status, calls)
    assert "Nicht gefunden" in body.decode("utf-8"), (body, calls)
    assert calls == [], calls


# --- Aufgabe 2: Startseite und Gestaltung -------------------------------------------------

import re  # noqa: E402

CSS_PATH = ROOT / "web" / "static" / "app.css"
TEMPLATE_FILES = sorted((ROOT / "web" / "templates").glob("*.html"))


def _css():
    return CSS_PATH.read_text(encoding="utf-8")


def _token(name):
    match = re.search(rf"--{name}:\s*(#[0-9a-fA-F]{{6}})\b", _css())
    assert match, f"CSS-Variable --{name} fehlt"
    return match.group(1)


def contrast(hex_a, hex_b):
    """WCAG-2.1-Kontrastverhältnis zweier #RRGGBB-Farben (relative Leuchtdichte)."""
    def luminance(hex_color):
        channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    la, lb = sorted((luminance(hex_a), luminance(hex_b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_start_page_is_german(web):
    status, headers, body = web.request("GET", "/")
    html = body.decode("utf-8")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert '<html lang="de">' in html
    assert "<h1>Brief hochladen</h1>" in html
    assert '<section id="ergebnis" aria-live="polite">' in html
    assert headers["content-security-policy"] == "default-src 'self'"
    assert headers["x-content-type-options"] == "nosniff"


def test_css_served(web):
    status, headers, _ = web.request("GET", "/static/app.css")
    assert status == 200
    assert headers["content-type"].startswith("text/css")


def test_palette_tokens():
    css = _css()
    for name, value in (("dunkel", "#26272B"), ("hell", "#F7F6F2"),
                        ("rot", "#B3131B"), ("rosa", "#F2B8B8")):
        assert _token(name).upper() == value
    assert re.search(r'font-family:[^;]*"Public Sans"[^;]*system-ui', css)


def test_contrast_pairs():
    dunkel, hell, rot, rosa = (_token(n) for n in ("dunkel", "hell", "rot", "rosa"))
    for fg, bg in ((dunkel, hell), (rot, hell), (hell, rot), (dunkel, rosa)):
        assert contrast(fg, bg) >= 4.5, (fg, bg)
    assert contrast(rot, rosa) < 4.5  # deshalb nie Rot als Text auf Rosa
    for block in re.findall(r"\{([^{}]*)\}", _css()):
        red_text = re.search(r"(?<![-\w])color:\s*var\(--rot\)", block)
        pink_bg = re.search(r"background(-color)?:\s*var\(--rosa\)", block)
        assert not (red_text and pink_bg), block


def test_focus_visible():
    assert re.search(r":focus-visible[^{]*\{[^}]*outline", _css())


def test_no_external_urls():
    for path in TEMPLATE_FILES + [CSS_PATH]:
        text = path.read_text(encoding="utf-8")
        assert "http://" not in text and "https://" not in text, path.name


def test_base_links_stylesheet(web):
    _, _, body = web.request("GET", "/")
    html = body.decode("utf-8")
    assert '<link rel="stylesheet" href="/static/app.css">' in html
    assert 'name="viewport"' in html


def test_no_inline_style_or_script():
    for path in TEMPLATE_FILES:
        text = path.read_text(encoding="utf-8")
        assert "<style" not in text, path.name
        assert not re.search(r"\sstyle\s*=", text), path.name
        assert not re.search(r"<script(?![^>]*\ssrc=)[^>]*>", text), path.name


# --- Plan 02-09: das hidden-Attribut wirkt wirklich ----------------------------------------------

def test_hidden_attribute_beats_the_display_rules():
    css = re.sub(r"/\*.*?\*/", "", _css(), flags=re.S)  # eine Regel im Kommentar zählt nicht
    blocks = [rule.group(2) for rule in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)
              if "[hidden]" in [s.strip() for s in rule.group(1).split(",")]
              and css[:rule.start()].count("{") == css[:rule.start()].count("}")]  # nicht in @media
    assert blocks, "keine [hidden]-Regel auf oberster Ebene"
    assert any(re.search(r"(?<![-\w])display:\s*none\s*!important", b) for b in blocks), blocks
