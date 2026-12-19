"""Architekturwächter: Routenschicht, Transaktionen nur im Kern, Briefdaten nur über den Kern."""
import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "gold" / "samples" / "finanzamt_01.txt"

# D-17 Kern, D-19 Memory-API: nur diese Module dürfen SQL auf letter/corrections enthalten.
LETTER_DATA_LAYER = {"core.py", "db.py", "memory.py"}
# Nur der Kern (D-17) und die Migrationen in db.py dürfen Schreibtransaktionen öffnen.
TX_OWNERS = {"core.py", "db.py"}

APP_FORBIDDEN_IMPORTS = {"sqlite3", "db", "memory", "extractor", "privacy", "ocr", "explainer",
                         "pipeline", "correct"}
SQL_KEYWORDS = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b")
TX_STATEMENT = re.compile(
    r"(?i)^\s*(BEGIN(\s+(DEFERRED|IMMEDIATE|EXCLUSIVE))?(\s+TRANSACTION)?"
    r"|COMMIT(\s+TRANSACTION)?|END(\s+TRANSACTION)?|ROLLBACK(\s+TRANSACTION)?)\s*;?\s*$")
LETTER_SQL = re.compile(r"(?is)\b(FROM|INTO|UPDATE|JOIN)\s+(letter|corrections)\b")
TX_METHODS = {"commit", "rollback", "executescript"}


def root_modules(exempt):
    """Alle Wurzelmodule außer den Ausnahmen; neue Module (z. B. import_memory.py) zählen mit."""
    return [p for p in sorted(ROOT.glob("*.py")) if p.name not in exempt]


def is_tx_call(node):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "tx" and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "db")


