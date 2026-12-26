"""Startet die echte App (`python app.py --offline ...`) in einem Prozess mit Netzsperre.

    python tests/offline_runner.py --offline --no-open --port 8791 --db <Datei>

Die Sperre (`netguard`) wird vor dem Import der App eingerichtet und schreibt jeden gesperrten
Versuch in die Datei aus `LOTSE_NETGUARD_LOG`. Danach läuft `app.py` unverändert als Hauptprogramm.
"""
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from netguard import NetGuard  # noqa: E402

NetGuard(log_path=os.environ.get("LOTSE_NETGUARD_LOG")).install()

probe = os.environ.get("LOTSE_NETGUARD_PROBE")  # "host:port": prove the guard, do not start the app
if probe:
    import socket

    from netguard import NetworkBlocked

    host, port = probe.rsplit(":", 1)
    try:
        socket.create_connection((host, int(port)), timeout=1)
    except NetworkBlocked:
        raise SystemExit(0)
    raise SystemExit("Der Versuch wurde nicht gesperrt.")

sys.argv = [str(ROOT / "app.py"), *sys.argv[1:]]
runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
