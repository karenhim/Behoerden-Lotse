-- Schema 002: Prüfentwürfe, Anträge und bestätigte Karten (Phase 2, Plan 02-04).
-- Rein additiv: keine Zeile aus Schema 001 wird verändert. Läuft in der Transaktion von
-- db.migrate; kein eigenes BEGIN/COMMIT. Bestandsbriefe bekommen hier keinen Entwurf und keine
-- Karte: Briefe ohne Karte gelten als ungeprüft, bestehende Lernkorrekturen bestätigen keine
-- Karte. Fotos oder Originaldateien werden nie kopiert; alle Texte sind geschwärzt.
-- Rückweg nach der ersten echten Bestätigung: nur über die Sicherung (SQLite-Backup) von
-- vorher, weil Schema 001 Anträge, Karten und Belege nicht darstellen kann.

-- Prüfentwurf zu einem gespeicherten Brief: unveränderte Originalanalyse (KI-Vorschlag),
-- quittierte Bearbeitungen pro Bereich und Version für konkurrierende Abschlüsse.
CREATE TABLE review_draft (
    id TEXT PRIMARY KEY,
    letter_id TEXT NOT NULL UNIQUE REFERENCES letter(id) ON DELETE CASCADE,
    origin TEXT NOT NULL DEFAULT 'upload' CHECK (origin IN ('upload','legacy')),
    original_json TEXT NOT NULL,
    edits_json TEXT NOT NULL DEFAULT '{}',
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','confirmed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
) STRICT;

CREATE TRIGGER trg_draft_need_store
BEFORE INSERT ON review_draft
WHEN (SELECT consent_store FROM letter WHERE id = NEW.letter_id) IS NOT 1
BEGIN
    SELECT RAISE(ABORT, 'storing consent missing');
END;

CREATE TRIGGER trg_draft_original_immutable
BEFORE UPDATE OF original_json ON review_draft
WHEN NEW.original_json IS NOT OLD.original_json
BEGIN
    SELECT RAISE(ABORT, 'original analysis is immutable');
END;

-- Antrag einer Behörde. Name und Behörde sind zusätzlich normalisiert abgelegt
-- (Unicode NFKC, Groß-/Kleinschreibung, Leerzeichen); darüber läuft die Eindeutigkeit.
CREATE TABLE application (
    id TEXT PRIMARY KEY,
    authority TEXT NOT NULL,
    authority_key TEXT NOT NULL,
    name TEXT NOT NULL,
    name_key TEXT NOT NULL,
    goal TEXT NOT NULL,
    created_at TEXT NOT NULL,
    CHECK (authority_key <> '' AND name_key <> '')
) STRICT;

CREATE UNIQUE INDEX ux_application_name ON application(authority_key, name_key);

-- Bestätigte Karte: genau eine je Entwurf und je Brief.
CREATE TABLE confirmed_card (
    id TEXT PRIMARY KEY,
    draft_id TEXT NOT NULL UNIQUE REFERENCES review_draft(id),
    letter_id TEXT NOT NULL UNIQUE REFERENCES letter(id) ON DELETE CASCADE,
    application_id TEXT NOT NULL REFERENCES application(id),
    authority TEXT NOT NULL,
    sender TEXT NOT NULL,
    goal TEXT NOT NULL,
    letter_date TEXT,
    confirmed_version INTEGER NOT NULL,
    end_values_json TEXT NOT NULL,
    confirmed_at TEXT NOT NULL
) STRICT;

CREATE INDEX ix_card_application ON confirmed_card(application_id);

CREATE TABLE card_task (
    id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES confirmed_card(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    action TEXT NOT NULL,
    deadline TEXT,
    deadline_basis TEXT NOT NULL CHECK (deadline_basis IN ('evidence','unevidenced','none')),
    receipt_status TEXT NOT NULL DEFAULT 'open' CHECK (receipt_status IN ('open','received')),
    UNIQUE (card_id, position),
    CHECK ((deadline IS NULL) = (deadline_basis = 'none'))
) STRICT;

-- Datierter Belegbezug: Rolle, Quellbrief, Briefdatum und Textspanne im geschwärzten Brief.
CREATE TABLE card_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id TEXT NOT NULL REFERENCES confirmed_card(id) ON DELETE CASCADE,
    task_id TEXT REFERENCES card_task(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('sender','goal','action','deadline','letter_date')),
    source_letter_id TEXT NOT NULL REFERENCES letter(id) ON DELETE CASCADE,
    letter_date TEXT,
    span_start INTEGER NOT NULL CHECK (span_start >= 0),
    span_stop INTEGER NOT NULL,
    quote TEXT NOT NULL,
    value_matches INTEGER NOT NULL DEFAULT 1 CHECK (value_matches IN (0,1)),
    CHECK (span_stop > span_start)
) STRICT;

CREATE INDEX ix_evidence_card ON card_evidence(card_id);

-- Lernereignis je Abschluss und Prüfpunkt. In Plan 02-04 wird nur das Schema bereitgestellt;
-- das Produkt schreibt erstmals in Plan 02-07. Die Lernfreigabe prüft die Datenbank selbst.
CREATE TABLE learning_event (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    letter_id TEXT NOT NULL REFERENCES letter(id) ON DELETE CASCADE,
    card_id TEXT NOT NULL REFERENCES confirmed_card(id) ON DELETE CASCADE,
    checkpoint TEXT NOT NULL CHECK (checkpoint IN ('summary','authority','goal')),
    event_type TEXT NOT NULL
        CHECK (event_type IN ('confirmed_unchanged','confirmed_after_edit','corrected')),
    original_masked TEXT NOT NULL,
    final_masked TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (card_id, checkpoint)
) STRICT;

CREATE TRIGGER trg_learning_event_need_consent
BEFORE INSERT ON learning_event
WHEN (SELECT consent_learn FROM letter WHERE id = NEW.letter_id) IS NOT 1
BEGIN
    SELECT RAISE(ABORT, 'learning consent missing');
END;

CREATE TRIGGER trg_learning_event_card_matches_letter
BEFORE INSERT ON learning_event
WHEN (SELECT letter_id FROM confirmed_card WHERE id = NEW.card_id) IS NOT NEW.letter_id
BEGIN
    SELECT RAISE(ABORT, 'card does not belong to letter');
END;
