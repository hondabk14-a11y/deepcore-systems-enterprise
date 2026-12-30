"""Read-only enrolled-peer health client; no discovery grants permissions."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import http.client
import json
import re
import ssl
from dataclasses import dataclass
from pathlib import Path

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}")
_PIN = re.compile(r"[0-9a-f]{64}")
_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
_MAX_INPUT = 1024 * 1024


@dataclass(frozen=True)
class Device:
    peer_id: str
    host: str
    port: int
    sha256: str
    active: bool


def load_registry(data: dict) -> dict[str, Device]:
    if type(data) is not dict or set(data) != {"devices"}:
        raise ValueError("invalid registry")
    rows = data["devices"]
    if type(rows) is not list or len(rows) > 1024:
        raise ValueError("invalid device list")
    result = {}
    for row in rows:
        if type(row) is not dict or set(row) != {"peer_id", "host", "port", "sha256", "active"}:
            raise ValueError("invalid enrollment")
        ident, host, port, pin, active = (row[k] for k in ("peer_id", "host", "port", "sha256", "active"))
        if (type(ident) is not str or not _ID.fullmatch(ident) or ident in result
                or type(host) is not str or not _NAME.fullmatch(host)
                or type(port) is not int or not 1 <= port <= 65535
                or type(pin) is not str or not _PIN.fullmatch(pin)
                or type(active) is not bool):
            raise ValueError("invalid or duplicate enrollment")
        result[ident] = Device(ident, host, port, pin, active)
    return result


def online_enrolled(status: dict, registry: dict[str, Device]) -> list[Device]:
    if type(status) is not dict or type(status.get("Peer")) is not dict:
        raise ValueError("invalid peer inventory")
    peers = status["Peer"]
    if len(peers) > 10000:
        raise ValueError("inventory too large")
    seen, selected = set(), []
    for peer in peers.values():
        if type(peer) is not dict or type(peer.get("ID")) is not str or type(peer.get("Online")) is not bool:
            raise ValueError("invalid peer record")
        ident = peer["ID"]
        if ident in seen:
            raise ValueError("duplicate peer identifier")
        seen.add(ident)
        device = registry.get(ident)
        if device is not None and device.active and peer["Online"]:
            selected.append(device)
    return sorted(selected, key=lambda item: item.peer_id)


def probe(device: Device, ca_file, cert_file, key_file) -> str:
    """Authenticate before any HTTP request; do not ingest health body."""
    if not device.active or not cert_file or not key_file:
        return "DENIED"
    conn = None
    try:
        ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=str(ca_file))
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(cert_file, key_file)
        conn = http.client.HTTPSConnection(device.host, device.port, context=ctx, timeout=5)
        conn.connect()
        der = conn.sock.getpeercert(binary_form=True)
        if not der or not hmac.compare_digest(hashlib.sha256(der).hexdigest(), device.sha256):
            return "DENIED"
        conn.request("GET", "/health", headers={"Connection": "close", "Accept": "application/json"})
        response = conn.getresponse()
        return "HEALTH_OK" if response.status == 200 else "HEALTH_UNCONFIRMED"
    except ssl.SSLError:
        return "DENIED"
    except (OSError, ValueError, http.client.HTTPException):
        return "UNAVAILABLE"
    finally:
        if conn is not None:
            conn.close()


def _read_json(path: str) -> dict:
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate JSON key")
            out[key] = value
        return out
    with Path(path).open("rb") as handle:
        raw = handle.read(_MAX_INPUT + 1)
    if len(raw) > _MAX_INPUT:
        raise ValueError("input too large")
    return json.loads(raw, object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("registry", "inventory", "ca", "cert", "key"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    try:
        registry = load_registry(_read_json(args.registry))
        devices = online_enrolled(_read_json(args.inventory), registry)
        results = [{"peer_id": d.peer_id, "status": probe(d, args.ca, args.cert, args.key)} for d in devices]
    except (OSError, ValueError):
        parser.exit(2, "Invalid or inaccessible trusted inventory/registry. No permissions granted.\n")
    print(json.dumps({"mode": "READ_ONLY_HEALTH", "results": results, "production_certification": "NOT_CERTIFIED"}))
    return 0 if results and all(r["status"] == "HEALTH_OK" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
