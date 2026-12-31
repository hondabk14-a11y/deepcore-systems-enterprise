"""Read-only signed inventory checkpoint verification for the advisory pilot."""
import hashlib
import hmac
import json
import re

from CORE.deepcore_crypto import key_id, verify
from CORE.evidence_inventory import verify_inventory

_HASH = re.compile(r"[0-9a-f]{64}")
_NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_SIG = re.compile(r"[A-Za-z0-9_-]{86}")
_MAX = (1 << 63) - 1
_FIELDS = {"version", "stream", "key_id", "sequence", "issued_at",
           "previous", "inventory_sha256"}


def _integer(x):
    return type(x) is int and 0 <= x <= _MAX


def checkpoint_bytes(body):
    if type(body) is not dict or set(body) != _FIELDS:
        raise ValueError("invalid checkpoint fields")
    if type(body["version"]) is not int or body["version"] != 1:
        raise ValueError("unsupported checkpoint version")
    if type(body["stream"]) is not str or not _NAME.fullmatch(body["stream"]):
        raise ValueError("invalid stream")
    if any(type(body[k]) is not str or not _HASH.fullmatch(body[k])
           for k in ("key_id", "previous", "inventory_sha256")):
        raise ValueError("invalid checkpoint digest")
    if not _integer(body["sequence"]) or body["sequence"] == 0 or not _integer(body["issued_at"]):
        raise ValueError("invalid sequence or timestamp")
    return b"BKILLINGS:inventory-checkpoint:v1\x00" + json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def verify_checkpoint(path, entries, body, signature, public_key, *,
                      stream, prior_sequence, prior_digest, now, max_age=300):
    """Verify one next checkpoint against externally pinned key, head and clock.

    Caller is responsible for atomic external head advancement and authenticated
    clock, key provenance and revocation. No persistent trust state is changed.
    """
    payload = checkpoint_bytes(body)
    if type(public_key) is not bytes or len(public_key) != 32:
        raise ValueError("pinned Ed25519 key required")
    if type(stream) is not str or body["stream"] != stream:
        raise ValueError("stream mismatch")
    if not _integer(prior_sequence) or not _integer(now) or not _integer(max_age) or not 1 <= max_age <= 3600:
        raise ValueError("invalid external freshness policy")
    if type(prior_digest) is not str or not _HASH.fullmatch(prior_digest):
        raise ValueError("external prior head required")
    if body["sequence"] != prior_sequence + 1 or not hmac.compare_digest(body["previous"], prior_digest):
        raise ValueError("nonconsecutive or unlinked checkpoint")
    if not 0 <= now - body["issued_at"] <= max_age:
        raise ValueError("expired or future checkpoint")
    if not hmac.compare_digest(body["key_id"], key_id(public_key)):
        raise ValueError("key fingerprint mismatch")
    if type(signature) is not str or not _SIG.fullmatch(signature) or not verify(public_key, payload, signature):
        raise ValueError("invalid checkpoint signature")
    result = verify_inventory(path, entries, body["inventory_sha256"])
    return {"verdict": "SIGNED_INVENTORY_MATCH", "sequence": body["sequence"],
            "checkpoint_sha256": hashlib.sha256(payload).hexdigest(),
            "inventory": result, "authority": "ADVISORY_ONLY",
            "production_certification": "NOT_CERTIFIED"}
