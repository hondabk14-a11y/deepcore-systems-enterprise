# BKILLINGS trusted device enrollment — read-only pilot

The existing validator transport is an in-memory consensus model. Do not treat edge
devices as validators or grant ledger privileges. The separate edge client accepts a
local Tailscale status export (or an explicitly owner-prepared inventory), selects
only previously enrolled online peer identities, and authenticates the enrolled
service over TLS with client credentials, trusted CA, hostname verification and
a pinned leaf certificate. Discovery data is untrusted: it cannot set an address,
certificate, path or allowlist. Unknown, revoked and offline devices are ignored.
Only a fixed GET /health request is allowed, and no response body is retained.

Approaches: Tailscale provides network discovery and routing; Android Companion
Device Manager is suitable for a future native Android BLE/Wi-Fi consent workflow.
Neither replaces peer authentication. Use the Tailscale inventory + mTLS client
first because current BKILLINGS uses Python/Termux and has no native Android
companion app. Actual Android discovery and telemetry endpoint integration remain
separate pilot acceptance tasks. No active network scans or shell access.

Enrollment must be performed by the owner or authorized administrator after
verifying the peer ID, endpoint and certificate fingerprint through an independent
trusted channel. Keep the registry and CA/client certificate keys private and
protected from edits. Revoke by marking a record inactive, remove its access
from the server policy, and revoke its credentials. Certificate rotation requires
updating the pin through the same authenticated enrollment process. Do not
automatically trust a changed certificate. The server must independently require
client certificates and authorize read-only health access. Never expose Bitcoin RPC.

## Local usage (after administrator enrollment)
On a device with a Tailscale CLI, obtain the current inventory locally:
`tailscale status --json > inventory.json`. The Android app does not automatically
make a Tailscale CLI available in Termux. For an initial phone pilot, provide an
owner-prepared inventory file containing only an already enrolled peer; e.g.
`{"Peer":{"local-record":{"ID":"example-peer","Online":true}}}`.
This is an input example, not evidence of a real discovery or an online device.

Create a private registry (example only; replace the peer ID, hostname, port and
fingerprint with your independently verified values):
```json
{"devices":[{"peer_id":"example-peer","host":"peer.example.invalid","port":443,"sha256":"0000000000000000000000000000000000000000000000000000000000000000","active":false}]}
```
Use a separate CA and client certificate provisioned for the read-only service.
Store private keys in an owner-only directory outside the checkout; never paste
them into chat or upload them. Run from the project root:
```sh
python -m CORE.trusted_device --registry "$HOME/.bkillings/devices.json" \
  --inventory "$HOME/.bkillings/inventory.json" \
  --ca "$HOME/.bkillings/ca.pem" --cert "$HOME/.bkillings/client.pem" \
  --key "$HOME/.bkillings/client.key"
```
Every invocation rechecks the TLS identity and pin. Repeated operator-scheduled
runs can reconnect after a network interruption. No unattended scheduler is
installed and no Android permissions are changed. HEALTH_OK means an enrolled
endpoint returned HTTP 200 over a validated TLS connection; it does not establish
mainnet sync, operational readiness, or production certification.

Acceptance: run `python -m unittest discover -s tests -p test_trusted_device.py -v`.
The tests use locally generated ephemeral certificates and localhost only. On a
separate owner-approved device pair, test successful connection, unknown device,
revocation, wrong pin, expired cert, offline/reconnection, and server-side client
authorization. Do not deploy or grant access until separately approved.
