"""Demo web UI over the real pipeline: upload a letter, see the result card, correct a field.

    python app.py                 # http://localhost:8000
    python app.py --port 8080
    python app.py --offline       # no API calls: canned answers for gold/samples only

Standard library only (http.server). Single-threaded on purpose: the SQLite memory
connection is not shared across threads, and a demo has one user.
The uploaded file is written to a temp file, processed, and deleted right away;
only the masked text and the result are kept (same as pipeline.py).
"""
import argparse
import json
import os
import tempfile
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from correct import apply_correction
from extractor import FIELDS
from harness import load_harness
from memory import Memory
from pipeline import ICS_DIR, RESULTS_DIR, process
from services import residence_route

HERE = Path(__file__).parent
SAMPLES_DIR = HERE / "gold" / "samples"
ALLOWED = {".txt", ".pdf", ".jpg", ".jpeg", ".png", ".webp"}

STATE = {"llm": None, "memory": None, "harness": "v0", "offline": False}


def samples():
    return sorted(p.name for p in SAMPLES_DIR.glob("*.txt"))


def run_letter(path, lang, use_memory):
    harness = load_harness(STATE["harness"])
    harness.use_memory = use_memory
    result = process(path, harness, STATE["llm"], STATE["memory"], lang)
    result["memory_size"] = STATE["memory"].count()
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("  " + fmt % args)

    def _send(self, status, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, status=200):
        self._send(status, json.dumps(obj, ensure_ascii=False))

    def _body(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def do_GET(self):
        request = urlsplit(self.path)
        if request.path == "/api/residence-route":
            municipality = parse_qs(request.query).get("municipality", [""])[0].strip()
            if not municipality or len(municipality) > 100:
                return self._json({"error": "Choose your new municipality."}, 400)
            return self._json(residence_route(municipality))
        if self.path == "/":
            return self._send(200, PAGE, "text/html; charset=utf-8")
        if self.path == "/api/info":
            return self._json({"samples": samples(), "harness": STATE["harness"],
                               "offline": STATE["offline"],
                               "memory_size": STATE["memory"].count()})
        if self.path == "/dashboard":
            dash = HERE / "dashboard" / "index.html"
            if dash.exists():  # read fresh each time: re-running viewer.py updates it live
                back = ('<a href="/" style="position:fixed;top:12px;right:16px;z-index:9;'
                        'font:600 14px system-ui;color:#2f5bea;background:#fff;padding:6px 12px;'
                        'border:1px solid #2f5bea;border-radius:8px;text-decoration:none">'
                        '← Back to Behörden-Lotse</a>')
                html = dash.read_text(encoding="utf-8").replace("<body>", "<body>" + back, 1)
                return self._send(200, html, "text/html; charset=utf-8")
            return self._send(404, "<p>No dashboard yet: run sweep.py, then viewer.py.</p>",
                              "text/html; charset=utf-8")
        if self.path.startswith("/ics/"):
            rid = Path(unquote(self.path[5:])).name
            path = ICS_DIR / f"{rid}.ics"
            if path.exists():
                return self._send(200, path.read_bytes(), "text/calendar; charset=utf-8",
                                  {"Content-Disposition": f'attachment; filename="deadline-{rid}.ics"'})
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        try:
            if self.path.startswith("/api/process"):
                return self._process()
            if self.path == "/api/correct":
                return self._correct()
            self._json({"error": "not found"}, 404)
        except Exception as exc:  # show the real error in the UI instead of a hung spinner
            self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)

    def _process(self):
        lang = self.headers.get("X-Lang", "en")
        use_memory = self.headers.get("X-Memory", "1") == "1"
        sample = self.headers.get("X-Sample")
        if sample:
            path = SAMPLES_DIR / Path(sample).name
            if not path.exists():
                return self._json({"error": f"no sample {sample}"}, 404)
            return self._json(run_letter(path, lang, use_memory))

        name = unquote(self.headers.get("X-Filename", "upload.txt"))
        suffix = Path(name).suffix.lower()
        if suffix not in ALLOWED:
            return self._json({"error": f"unsupported file type {suffix}"}, 400)
        fd, tmp = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(self._body())
            return self._json(run_letter(tmp, lang, use_memory))
        finally:
            os.unlink(tmp)  # the original letter is never kept

    def _correct(self):
        req = json.loads(self._body() or b"{}")
        field = req.get("field")
        if field not in FIELDS:
            return self._json({"error": f"field must be one of {FIELDS}"}, 400)
        path = RESULTS_DIR / f"{Path(str(req.get('id'))).name}.json"
        if not path.exists():
            return self._json({"error": "unknown result id"}, 404)
        result = json.loads(path.read_text(encoding="utf-8"))
        apply_correction(result, field, req.get("value"), bool(req.get("consent")),
                         STATE["memory"])
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        self._json({"ok": True, "consent": bool(req.get("consent")),
                    "memory_size": STATE["memory"].count()})


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Behörden-Lotse</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root { --ink:#1d2433; --muted:#667085; --line:#e4e7ec; --bg:#f6f7f9; --accent:#2f5bea;
          --ok:#12805c; --warn:#b54708; --bad:#c01048; }
  * { box-sizing:border-box; }
  body { margin:0; font:1rem/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; color:var(--ink); background:var(--bg); }
  html.large-text { font-size:125%; }
  header { padding:20px 24px; background:#fff; border-bottom:1px solid var(--line); display:flex; align-items:center; gap:16px; flex-wrap:wrap; }
  header h1 { margin:0 auto 0 0; font-size:1.45rem; }
  .badge { font-size:.8125rem; color:var(--muted); }
  .badge b { color:var(--ink); } .offline { color:var(--bad) !important; font-weight:600; }
  main { max-width:980px; margin:24px auto; padding:0 24px; display:grid; grid-template-columns:minmax(0,320px) minmax(0,1fr); gap:24px; }
  .panel { background:#fff; border:1px solid var(--line); border-radius:12px; padding:20px; }
  .finder { grid-column:1/-1; }
  .finder h2 { font-size:1.35rem; letter-spacing:0; text-transform:none; color:var(--ink); }
  .finder label { font-size:1rem; color:var(--ink); }
  .finder p { max-width:60ch; }
  .finder form, .route-links { display:flex; gap:12px; flex-wrap:wrap; align-items:center; }
  .finder form label { flex-basis:100%; margin-bottom:0; }
  .finder form select { width:auto; min-width:min(100%, 220px); }
  .finder button, header button { width:auto; margin:0; }
  #route:not(:empty) { border-top:1px solid var(--line); margin-top:20px; padding-top:16px; }
  .route-links a { color:var(--accent); font-weight:600; }
  :focus-visible { outline:3px solid var(--accent); outline-offset:3px; }
  h2 { font-size:.9375rem; margin:0 0 12px; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); }
  label { display:block; font-size:.875rem; margin:12px 0 4px; color:var(--muted); }
  select, input[type=text], input[type=file] { width:100%; font:inherit; padding:8px; border:1px solid var(--line); border-radius:8px; background:#fff; }
  .drop { border:2px dashed var(--line); border-radius:10px; padding:20px; text-align:center; color:var(--muted); cursor:pointer; }
  .drop.hover { border-color:var(--accent); color:var(--accent); }
  button { font:inherit; padding:10px 16px; border:0; border-radius:8px; background:var(--accent); color:#fff; cursor:pointer; width:100%; margin-top:16px; }
  button.secondary { background:#fff; color:var(--accent); border:1px solid var(--accent); }
  button:disabled { opacity:.5; cursor:wait; }
  .row { display:flex; gap:8px; align-items:center; margin-top:10px; font-size:.875rem; }
  .or { text-align:center; color:var(--muted); font-size:.8125rem; margin:14px 0 0; }
  .field { display:grid; grid-template-columns:100px minmax(0,1fr) 120px; gap:12px; align-items:center; padding:12px 0; border-bottom:1px solid var(--line); }
  .field .k { color:var(--muted); font-size:.875rem; } .field .v { font-weight:600; overflow-wrap:anywhere; }
  .bar { height:8px; background:var(--line); border-radius:4px; overflow:hidden; }
  .bar i { display:block; height:100%; }
  .pct { font-size:.75rem; color:var(--muted); text-align:right; }
  .explain { margin-top:16px; padding:14px; background:#f0f4ff; border-radius:10px; }
  .ailabel { font-size:.75rem; color:var(--warn); margin-top:8px; }
  .meta { font-size:.8125rem; color:var(--muted); margin-top:14px; display:flex; flex-wrap:wrap; gap:16px; }
  .mem { margin-top:12px; font-size:.875rem; padding:10px 12px; border-radius:8px; background:#ecfdf3; color:var(--ok); }
  .mem.none { background:var(--bg); color:var(--muted); }
  .err { color:var(--bad); white-space:pre-wrap; }
  a.ics { display:inline-block; margin-top:14px; color:var(--accent); font-weight:600; }
  details { margin-top:16px; font-size:.8125rem; } pre { white-space:pre-wrap; background:var(--bg); padding:10px; border-radius:8px; max-height:220px; overflow:auto; }
  .empty { color:var(--muted); text-align:center; padding:60px 0; }
  .spinner { width:28px; height:28px; border:3px solid var(--line); border-top-color:var(--accent); border-radius:50%; animation:spin 1s linear infinite; margin:0 auto 12px; }
  @keyframes spin { to { transform:rotate(360deg); } }
  @media (max-width:680px) {
    main { grid-template-columns:minmax(0,1fr); padding:0 16px; }
    .field { grid-template-columns:1fr; gap:4px; }
  }
</style></head>
<body>
<header><h1>Behörden-Lotse</h1>
  <div class="badge" id="badge"></div>
  <button type="button" class="secondary" id="large-text" aria-pressed="false">Larger text</button>
  <a href="/dashboard" style="color:var(--accent);font-weight:600">Evaluation dashboard</a></header>
<main>
  <section class="panel finder" aria-labelledby="finder-title">
    <h2 id="finder-title">Find your registration office</h2>
    <p>Moving within Germany? Find the official route to register your new main residence. The pilot covers Berlin and Hamburg.</p>
    <form id="residence-form">
      <label for="municipality">New municipality</label>
      <select id="municipality" name="municipality" required>
        <option value="">Choose your municipality</option>
        <option>Berlin</option><option>Hamburg</option>
        <option value="other">Another municipality</option>
      </select>
      <button>Find official route</button>
    </form>
    <div id="route" aria-live="polite"></div>
  </section>
  <section class="panel">
    <h2>Understand an official letter</h2>
    <button type="button" class="drop secondary" id="drop">Choose or drop a photo, PDF or text file</button>
    <input type="file" id="file" accept=".txt,.pdf,.jpg,.jpeg,.png,.webp" hidden>
    <label class="or" for="sample">Or use a sample letter</label>
    <select id="sample"><option value="">choose a sample</option></select>
    <label for="lang">Explanation language</label>
    <select id="lang"><option value="en">Simple English</option><option value="de">Einfaches Deutsch</option></select>
    <div class="row"><input type="checkbox" id="mem" checked><label for="mem" style="margin:0">Learn from past corrections (memory)</label></div>
    <button id="go" disabled>Read letter</button>
  </section>
  <section class="panel" id="out"><div class="empty">The result card appears here.</div></section>
</main>
<script>
const $ = id => document.getElementById(id);
let file = null, current = null;

$('large-text').onclick = () => {
  const enabled = document.documentElement.classList.toggle('large-text');
  $('large-text').setAttribute('aria-pressed', String(enabled));
};

$('residence-form').onsubmit = async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector('button');
  const city = $('municipality');
  const output = $('route');
  const query = new URLSearchParams(new FormData(form));
  city.disabled = button.disabled = true;
  window.speechSynthesis?.cancel();
  output.textContent = 'Finding the official route…';
  try {
    const response = await fetch('/api/residence-route?' + query);
    const route = await response.json();
    if (!response.ok) throw new Error(route.error);
    if (route.status === 'outside_pilot') {
      output.innerHTML = `<p>${esc(route.message)}</p>
        <a href="${esc(route.service_finder_url)}">Open Servicesuche Bund</a>`;
      return;
    }

    output.innerHTML = `
      <h3>${esc(route.service)}</h3>
      <p><strong>${esc(route.municipality)}</strong> · ${esc(route.authority)}</p>
      <ul>${route.steps.map(step => `<li>${esc(step)}</li>`).join('')}</ul>
      <div class="route-links">
        <a href="${esc(route.online_url)}">Open official online registration</a>
        <a href="${esc(route.authority_url)}">Local office and appointments</a>
      </div>`;
    if ('speechSynthesis' in window && 'SpeechSynthesisUtterance' in window) {
      const read = document.createElement('button');
      read.type = 'button';
      read.className = 'secondary';
      read.textContent = 'Read steps aloud';
      read.onclick = () => {
        if (speechSynthesis.speaking || speechSynthesis.pending) {
          speechSynthesis.cancel();
          read.textContent = 'Read steps aloud';
          return;
        }
        const speech = new SpeechSynthesisUtterance(route.steps.join(' '));
        speech.lang = 'en-GB';
        speech.onend = speech.onerror = () => { read.textContent = 'Read steps aloud'; };
        read.textContent = 'Stop reading';
        speechSynthesis.speak(speech);
      };
      output.querySelector('.route-links').append(read);
    }
  } catch {
    output.textContent = 'Could not load the route. Please try again.';
  } finally {
    city.disabled = button.disabled = false;
  }
};

fetch('/api/info').then(r => r.json()).then(info => {
  info.samples.forEach(s => $('sample').add(new Option(s.replace('.txt',''), s)));
  badge(info);
});
function badge(info) {
  $('badge').innerHTML = (info.offline ? '<span class="offline">OFFLINE MODE (canned answers)</span> · ' : '')
    + 'harness <b>' + info.harness + '</b> · memory <b>' + info.memory_size + '</b> corrections';
}
function ready() { $('go').disabled = !(file || $('sample').value); }
$('drop').onclick = () => $('file').click();
$('file').onchange = e => pick(e.target.files[0]);
$('drop').ondragover = e => { e.preventDefault(); $('drop').classList.add('hover'); };
$('drop').ondragleave = () => $('drop').classList.remove('hover');
$('drop').ondrop = e => { e.preventDefault(); $('drop').classList.remove('hover'); pick(e.dataTransfer.files[0]); };
function pick(f) { if (!f) return; file = f; $('sample').value = ''; $('drop').textContent = f.name; ready(); }
$('sample').onchange = () => { if ($('sample').value) { file = null; $('file').value = ''; $('drop').textContent = 'Choose or drop a photo, PDF or text file'; } ready(); };

$('go').onclick = async () => {
  $('go').disabled = true;
  $('out').innerHTML = '<div class="empty"><div class="spinner"></div>Reading, masking personal data, extracting…</div>';
  const headers = {'X-Lang': $('lang').value, 'X-Memory': $('mem').checked ? '1' : '0'};
  let body = null;
  if (file) { headers['X-Filename'] = encodeURIComponent(file.name); body = file; }
  else headers['X-Sample'] = $('sample').value;
  try {
    const r = await fetch('/api/process', {method:'POST', headers, body});
    const res = await r.json();
    if (res.error) throw new Error(res.error);
    current = res; card(res);
    fetch('/api/info').then(r => r.json()).then(badge);
  } catch (e) {
    $('out').innerHTML = '<div class="err">' + esc(e.message) + '</div>';
  }
  ready();
};

function esc(s) { return String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
function color(c) { return c >= .8 ? 'var(--ok)' : c >= .5 ? 'var(--warn)' : 'var(--bad)'; }
function fmtDate(d) { if (!d) return 'No deadline'; const x = new Date(d + 'T00:00'); return x.toLocaleDateString('en-GB', {weekday:'short', day:'numeric', month:'long', year:'numeric'}); }

function card(res) {
  const p = res.prediction, c = res.confidence;
  const row = (k, label, v) => `<div class="field"><div class="k">${label}</div><div class="v">${esc(v)}</div>
     <div><div class="bar"><i style="width:${c[k]*100}%;background:${color(c[k])}"></i></div><div class="pct">${Math.round(c[k]*100)}% sure</div></div></div>`;
  const ex = res.examples_used || [];
  const mem = ex.length
    ? `<div class="mem">Used ${ex.length} similar past correction${ex.length>1?'s':''}: ` + ex.map(e => `${esc(e.letter_type)} / ${esc(e.field)} (similarity ${e.similarity})`).join(', ') + '</div>'
    : '<div class="mem none">No similar past corrections used.</div>';
  $('out').innerHTML = `<h2>2 · Result <span style="text-transform:none">· ${esc(res.letter_type)}</span></h2>
    ${row('sender','From',p.sender)}${row('deadline','Deadline',fmtDate(p.deadline))}${row('action','To do',p.action)}
    <div class="explain">${esc(res.explanation.text)}<div class="ailabel">⚠ ${esc(res.explanation.label)}</div></div>
    ${res.ics ? `<a class="ics" href="/ics/${res.id}">📅 Add deadline to calendar (.ics)</a>` : ''}
    ${mem}
    <div class="meta"><span>${res.seconds}s</span><span>${res.tokens} tokens</span><span>€${res.cost_eur.toFixed(4)}</span><span>harness ${esc(res.harness_version)}</span><span>id ${esc(res.id)}</span></div>
    <h2 style="margin-top:24px">3 · Something wrong? Correct it</h2>
    <label>Field</label><select id="cf"><option value="sender">From</option><option value="deadline" selected>Deadline (YYYY-MM-DD or none)</option><option value="action">To do</option></select>
    <label>Correct value</label><input type="text" id="cv" placeholder="e.g. 2027-01-15">
    <div class="row"><input type="checkbox" id="consent"><label for="consent" style="margin:0">I agree that this masked letter and my correction are stored to improve Behörden-Lotse.</label></div>
    <button class="secondary" id="fix">Save correction</button><div id="fixmsg" class="meta"></div>
    <details><summary>What the AI saw (personal data masked)</summary><pre>${esc(res.masked_text)}</pre></details>`;
  $('fix').onclick = correct;
}

async function correct() {
  const body = {id: current.id, field: $('cf').value, value: $('cv').value.trim(), consent: $('consent').checked};
  if (!body.value) { $('fixmsg').textContent = 'Enter the correct value first.'; return; }
  const r = await fetch('/api/correct', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});
  const res = await r.json();
  $('fixmsg').innerHTML = res.error ? '<span class="err">' + esc(res.error) + '</span>'
    : res.consent ? '✓ Stored in memory. Similar letters will now get this as an example.'
    : '✓ Marked as corrected. Nothing stored (no consent).';
  fetch('/api/info').then(r => r.json()).then(badge);
}
</script>
</body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--harness", default="v0")
    parser.add_argument("--offline", action="store_true",
                        help="no API calls; canned answers from the gold set (samples only)")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()

    STATE["harness"] = args.harness
    STATE["memory"] = Memory()
    if args.offline:
        import sys
        sys.path.insert(0, str(HERE / "tests"))
        from conftest import FakeLLM
        from sweep import load_gold
        STATE["llm"], STATE["offline"] = FakeLLM(load_gold()), True
    else:
        from llm import LLM
        STATE["llm"] = LLM()

    url = f"http://localhost:{args.port}"
    print(f"Behörden-Lotse demo on {url}  (harness {args.harness}"
          f"{', OFFLINE' if args.offline else ''})  Ctrl+C to stop")
    if not args.no_open:
        webbrowser.open(url)
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
