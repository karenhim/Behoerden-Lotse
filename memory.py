"""Correction memory: every consented user correction, searchable by similarity.

Stored in SQLite (data/lotse.db, the same file as the core). Similarity is TF-IDF over character
n-grams, which runs instantly on a laptop and is good enough to find "another
Finanzamt letter about missing receipts". To swap in real embeddings or
pgvector later, replace `_rank` and keep the public methods.

A correction remembers which letter it came from (source_id). The eval runner
excludes corrections from the letter being tested, so the learning gain is not
inflated by the memory simply handing back the answer.
"""
import sqlite3
import time

import bafoeg_holdout
import db


class Memory:
    """Shares the core's connection (and file) or opens its own via db.connect."""

    def __init__(self, path_or_conn=None):
        if isinstance(path_or_conn, sqlite3.Connection):
            self.db, self._owns = path_or_conn, False
        else:
            self.db, self._owns = db.connect(path_or_conn), True

    def add(self, *, source_id, letter_type, masked_text, field, wrong, right,
            letter_id=None, origin="user"):
        """Store one correction; False (nothing written) for a reserved test letter (T-02-15)."""
        if bafoeg_holdout.is_holdout(masked_text):
            return False
        self.db.execute(
            "INSERT INTO corrections (source_id, letter_type, masked_text, field, wrong, right,"
            " created_at, origin, letter_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(source_id, field) DO UPDATE SET wrong=excluded.wrong,"
            " right=excluded.right",
            (source_id, letter_type, masked_text, field,
             None if wrong is None else str(wrong), None if right is None else str(right),
             time.strftime("%Y-%m-%dT%H:%M:%S"), origin, letter_id))
        return True

    def close(self):
        if self._owns:
            self.db.close()

    def all(self):
        """Every correction that may be retrieved: rows of a reserved test letter that were stored
        before the filter existed stay in the file but are never handed out (search, reflection)."""
        return [dict(r) for r in self.db.execute("SELECT * FROM corrections ORDER BY id")
                if not bafoeg_holdout.is_holdout(r["masked_text"])]

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM corrections").fetchone()[0]

    def search(self, text, k=3, exclude_source=None):
        """The k stored corrections whose letter is most similar to `text`."""
        rows = [r for r in self.all() if exclude_source is None or r["source_id"] != exclude_source]
        if not rows or k <= 0:
            return []
        scores = _rank(text, [r["masked_text"] for r in rows])
        ranked = sorted(zip(scores, range(len(rows))), key=lambda p: -p[0])
        return [dict(rows[i], similarity=round(float(s), 3)) for s, i in ranked[:k] if s > 0]


def _rank(query, documents):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
    matrix = vectorizer.fit_transform(documents + [query])
    return cosine_similarity(matrix[-1], matrix[:-1])[0]
