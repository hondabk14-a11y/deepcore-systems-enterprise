"""Advisory evidence receipts combining DAG, QSI and a ledger root reference."""
import hashlib
import json
import re

from CORE.execution_dag import validate_graph
from CORE.qsi_reference import compare_candidate


def _digest(kind, value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False).encode("ascii")
    return hashlib.sha256(("BKILLINGS:integrated-evidence:v1:" + kind).encode("ascii")
                          + b"\x00" + encoded).hexdigest()


def build_receipt(ledger_root, linear, quadratic, candidate=None, expected_digest=None):
    """Build a reproducible receipt; a caller-supplied root is not a ledger proof.

    An expected digest must be obtained independently to authenticate a prior
    receipt. No signing, settlement, ledger mutation or external calls occur.
    """
    if type(ledger_root) is not str or not re.fullmatch(r"[0-9a-f]{64}", ledger_root):
        raise ValueError("invalid ledger root")
    result = compare_candidate(linear, quadratic, candidate)
    problem = {"linear": list(linear), "quadratic": sorted([list(t) for t in quadratic]),
               "candidate": None if candidate is None else list(candidate)}
    context = {"state_root": ledger_root, "root_authority": "UNVERIFIED_REFERENCE"}
    records = {"ledger-context": context, "qsi-problem": problem, "qsi-result": result}
    nodes = [
        {"id": "ledger-context", "depends_on": [],
         "evidence_sha256": _digest("ledger-context", context)},
        {"id": "qsi-problem", "depends_on": [],
         "evidence_sha256": _digest("qsi-problem", problem)},
        {"id": "qsi-result", "depends_on": ["ledger-context", "qsi-problem"],
         "evidence_sha256": _digest("qsi-result", result)},
    ]
    graph = validate_graph(nodes, expected_digest)
    return {"version": 1, "records": records, "nodes": nodes, "graph": graph,
            "authority": "ADVISORY_ONLY", "production_certification": "NOT_CERTIFIED"}
