"""Read-only structural validation of evidence dependency graphs (v1)."""
import hashlib
import heapq
import hmac
import json
import re

_ID = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_HASH = re.compile(r"[0-9a-f]{64}")


def validate_graph(nodes, expected_digest=None):
    """Return canonical topological order and commitment; never execute nodes."""
    if type(nodes) is not list or not 1 <= len(nodes) <= 10000:
        raise ValueError("invalid node count")
    graph = {}
    edges = 0
    for node in nodes:
        if type(node) is not dict or set(node) != {"id", "depends_on", "evidence_sha256"}:
            raise ValueError("invalid node fields")
        name, deps, digest = node["id"], node["depends_on"], node["evidence_sha256"]
        if type(name) is not str or not _ID.fullmatch(name) or name in graph:
            raise ValueError("invalid or duplicate node id")
        if type(digest) is not str or not _HASH.fullmatch(digest):
            raise ValueError("invalid evidence digest")
        if type(deps) is not list or any(type(d) is not str or not _ID.fullmatch(d) for d in deps):
            raise ValueError("invalid dependencies")
        edges += len(deps)
        if edges > 100000 or len(deps) != len(set(deps)) or name in deps:
            raise ValueError("invalid edge count, duplicate edge, or self edge")
        graph[name] = {"id": name, "depends_on": sorted(deps), "evidence_sha256": digest}
    children = {name: [] for name in graph}
    degree = {}
    for name, node in graph.items():
        degree[name] = len(node["depends_on"])
        for parent in node["depends_on"]:
            if parent not in graph:
                raise ValueError("missing dependency")
            children[parent].append(name)
    ready = [name for name in graph if degree[name] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        name = heapq.heappop(ready)
        order.append(name)
        for child in children[name]:
            degree[child] -= 1
            if degree[child] == 0:
                heapq.heappush(ready, child)
    if len(order) != len(graph):
        raise ValueError("dependency cycle")
    canonical = json.dumps({"version": 1, "nodes": [graph[n] for n in sorted(graph)]},
                           sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    commitment = hashlib.sha256(b"BKILLINGS:execution-dag:v1\x00" + canonical).hexdigest()
    if expected_digest is not None:
        if type(expected_digest) is not str or not _HASH.fullmatch(expected_digest):
            raise ValueError("invalid expected commitment")
        if not hmac.compare_digest(commitment, expected_digest):
            raise ValueError("commitment mismatch")
    return {"version": 1, "order": order, "sha256": commitment}
