"""Strict verification of advisory receipts against independently trusted references."""
import hmac
import json
import re

from CORE.integrated_evidence import build_receipt

MAX_RECEIPT_BYTES = 32768


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("nonfinite JSON constant")


def _encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def verify_receipt(raw, trusted_digest, trusted_root):
    """Recompute a receipt from bounded JSON; trust anchors are caller-supplied.

    Success verifies consistency with the supplied anchors, not their provenance,
    ledger finality, signature validity or authorization to execute transactions.
    """
    for anchor in (trusted_digest, trusted_root):
        if type(anchor) is not str or not re.fullmatch(r"[0-9a-f]{64}", anchor):
            raise ValueError("independent trust anchors required")
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_RECEIPT_BYTES:
        raise ValueError("invalid receipt size or type")
    try:
        receipt = json.loads(raw.decode("ascii"), object_pairs_hook=_unique,
                             parse_constant=_reject_constant)
        if type(receipt) is not dict:
            raise ValueError("invalid receipt")
        context = receipt["records"]["ledger-context"]
        problem = receipt["records"]["qsi-problem"]
        if type(context["state_root"]) is not str or not hmac.compare_digest(context["state_root"], trusted_root):
            raise ValueError("ledger root mismatch")
        expected = build_receipt(trusted_root, problem["linear"], problem["quadratic"],
                                 problem["candidate"], expected_digest=trusted_digest)
        if not hmac.compare_digest(_encode(receipt), _encode(expected)):
            raise ValueError("receipt content mismatch")
    except (KeyError, TypeError, RecursionError, UnicodeError, OverflowError) as exc:
        raise ValueError("invalid receipt structure") from exc
    return {"verdict": "MATCHES_SUPPLIED_ANCHORS", "sha256": trusted_digest,
            "authority": "ADVISORY_ONLY", "production_certification": "NOT_CERTIFIED"}