def tx_violations(source, name):
    """Fundstellen `datei:zeile: grund` für Schreibtransaktionen im Quelltext."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if is_tx_call(node):
            found.append(f"{name}:{node.lineno}: Aufruf db.tx")
        elif isinstance(node, ast.ImportFrom) and node.module == "db" \
                and any(alias.name == "tx" for alias in node.names):
            found.append(f"{name}:{node.lineno}: from db import tx")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in TX_METHODS:
            found.append(f"{name}:{node.lineno}: Aufruf .{node.func.attr}()")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and TX_STATEMENT.match(node.value):
            found.append(f"{name}:{node.lineno}: Transaktionsanweisung {node.value.strip()!r}")
    return found


def docstring_nodes(tree):
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                skip.add(id(first.value))
    return skip


def letter_sql_violations(source, name):
    """SQL-Zeichenketten (außer Docstrings) auf die Tabellen letter oder corrections."""
    tree = ast.parse(source)
    skip = docstring_nodes(tree)
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in skip and LETTER_SQL.search(node.value):
            found.append(f"{name}:{node.lineno}: SQL auf letter/corrections")
    return found


def test_app_has_no_sql_and_no_domain_imports():
    text = (ROOT / "app.py").read_text(encoding="utf-8")
    imported = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imported.add(node.module.split(".")[0])
    assert imported & APP_FORBIDDEN_IMPORTS == set()
    assert SQL_KEYWORDS.findall(text) == []


def test_tx_detector_self_check():
    bad = ("with db.tx(c):\n    pass\n"
           "conn.commit()\n"
           'conn.execute("BEGIN IMMEDIATE")\n'
           "from db import tx\n")
    assert len(tx_violations(bad, "synthetisch.py")) == 4
    ok = 'x = "BEGIN:VCALENDAR"\nconn.execute("SELECT 1")\n'
    assert tx_violations(ok, "synthetisch.py") == []


def test_only_core_opens_write_transactions():
    modules = root_modules(TX_OWNERS)
    assert modules, "keine Wurzelmodule gefunden: der Wächter liefe leer"
    found = []
    for path in modules:
        found += tx_violations(path.read_text(encoding="utf-8"), path.name)
    assert found == []
    core_tree = ast.parse((ROOT / "core.py").read_text(encoding="utf-8"))
    assert any(is_tx_call(node) for node in ast.walk(core_tree)), "core.py ruft db.tx nicht auf"


def test_letter_data_only_through_core():
    assert len(letter_sql_violations('conn.execute("SELECT id FROM letter")', "s.py")) == 1
    for harmless in ('x = "Brief (letter) aus Berlin"',
                     'conn.execute("SELECT 1 FROM usage")',
                     '"""Liest from letter."""\nx = 1\n'):
        assert letter_sql_violations(harmless, "s.py") == []
    modules = root_modules(LETTER_DATA_LAYER)
    assert modules, "keine Wurzelmodule gefunden: der Wächter liefe leer"
    found = []
    for path in modules:
        found += letter_sql_violations(path.read_text(encoding="utf-8"), path.name)
    assert found == []


def test_server_binds_localhost():
    text = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'HTTPServer(("127.0.0.1"' in text
    assert "0.0.0.0" not in text


def test_letter_types_unchanged():
    import extractor
    assert extractor.LETTER_TYPES == ["finanzamt", "buergeramt", "krankenkasse",
                                      "rundfunkbeitrag", "jobcenter", "einwanderung", "other"]


def test_jinja_autoescape_contexts():
    import app
    template = app.ENV.from_string('<p>{{ x }}</p><a title="{{ y }}">z</a>')
    html = template.render(x="<script>alert(1)</script>", y='" onmouseover="x')
    assert "&lt;script&gt;" in html
    assert "&#34; onmouseover=&#34;x" in html
    assert "<script>" not in html
    assert app.ENV.autoescape("seite.html")


def test_core_runs_without_server(tmp_path, fake_llm_cls):
    import core
    from sweep import load_gold
    probe = subprocess.run([sys.executable, "-c", "import core, sys; print('app' in sys.modules)"],
                           cwd=ROOT, capture_output=True, text=True)
    assert probe.returncode == 0, probe.stderr
    assert probe.stdout.strip() == "False"
    lotse = core.Lotse.open(tmp_path / "a.db", fake_llm_cls(load_gold()))
    try:
        result = lotse.start_letter(SAMPLE, send=True, store=True)
        assert result["prediction"]["sender"] == "Finanzamt Berlin-Mitte"
        assert lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 1
    finally:
        lotse.close()


def test_core_matches_web(tmp_path, web, fake_llm_cls):
    import core
    from sweep import load_gold
    query = "SELECT pred_json, conf_json, letter_type, explanation_text FROM letter"
    kern = core.Lotse.open(tmp_path / "kern" / "a.db", fake_llm_cls(load_gold()))
    try:
        kern.start_letter(SAMPLE, send=True, store=True)
        direct = [tuple(row) for row in kern.conn.execute(query)]
    finally:
        kern.close()
    status, _, body = web.request("POST", "/api/letters?send=1&store=1",
                                  body=SAMPLE.read_bytes(),
                                  headers={"X-Filename": "finanzamt_01.txt"})
    assert status == 200, body[:200]
    via_web = [tuple(row) for row in web.lotse.conn.execute(query)]
    assert len(direct) == len(via_web) == 1
    assert direct == via_web


def test_model_never_called_inside_transaction(tmp_path, fake_llm_cls):
    import core
    from sweep import load_gold

    class Watching(fake_llm_cls):
        owner = None
        checked = 0

        def __call__(self, **kw):
            assert not self.owner.conn.in_transaction, "Modellaufruf innerhalb einer Transaktion"
            Watching.checked += 1
            return super().__call__(**kw)

    llm = Watching(load_gold())
    lotse = core.Lotse.open(tmp_path / "a.db", llm)
    llm.owner = lotse
    try:
        lotse.start_letter(SAMPLE, send=True, store=True)
    finally:
        lotse.close()
    assert Watching.checked >= 2  # Extraktion und Erklärung
