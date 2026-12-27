"""Local advisory receipt persistence; external anchors remain mandatory."""
import sqlite3
from contextlib import closing

from CORE.receipt_verification import MAX_RECEIPT_BYTES, verify_receipt


class EvidenceStore:
    """SQLite reference store for an owner-controlled local directory.

    The database is not a trust anchor. This API does not authenticate the
    filesystem, provide encryption, or certify production durability.
    """

    def __init__(self, path):
        self.path = str(path)
        if not self.path or self.path == ":memory:":
            raise ValueError("persistent database path required")
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS receipts (
                digest TEXT PRIMARY KEY NOT NULL,
                root TEXT NOT NULL,
                body BLOB NOT NULL CHECK(length(body) BETWEEN 1 AND 32768)
            )""")

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA synchronous=FULL")
        return db

    def put(self, raw, trusted_digest, trusted_root):
        """Validate before insertion; valid duplicate receipts are idempotent."""
        verify_receipt(raw, trusted_digest, trusted_root)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prior = self._read(db, trusted_digest)
            if prior is not None:
                root, body = prior
                if root != trusted_root:
                    raise ValueError("stored root mismatch")
                verify_receipt(body, trusted_digest, trusted_root)
                return "ALREADY_PRESENT"
            db.execute("INSERT INTO receipts VALUES (?, ?, ?)",
                       (trusted_digest, trusted_root, raw))
        return "STORED"

    @staticmethod
    def _read(db, digest):
        row = db.execute("SELECT root, length(body), CASE WHEN length(body) <= ? THEN body END "
                         "FROM receipts WHERE digest=?", (MAX_RECEIPT_BYTES, digest)).fetchone()
        if row is None:
            return None
        root, size, body = row
        if type(size) is not int or not 1 <= size <= MAX_RECEIPT_BYTES or type(body) is not bytes:
            raise ValueError("invalid stored receipt")
        return root, body

    def get(self, trusted_digest, trusted_root):
        """Reverify stored bytes against external anchors on every read."""
        import re
        for anchor in (trusted_digest, trusted_root):
            if type(anchor) is not str or not re.fullmatch(r"[0-9a-f]{64}", anchor):
                raise ValueError("independent trust anchors required")
        with closing(self._connect()) as db:
            row = self._read(db, trusted_digest)
        if row is None:
            raise KeyError("receipt unavailable")
        root, body = row
        if root != trusted_root:
            raise ValueError("stored root mismatch")
        verify_receipt(body, trusted_digest, trusted_root)
        return body
