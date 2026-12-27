"""Owner-operated local checkpoint registry for an isolated advisory pilot."""
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from CORE.deepcore_crypto import key_id
from CORE.evidence_checkpoint import checkpoint_bytes, verify_checkpoint

_HASH = re.compile(r"[0-9a-f]{64}")
_STREAM = re.compile(r"[A-Za-z0-9_.-]{1,128}")


class CheckpointRegistry:
    """Separate local trust database; administrative methods require trusted caller.

    File permissions and operator authentication are deployment responsibilities.
    This reference does not prevent rollback of the registry itself.
    """

    def __init__(self, path):
        self.path = Path(path).resolve(strict=True)
        if not self.path.is_file():
            raise ValueError("existing registry file required")

    @classmethod
    def initialize(cls, path, stream, public_key):
        if type(stream) is not str or not _STREAM.fullmatch(stream):
            raise ValueError("invalid stream")
        if type(public_key) is not bytes or len(public_key) != 32:
            raise ValueError("pinned public key required")
        path = Path(path)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        reg = cls(path)
        with reg._transaction() as db:
            db.execute("CREATE TABLE head (singleton INTEGER PRIMARY KEY CHECK(singleton=1), "
                       "stream TEXT NOT NULL, sequence INTEGER NOT NULL, digest TEXT NOT NULL, "
                       "issued_at INTEGER NOT NULL, active_key TEXT NOT NULL)")
            db.execute("CREATE TABLE keys (id TEXT PRIMARY KEY, public BLOB NOT NULL, status TEXT NOT NULL)")
            fingerprint = key_id(public_key)
            db.execute("INSERT INTO keys VALUES (?, ?, 'ACTIVE')", (fingerprint, public_key))
            db.execute("INSERT INTO head VALUES (1, ?, 0, ?, 0, ?)", (stream, "0"*64, fingerprint))
        return reg

    @contextmanager
    def _transaction(self):
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=10)) as db:
            db.execute("PRAGMA synchronous=FULL")
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db

    @staticmethod
    def _head(db):
        row = db.execute("SELECT stream, sequence, digest, issued_at, active_key FROM head WHERE singleton=1").fetchone()
        if row is None:
            raise ValueError("registry head missing")
        return row

    @staticmethod
    def _check_expected(row, sequence, digest, fingerprint):
        if type(sequence) is not int or type(digest) is not str or not _HASH.fullmatch(digest):
            raise ValueError("invalid expected head")
        if (row[1], row[2], row[4]) != (sequence, digest, fingerprint):
            raise ValueError("registry head or key changed")

    def head(self):
        with self._transaction() as db:
            stream, sequence, digest, issued_at, active_key = self._head(db)
            return {"stream": stream, "sequence": sequence, "digest": digest,
                    "issued_at": issued_at, "key_id": active_key}

    def advance(self, evidence_path, entries, body, signature, *, now,
                expected_sequence, expected_digest, expected_key, max_age=300):
        """Commit one verified next head under a serialized transaction."""
        if os.path.samefile(evidence_path, self.path):
            raise ValueError("separate evidence database required")
        checkpoint_bytes(body)
        with self._transaction() as db:
            row = self._head(db)
            self._check_expected(row, expected_sequence, expected_digest, expected_key)
            stream, sequence, digest, issued_at, fingerprint = row
            key = db.execute("SELECT public, status FROM keys WHERE id=?", (fingerprint,)).fetchone()
            if key is None or key[1] != "ACTIVE" or key_id(key[0]) != fingerprint:
                raise ValueError("no active pinned key")
            if body["issued_at"] < issued_at:
                raise ValueError("checkpoint timestamp regressed")
            result = verify_checkpoint(evidence_path, entries, body, signature, key[0],
                                       stream=stream, prior_sequence=sequence, prior_digest=digest,
                                       now=now, max_age=max_age)
            db.execute("UPDATE head SET sequence=?, digest=?, issued_at=? WHERE singleton=1",
                       (result["sequence"], result["checkpoint_sha256"], body["issued_at"]))
        return result

    def rotate(self, public_key, *, expected_sequence, expected_digest, expected_key):
        """Explicit trusted local operator rotation; never reuse a retired key."""
        if type(public_key) is not bytes or len(public_key) != 32:
            raise ValueError("new pinned public key required")
        fingerprint = key_id(public_key)
        with self._transaction() as db:
            self._check_expected(self._head(db), expected_sequence, expected_digest, expected_key)
            if db.execute("SELECT 1 FROM keys WHERE id=?", (fingerprint,)).fetchone():
                raise ValueError("key already used")
            db.execute("UPDATE keys SET status='RETIRED' WHERE id=? AND status='ACTIVE'", (expected_key,))
            db.execute("INSERT INTO keys VALUES (?, ?, 'ACTIVE')", (fingerprint, public_key))
            db.execute("UPDATE head SET active_key=? WHERE singleton=1", (fingerprint,))
        return fingerprint

    def revoke(self, *, expected_sequence, expected_digest, expected_key):
        """Explicit trusted operator revocation stops advancement until rotation."""
        with self._transaction() as db:
            self._check_expected(self._head(db), expected_sequence, expected_digest, expected_key)
            updated = db.execute("UPDATE keys SET status='REVOKED' WHERE id=? AND status='ACTIVE'",
                                 (expected_key,))
            if updated.rowcount != 1:
                raise ValueError("key not active")
