# Berliner BAföG-Testbriefe

Version 1 enthält neun erfundene Briefe aus sechs Vorgängen. Für einen Brief gibt es zusätzlich eine zweite Transkription. Damit umfasst die Auswertung zehn Texte. Alle Texte enthalten ausschließlich synthetische Angaben.

| Teil | Vorgänge | Texte |
|---|---|---:|
| Entwicklung | DEMO-27-A, DEMO-27-B, BE-C, BE-D | 6 |
| Zurückgehaltener Test | BE-E, BE-F | 4 |

Die vier öffentlich bekannten Teambriefe aus `testfaelle/bafoeg/` gehören zur Entwicklung. Die Testvorgänge sind für die spätere Auswertung reserviert. Folgebriefe und Transkriptionen bleiben beim selben Vorgang. Eine Transkription zählt bei Aussagen zur Stichprobengröße zum selben Brief.

In `letters.jsonl` bezeichnet `gold.date` das Briefdatum. Die Aufgaben und ihre Belegstellen gelten für den jeweiligen Einzelbrief. `deadline: null` bedeutet, dass der Brief selbst kein konkretes Abgabedatum nennt. Bei einem Verweis auf einen früheren Brief enthält `deadline_reference` das Zitat. Eine leere Aufgabenliste bedeutet, dass der Brief keine Handlung verlangt. Der Bestand umfasst auch ein Zahlungsdatum, das keine persönliche Frist auslöst.

`split.json` fixiert je Text ID, Vorgang, Teilmenge und drei SHA-256-Prüfsummen über UTF-8. Die Textprüfsumme gilt für den ungekürzten JSON-Textwert. Der Fingerabdruck verwendet NFC und verbindet durch Leerraum getrennte Wörter mit je einem Leerzeichen. Die Labelprüfsumme erfasst das vollständige Objekt `gold` mit sortierten Schlüsseln, unmaskiertem Unicode und kompakten JSON-Trennzeichen. Produktionscode darf für den Abgleich ausschließlich das Manifest lesen.

Der kleine Bestand dient der Funktionsprüfung. Für belastbarere Auswertungen ist ein Ausbau auf 40–60 Briefe mit mindestens drei Briefen je Typ sowie weiteren Negativbeispielen vorgesehen. Die allgemeine Baseline liegt weiterhin in `gold/letters.jsonl`.
