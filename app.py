"""Behörden-Lotse: lokale Web-App über dem gemeinsamen Kern (core.py).

    python app.py                       # http://127.0.0.1:8000
    python app.py --port 8080
    python app.py --offline             # kein Netz, kein Schlüssel: gespeicherte Antworten für die Demobriefe
    python app.py --db data/test.db     # andere Datenbankdatei

Nur Standardbibliothek, jinja2 und core. Einfädig mit Absicht: eine Person, eine
SQLite-Verbindung. Der hochgeladene Brief wird in eine Temp-Datei geschrieben, verarbeitet
und sofort gelöscht; das Original wird nie behalten. Der Server bindet nur an 127.0.0.1.
"""
import argparse
import json
import os
import re
import tempfile
import traceback
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from jinja2 import Environment, FileSystemLoader, select_autoescape

import core
import offline_replay

HERE = Path(__file__).parent
TEMPLATES = HERE / "web" / "templates"
STATIC = HERE / "web" / "static"
STATIC_TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}
SAMPLES_DIR = HERE / "gold" / "samples"  # online: Beispielbriefe für das echte Modell
MAX_CORRECTION_BYTES = 10_000
MAX_REVIEW_BYTES = 50_000  # review and confirm requests carry text fields only
ALLOWED = {".txt", ".pdf", ".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
LETTER_ID = re.compile(r"^[0-9a-f]{10}$")
BASELINE_PATH = HERE / "dashboard" / "index.html"  # written by viewer.py, git-ignored
# The baseline page needs inline style and script; `sandbox` gives it a foreign origin, so it
# cannot send requests with the X-Lotse header to this server (T-01-26).
BASELINE_CSP = ("sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; "
                "style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'")
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}

ENV = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]),
                  trim_blocks=True, lstrip_blocks=True)
STATE = {"lotse": None, "offline": False}
_GERMAN_MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
                  "September", "Oktober", "November", "Dezember"]


def german_date(value):
    """'2027-04-29' -> '29. April 2027'; anything else is shown as it is."""
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError):
        return value
    return f"{day.day}. {_GERMAN_MONTHS[day.month - 1]} {day.year}"


ENV.filters["de_date"] = german_date


def render(name, **ctx):
    return ENV.get_template(name).render(**ctx)


def samples_dir():
    """Offline only the registered demonstration letters are offered, never other files."""
    return offline_replay.DEMO_DIR if STATE["offline"] else SAMPLES_DIR


def configure(offline=False, db=None, harness="v0", responses=None):
    """Open the core with the model adapter of the chosen mode and return it.

    Offline uses the replay adapter with stored answers; the online adapter is neither created
    nor imported there. Online goes only through the established direct Claude adapter."""
    if offline:
        llm = offline_replay.ReplayLLM(responses)
    else:
        from llm import LLM
        llm = LLM()
    STATE["offline"] = bool(offline)
    STATE["lotse"] = core.Lotse.open(db, llm, harness)
    return STATE["lotse"]


