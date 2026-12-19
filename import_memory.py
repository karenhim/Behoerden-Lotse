"""Einmaliger Import des Altbestands aus data/memory.db nach data/lotse.db.

Die Korrekturen werden als Altbestand markiert, bleiben Beispiele im Korrektur-Gedächtnis
und erscheinen nicht in der Behördenübersicht. Ein zweiter Lauf ändert nichts.

    python import_memory.py --dry-run     # nur zählen, nichts schreiben
    python import_memory.py               # importieren
    python import_memory.py --source alt/memory.db --target data/lotse.db
"""
import argparse
import json

import core
from config import DATA_DIR


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", default=DATA_DIR / "memory.db",
                        help="alte Datenbank (wird nur gelesen)")
    parser.add_argument("--target", default=None, help="neue Datenbank (Standard: data/lotse.db)")
    parser.add_argument("--dry-run", action="store_true", help="zählen, ohne zu schreiben")
    args = parser.parse_args(argv)

    lotse = core.Lotse.open(args.target)
    try:
        result = lotse.import_legacy(args.source, dry_run=args.dry_run)
    except core.NotFound as exc:
        raise SystemExit(exc.message)
    finally:
        lotse.close()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
