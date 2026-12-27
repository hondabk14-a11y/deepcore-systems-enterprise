"""Read-only registry snapshot commitments; caller authenticates latest anchor."""
import hashlib
import hmac
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from CORE.deepcore_crypto import key_id

_HASH = re.compile(r"[0-9a-f]{64}")
_STREAM = re.compile(r"[A-Za-z0-9_.-]{1,128}")
MAX_KEYS = 1024


def _digest(value):
    return type(value) is str and _HASH.fullmatch(value) is not None


def registry_snapshot(path):
    """Read a single bounded snapshot, including key lifecycle state."""
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        heads = db.execute("SELECT singleton, stream, sequence, digest, issued_at, active_key FROM head LIMIT 2").fetchall()
        rows = db.execute("SELECT id, length(public), CASE WHEN length(public)=32 THEN public END, status "
                          "FROM keys ORDER BY id LIMIT ?", (MAX_KEYS + 1,)).fetchall()
    if len(heads) != 1 or not 1 <= len(rows) <= MAX_KEYS:
        raise ValueError("invalid registry size")
    singleton, stream, sequence, digest, issued_at, current = heads[0]
    if (singleton != 1 or type(stream) is not str or not _STREAM.fullmatch(stream)
            or type(sequence) is not int or sequence < 0
            or type(issued_at) is not int or issued_at < 0
            or not _digest(digest) or not _digest(current)):
        raise ValueError("invalid registry head")
    if sequence == 0 and (digest != "0"*64 or issued_at != 0):
        raise ValueError("invalid genesis head")
    keys = {}
    for fingerprint, size, public, status in rows:
        if (not _digest(fingerprint) or fingerprint in keys or size != 32
                or type(public) is not bytes or key_id(public) != fingerprint
                or status not in ("ACTIVE", "RETIRED", "REVOKED")):
            raise ValueError("invalid key record")
        keys[fingerprint] = status
    if current not in keys or keys[current] not in ("ACTIVE", "REVOKED"):
        raise ValueError("invalid current key")
    active = [k for k, v in keys.items() if v == "ACTIVE"]
    if active != ([current] if keys[current] == "ACTIVE" else []):
        raise ValueError("invalid active key set")
    state = {"version": 1, "stream": stream, "sequence": sequence,
             "digest": digest, "issued_at": issued_at, "key_id": current,
             "keys": sorted(keys.items())}
    raw = json.dumps(state, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True).encode("ascii")
    return {"state": state, "sha256": hashlib.sha256(
        b"BKILLINGS:registry-snapshot:v1\x00" + raw).hexdigest()}


def verify_registry_snapshot(path, expected_sha256):
    """Match an independently retained latest snapshot, not local freshness."""
    if not _digest(expected_sha256):
        raise ValueError("authenticated external commitment required")
    actual = registry_snapshot(path)
    if not hmac.compare_digest(actual["sha256"], expected_sha256):
        raise ValueError("registry commitment mismatch")
    return {"verdict": "MATCHES_SUPPLIED_REGISTRY_ANCHOR", **actual,
            "authority": "ADVISORY_ONLY", "production_certification": "NOT_CERTIFIED"}
