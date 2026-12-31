"""Bounded advisory inventory verification against a separately retained commitment."""
import hashlib
import hmac
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from CORE.receipt_verification import MAX_RECEIPT_BYTES, verify_receipt

MAX_RECORDS = 128
_HASH = re.compile(r"[0-9a-f]{64}")


def inventory_commitment(entries):
    """Canonical digest of an exact expected set of (receipt digest, root) pairs."""
    if type(entries) is not list or len(entries) > MAX_RECORDS:
        raise ValueError("invalid inventory size")
    pairs = {}
    for entry in entries:
        if type(entry) is not list or len(entry) != 2:
            raise ValueError("invalid inventory entry")
        digest, root = entry
        if any(type(x) is not str or not _HASH.fullmatch(x) for x in entry):
            raise ValueError("invalid inventory reference")
        if digest in pairs:
            raise ValueError("duplicate inventory digest")
        pairs[digest] = root
    body = json.dumps({"version": 1, "entries": sorted(pairs.items())},
                      sort_keys=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(b"BKILLINGS:evidence-inventory:v1\x00" + body).hexdigest()


def verify_inventory(path, expected_entries, expected_commitment):
    """Check one read-only SQLite snapshot against independently trusted inventory.

    The caller must authenticate the latest inventory outside this database.
    Matching an old authentic inventory does not establish current freshness.
    """
    if type(expected_commitment) is not str or not _HASH.fullmatch(expected_commitment):
        raise ValueError("external inventory commitment required")
    if not hmac.compare_digest(inventory_commitment(expected_entries), expected_commitment):
        raise ValueError("inventory commitment mismatch")
    expected = dict(expected_entries)
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        rows = db.execute("SELECT digest, root, length(body), "
                          "CASE WHEN length(body) BETWEEN 1 AND ? THEN body END "
                          "FROM receipts LIMIT ?", (MAX_RECEIPT_BYTES, MAX_RECORDS + 1)).fetchall()
        if len(rows) != len(expected):
            raise ValueError("inventory count mismatch")
        seen = set()
        for digest, root, size, raw in rows:
            if type(digest) is not str or digest not in expected or digest in seen:
                raise ValueError("unexpected or duplicate receipt")
            if root != expected[digest] or type(size) is not int or not 1 <= size <= MAX_RECEIPT_BYTES:
                raise ValueError("stored reference mismatch")
            verify_receipt(raw, digest, root)
            seen.add(digest)
        if seen != set(expected):
            raise ValueError("missing receipt")
    return {"verdict": "MATCHES_SUPPLIED_INVENTORY", "count": len(seen),
            "sha256": expected_commitment, "authority": "ADVISORY_ONLY",
            "production_certification": "NOT_CERTIFIED"}