class Handler(BaseHTTPRequestHandler):
    _response_started = False  # set once _send has begun; a second answer would corrupt it

    def log_message(self, fmt, *args):
        print("  " + fmt % args)

    def _send(self, status, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self._response_started = True
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        headers = dict(SECURITY_HEADERS)
        for k, v in (extra or {}).items():  # an extra header replaces a default of the same name
            for name in [n for n in headers if n.lower() == k.lower()]:
                del headers[name]
            headers[k] = v
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, status=200):
        self._send(status, json.dumps(obj, ensure_ascii=False))

    def _html(self, html, status=200):
        self._send(status, html, "text/html; charset=utf-8")

    def _guard(self, is_post):
        """Refuse foreign pages and hosts before anything else happens (D-22).

        Host check against DNS rebinding, Origin check against foreign pages, and for POST the
        own header X-Lotse (a foreign page would need a CORS preflight, which is never answered).
        Returns True when the request may continue; otherwise 403 was already sent.
        """
        port = self.server.server_address[1]
        names = ("127.0.0.1", "localhost")
        hosts = {name + suffix for name in names for suffix in ("", f":{port}")}
        if self.headers.get("Host", "").lower() not in hosts:
            self._json({"error": "Zugriff nur über 127.0.0.1 oder localhost."}, 403)
            return False
        origin = self.headers.get("Origin")
        if origin is not None and origin.lower() not in {f"http://{n}:{port}" for n in names}:
            self._json({"error": "Zugriff nur über 127.0.0.1 oder localhost."}, 403)
            return False
        if is_post and self.headers.get("X-Lotse") != "1":
            self._json({"error": "Anfrage ohne Lotse-Kennung abgelehnt."}, 403)
            return False
        return True

    def _body(self, limit=None):
        """The request body, or None after answering 411/400/413 (body not read in those cases)."""
        upload = limit is None  # an upload (letter file) or a small JSON request
        limit = MAX_UPLOAD_BYTES if upload else limit
        raw = self.headers.get("Content-Length")
        if raw is None:
            self._json({"error": "Content-Length fehlt."}, 411)
            return None
        try:
            length = int(raw)
        except ValueError:
            length = -1
        if length < 0:
            self._json({"error": "Content-Length ist keine gültige Zahl."}, 400)
            return None
        if length > limit:
            too_big = "Datei zu groß (höchstens 15 MB)." if upload else "Anfrage zu groß."
            self._json({"error": too_big}, 413)
            return None
        if length == 0:
            self._json({"error": "Leere Datei: bitte einen Brief auswählen."
                        if upload else "Leere Anfrage."}, 400)
            return None
        return self.rfile.read(length)

    def do_GET(self):
        if not self._guard(is_post=False):
            return
        self._response_started = False
        try:
            self._page()
        except Exception:  # every GET is a page, a file or a download: answer with a German page
            traceback.print_exc()  # first, so the entry is there even if sending fails too
            if self._response_started:  # e.g. the browser closed the connection while we sent
                self.close_connection = True
                return
            self._html(render("error.html"), 500)

    def _page(self):
        """The GET routes. They only read; an unexpected error is handled by do_GET."""
        path = unquote(urlsplit(self.path).path)
        if path == "/":
            samples = sorted(p.stem for p in samples_dir().glob("*.txt"))
            return self._html(render("upload.html", samples=samples, active="upload",
                                     target=self._upload_target()))
        if path == "/uebersicht":
            return self._html(render("overview.html", view=STATE["lotse"].case_overview(),
                                     active="overview"))
        if path.startswith("/pruefung/"):
            return self._review_page(path[len("/pruefung/"):])
        if path == "/lernen":
            return self._html(render("learn.html", dashboard=STATE["lotse"].dashboard(),
                                     baseline_available=BASELINE_PATH.is_file(), active="learn"))
        if path == "/baseline":
            return self._baseline()
        if path.startswith("/ics/"):
            return self._ics(path[len("/ics/"):])
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        self._json({"error": "Nicht gefunden"}, 404)

    def _upload_target(self):
        """The application a letter is added to by the targeted action, only if it exists.

        Both values come from the address line, so they are checked here: an unknown
        application or a malformed date is ignored and the page behaves like a plain upload."""
        query = parse_qs(urlsplit(self.path).query)
        brief = STATE["lotse"].application_brief(query.get("antrag", [""])[0])
        if brief is None:
            return None
        reference = query.get("verweis", [""])[0]
        try:
            date.fromisoformat(reference)
        except ValueError:
            reference = None
        if reference is not None and not re.match(r"^\d{4}-\d{2}-\d{2}$", reference):
            reference = None
        return {**brief, "reference": reference}

    def _review_page(self, letter_id):
        """The review of a stored letter outside the upload flow (old stock, open drafts)."""
        if not LETTER_ID.match(letter_id):
            return self._json({"error": "Nicht gefunden"}, 404)
        try:
            state = STATE["lotse"].review_state(letter_id)
        except core.NotFound:
            state = None
        if state is None:
            return self._json({"error": "Nicht gefunden"}, 404)
        return self._html(render("review.html", review=state, id=letter_id, active="overview"))

    def _baseline(self):
        """The locally built baseline page, read on every request; sandboxed by its own CSP."""
        try:
            data = BASELINE_PATH.read_bytes()
        except OSError:  # not built yet
            return self._json({"error": "Nicht gefunden"}, 404)
        self._send(200, data, "text/html; charset=utf-8", {"Content-Security-Policy": BASELINE_CSP})

    def _ics(self, rest):
        """Calendar file of one confirmed deadline: /ics/<letter>/<deadline>, or the old
        /ics/<letter> for a card with exactly one such deadline (D-18, T-02-12)."""
        parts = rest.split("/")
        if not 1 <= len(parts) <= 2 or not all(LETTER_ID.match(p) for p in parts):
            return self._json({"error": "Nicht gefunden"}, 404)
        letter_id, deadline_id = parts[0], parts[1] if len(parts) == 2 else None
        try:
            found = STATE["lotse"].ics_for(letter_id, deadline_id)
        except core.NotFound:
            found = None
        if not found:
            return self._json({"error": "Nicht gefunden"}, 404)
        name = f"frist-{letter_id}" + (f"-{deadline_id}" if deadline_id else "")
        self._send(200, found, "text/calendar; charset=utf-8",
                   {"Content-Disposition": f'attachment; filename="{name}.ics"'})

    def _static(self, rel):
        """Serve a file from web/static: only inside STATIC and only for known suffixes.

        Absolute, UNC and drive paths as well as `.`/`..` segments are rejected before any
        file system access (CR-01); the is_relative_to check stays as a second line.
        """
        rel = rel.replace("\\", "/")  # a backslash is a separator on Windows
        parts = [p for p in rel.split("/") if p]
        # Empty path, UNC (//host/share), drive root (/x.css), drive or stream (C:, x:y),
        # or a dot segment: refuse without touching the file system or the network (CR-01).
        if (not parts or rel.startswith("/") or ":" in rel
                or any(p in (".", "..") for p in parts)):
            return self._json({"error": "Nicht gefunden"}, 404)
        try:
            target = (STATIC / Path(*parts)).resolve()
            inside = target.is_relative_to(STATIC.resolve())
            ctype = STATIC_TYPES.get(target.suffix.lower())
            if not (inside and ctype and target.is_file()):
                return self._json({"error": "Nicht gefunden"}, 404)
            data = target.read_bytes()
        except (OSError, ValueError):  # e.g. NUL byte or invalid name in the path
            return self._json({"error": "Nicht gefunden"}, 404)
        self._send(200, data, ctype, {"Cache-Control": "no-cache"})

    def do_POST(self):
        if not self._guard(is_post=True):
            return
        try:
            path = urlsplit(self.path).path
            if path == "/api/letters":
                return self._create_letter()
            parts = path.strip("/").split("/")
            if len(parts) == 4 and parts[:2] == ["api", "letters"] and parts[3] == "korrektur":
                return self._correct_letter(parts[2])
            if len(parts) == 4 and parts[:2] == ["api", "letters"] and parts[3] in ("review",
                                                                                     "confirm"):
                return self._review(parts[2], confirm=parts[3] == "confirm")
            self._json({"error": "Nicht gefunden"}, 404)
        except core.NotFound as exc:
            self._json({"error": exc.message or "Nicht gefunden"}, 404)
        except offline_replay.OfflineAnswerMissing as exc:  # unknown input: never an online call
            self._json({"error": str(exc)}, 400)
        except core.ConflictError as exc:
            self._conflict(exc)
        except core.CoreError as exc:
            self._json({"error": exc.message or str(exc), "area": exc.area}, 400)
        except Exception as exc:  # show the real error instead of a hung spinner
            self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)

    def _create_letter(self):
        """Fixed order, each step answers at once without reading the body (D-22, DATA-03):
        consent (400), file type (400), body length (411/400/413), then temp file and model.
        """
        query = parse_qs(urlsplit(self.path).query)

        def flag(name):  # consent only counts for exactly "1"
            return query.get(name, [""])[0] == "1"

        lang = "en" if query.get("lang", [""])[0] == "en" else "de"
        consent = core.normalize_consent(send=flag("send"), store=flag("store"),
                                         learn=flag("learn"))
        context = None  # the targeted "add letter" action; the core checks application and date
        if query.get("application", [""])[0]:
            context = {"application_id": query["application"][0],
                       "expected_date": query.get("reference", [None])[0] or None}

        sample = self.headers.get("X-Sample")
        if sample is not None:  # a bundled sample letter: no body, no temp file
            path = samples_dir() / Path(unquote(sample)).name
            try:
                found = path.suffix == ".txt" and path.is_file()
            except (OSError, ValueError):
                found = False
            if not found:
                return self._json({"error": "Beispielbrief nicht gefunden."}, 404)
            result = STATE["lotse"].start_letter(path, **consent, lang=lang, context=context)
            return self._html(render("_result.html", **result))

        name = unquote(self.headers.get("X-Filename", "upload.txt"))
        suffix = Path(name).suffix.lower()
        if suffix not in ALLOWED:
            return self._json({"error": f"Dateityp nicht unterstützt: {suffix}"}, 400)
        data = self._body()
        if data is None:
            return
        fd, tmp = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            result = STATE["lotse"].start_letter(tmp, **consent, lang=lang, context=context)
        finally:
            os.unlink(tmp)  # the original letter is never kept
        self._html(render("_result.html", **result))

    def _conflict(self, exc):
        """409 with the message and the current review state, rendered for the browser."""
        state = exc.state
        if state and state["status"] == "confirmed":
            scope, html = "result", render("_confirmed.html", card=state["card"])
        elif state:
            scope, html = "form", render("_review_form.html", id=state["letter_id"], review=state,
                                         message=exc.message)
        else:
            scope, html = None, None
        self._json({"error": exc.message, "scope": scope, "html": html, "area": exc.area}, 409)

    def _review(self, letter_id, confirm):
        """Take over an edited draft (/review) or confirm all end values together (/confirm).

        The browser sends only the draft ID, the version and the end values. Original, consents
        and everything else come from the stored draft in the core (T-02-06). Guard, X-Lotse and
        body limit have already been applied by do_POST.
        """
        if not LETTER_ID.match(letter_id):
            return self._json({"error": "Nicht gefunden"}, 404)
        raw = self._body(limit=MAX_REVIEW_BYTES)
        if raw is None:
            return
        try:
            payload = json.loads(raw)
            if set(payload) != {"draft_id", "version", "end_values"}:
                raise ValueError("fields")
            draft_id, version = payload["draft_id"], payload["version"]
            if draft_id is not None and not (isinstance(draft_id, str)
                                             and LETTER_ID.match(draft_id)):
                raise ValueError("draft_id")
            if isinstance(version, bool) or not isinstance(version, int):
                raise ValueError("version")
            if not isinstance(payload["end_values"], dict):
                raise ValueError("end_values")
        except (ValueError, TypeError):
            return self._json({"error": "Ungültige Anfrage."}, 400)
        lotse = STATE["lotse"]
        if confirm:
            card = lotse.confirm_letter(letter_id, payload["end_values"], version, draft_id)
            return self._html(render("_confirmed.html", card=card))
        state = lotse.review_letter(letter_id, payload["end_values"], version, draft_id)
        # The goal area is rendered again: after an authority change it offers only applications
        # of the chosen authority, while the other areas stay as the browser shows them.
        self._json({"ok": True, "version": state["version"], "touched": state["touched"],
                    "goal_html": render("_goal_area.html", review=state)})

    def _correct_letter(self, letter_id):
        if not LETTER_ID.match(letter_id):
            return self._json({"error": "Nicht gefunden"}, 404)
        if STATE["lotse"].has_review_draft(letter_id):  # no confirmation or early learning (D-11)
            return self._json({"error": "Dieser Brief wird über die Prüfung der Zusammenfassung "
                               "korrigiert und bestätigt. Die Einzelkorrektur gilt hier nicht."},
                              409)
        raw = self._body(limit=MAX_CORRECTION_BYTES)
        if raw is None:
            return
        try:
            payload = json.loads(raw)
            field, value = payload["field"], payload["value"]
        except (ValueError, KeyError, TypeError):
            return self._json({"error": "Ungültige Anfrage."}, 400)
        if not isinstance(field, str) or not isinstance(value, str):
            return self._json({"error": "Ungültige Anfrage."}, 400)
        result = STATE["lotse"].correct_letter(letter_id, field, value)
        if not result["saved"]:
            return self._json({"error": result["message"]}, 409)
        self._json({"ok": True, "message": "Gespeichert im Korrektur-Gedächtnis.",
                    "right": result["right"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--harness", default="v0")
    parser.add_argument("--offline", action="store_true",
                        help="kein Netz und kein API-Schlüssel; gespeicherte Antworten nur für die "
                             "mitgelieferten Demobriefe")
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--db", default=None, help="Datenbankdatei (Standard: data/lotse.db)")
    args = parser.parse_args()

    configure(offline=args.offline, db=args.db, harness=args.harness)

    url = f"http://127.0.0.1:{args.port}"
    print(f"Behörden-Lotse läuft auf {url}  (Harness {args.harness}"
          f"{', OFFLINE' if args.offline else ''})  Strg+C beendet")
    if not args.no_open:
        webbrowser.open(url)
    try:
        HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        STATE["lotse"].close()


if __name__ == "__main__":
    main()
