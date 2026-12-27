"""Verify externally pinned assurance statements; never grant release authority."""
import hashlib
import hmac
import json
import re

from CORE.deepcore_crypto import key_id, verify
from CORE.registry_snapshot import verify_registry_snapshot

KINDS = ("registry", "custody", "telemetry", "independent_review", "recovery")
_FIELDS = {"version", "kind", "release", "environment", "subject_sha256",
           "key_id", "issued_at", "expires_at", "sequence"}
_HASH = re.compile(r"[0-9a-f]{64}")
_RELEASE = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_SIG = re.compile(r"[A-Za-z0-9_-]{86}")
_MAX = (1 << 63) - 1


def _matches(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def _integer(value):
    return type(value) is int and 0 <= value <= _MAX


def statement_bytes(body):
    if type(body) is not dict or set(body) != _FIELDS:
        raise ValueError("invalid assurance fields")
    if type(body["version"]) is not int or body["version"] != 1:
        raise ValueError("invalid version")
    if type(body["kind"]) is not str or body["kind"] not in KINDS:
        raise ValueError("invalid role")
    if not _matches(body["release"], _RELEASE) or not _matches(body["environment"], _NAME):
        raise ValueError("invalid scope")
    if any(not _matches(body[k], _HASH) for k in ("subject_sha256", "key_id")):
        raise ValueError("invalid digest")
    if any(not _integer(body[k]) for k in ("issued_at", "expires_at", "sequence")):
        raise ValueError("invalid integer")
    if body["sequence"] == 0 or not 0 < body["expires_at"] - body["issued_at"] <= 86400:
        raise ValueError("invalid validity interval")
    return b"BKILLINGS:operational-assurance:v1\x00" + json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def verify_statement(body, signature, public_key, *, kind, release, environment,
                     expected_sha256, expected_sequence, now):
    """All policy arguments must come from an independent authenticated source.

    The external digest pins the exact latest statement. The verifier cannot
    discover whether the supplied pin is current, revoked, or authentic.
    """
    payload = statement_bytes(body)
    if type(public_key) is not bytes or len(public_key) != 32:
        raise ValueError("pinned public key required")
    if (body["kind"], body["release"], body["environment"]) != (kind, release, environment):
        raise ValueError("scope mismatch")
    if not _integer(now) or not _integer(expected_sequence) or body["sequence"] != expected_sequence:
        raise ValueError("sequence or clock mismatch")
    if not body["issued_at"] <= now < body["expires_at"]:
        raise ValueError("statement not current")
    digest = hashlib.sha256(payload).hexdigest()
    if not _matches(expected_sha256, _HASH) or not hmac.compare_digest(digest, expected_sha256):
        raise ValueError("external statement pin mismatch")
    if body["key_id"] != key_id(public_key):
        raise ValueError("signer mismatch")
    if not _matches(signature, _SIG) or not verify(public_key, payload, signature):
        raise ValueError("signature invalid")
    return {"kind": kind, "subject_sha256": body["subject_sha256"],
            "statement_sha256": digest, "sequence": expected_sequence}


def verify_bundle(registry_path, statements, policies, *, release, environment, now):
    """Check a complete set of independently pinned signed assertions.

    Policies hold public keys, exact statement commitments and latest sequences.
    No private key is accepted. Distinct signer keys do not prove distinct humans.
    Custody, telemetry, review and recovery assertions must still be assessed
    against their original evidence by an authorized independent reviewer.
    """
    if type(statements) is not dict or type(policies) is not dict:
        raise ValueError("invalid assurance bundle")
    if set(statements) != set(KINDS) or set(policies) != set(KINDS):
        raise ValueError("incomplete assurance roles")
    fingerprints = set()
    receipts = []
    for kind in KINDS:
        policy, item = policies[kind], statements[kind]
        if type(policy) is not dict or set(policy) != {"public_key", "sha256", "sequence"}:
            raise ValueError("invalid external policy")
        if type(item) is not dict or set(item) != {"body", "signature"}:
            raise ValueError("invalid signed statement")
        key = policy["public_key"]
        if type(key) is not bytes or len(key) != 32:
            raise ValueError("invalid pinned key")
        fingerprint = key_id(key)
        if fingerprint in fingerprints:
            raise ValueError("role keys must be distinct")
        fingerprints.add(fingerprint)
        receipts.append(verify_statement(item["body"], item["signature"], key,
            kind=kind, release=release, environment=environment,
            expected_sha256=policy["sha256"], expected_sequence=policy["sequence"], now=now))
    verify_registry_snapshot(registry_path, receipts[0]["subject_sha256"])
    return {"verdict": "SIGNED_ASSERTIONS_MATCH_SUPPLIED_PINS", "statements": receipts,
            "authority": "ADVISORY_ONLY", "production_certification": "NOT_CERTIFIED"}
