-- Schema 001: Briefe mit Einwilligungen, Korrekturgedächtnis, Kostenprotokoll.
-- Läuft in der Transaktion von db.migrate; kein eigenes BEGIN/COMMIT.

CREATE TABLE letter (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    harness_version TEXT NOT NULL,
    consent_send INTEGER NOT NULL CHECK (consent_send = 1),
    consent_store INTEGER NOT NULL CHECK (consent_store IN (0,1)),
    consent_learn INTEGER NOT NULL CHECK (consent_learn IN (0,1)),
    consent_at TEXT NOT NULL,
    letter_type TEXT,
    masked_text TEXT,
    pred_json TEXT,
    conf_json TEXT,
    explanation_text TEXT,
    explanation_label TEXT,
    examples_json TEXT,
    over_token_cap INTEGER,
    tokens INTEGER,
    cost_eur REAL,
    seconds REAL,
    corrected_at TEXT,
    CHECK (consent_learn = 0 OR consent_store = 1),
    CHECK (consent_store = 1 OR (letter_type IS NULL AND masked_text IS NULL
        AND pred_json IS NULL AND conf_json IS NULL AND explanation_text IS NULL
        AND examples_json IS NULL))
) STRICT;

CREATE INDEX ix_letter_created ON letter(created_at);

CREATE TABLE corrections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id TEXT,
    letter_type TEXT,
    masked_text TEXT NOT NULL,
    field TEXT NOT NULL,
    wrong TEXT,
    right TEXT,
    created_at TEXT NOT NULL,
    origin TEXT NOT NULL DEFAULT 'user' CHECK (origin IN ('user','legacy')),
    letter_id TEXT REFERENCES letter(id) ON DELETE CASCADE
) STRICT;

CREATE UNIQUE INDEX ux_corrections_source_field ON corrections(source_id, field);

CREATE TRIGGER trg_corrections_need_consent
BEFORE INSERT ON corrections
WHEN NEW.letter_id IS NOT NULL
    AND (SELECT consent_learn FROM letter WHERE id = NEW.letter_id) IS NOT 1
BEGIN
    SELECT RAISE(ABORT, 'learning consent missing');
END;

-- Kostenprotokoll (D-24): nur Zahlen, kein Brieftext, kein Bezug auf einen Brief.
CREATE TABLE usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    purpose TEXT NOT NULL,
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    cost_eur REAL NOT NULL
) STRICT;

CREATE INDEX ix_usage_ts ON usage(ts);
