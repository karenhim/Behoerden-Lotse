"""Eine Angabe eines gespeicherten Briefs korrigieren, damit der Lotse daraus lernt.

    python correct.py <brief_id> --field deadline --value 2027-01-15
    python correct.py <brief_id> --field action --value "Immatrikulationsbescheinigung senden"
    python correct.py <brief_id> --field deadline --value none      # Brief hat keine Frist

Die Einwilligung zum Lernen wurde beim Hochladen pro Brief gespeichert (nicht hier).
Ohne diese Einwilligung wird nichts gespeichert. Mit ihr landet die geschwärzte
Korrektur im Korrektur-Gedächtnis (data/lotse.db); das Gold-Set bleibt unverändert.
"""
import argparse

import core
from extractor import FIELDS


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("letter_id", help="Brief-ID aus dem Ergebnis")
    parser.add_argument("--field", required=True, choices=FIELDS)
    parser.add_argument("--value", required=True, help="der richtige Wert ('none' = keine Frist)")
    parser.add_argument("--db", default=None, help="Pfad zur Datenbank (Standard: data/lotse.db)")
    args = parser.parse_args(argv)

    lotse = core.Lotse.open(args.db)
    try:
        out = lotse.correct_letter(args.letter_id, args.field, args.value)
    except (core.ConsentError, core.NotFound, core.CoreError) as err:
        print(err.message)
        raise SystemExit(1)
    finally:
        lotse.close()
    if not out["saved"]:
        print(out["message"])
        raise SystemExit(1)
    print(f"Gespeichert im Korrektur-Gedächtnis: {out['field']} = {out['right']}")


if __name__ == "__main__":
    main()
