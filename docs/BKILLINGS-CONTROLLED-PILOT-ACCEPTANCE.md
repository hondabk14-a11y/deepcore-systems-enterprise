# BKILLINGS controlled pilot acceptance plan (draft)

Scope: isolated research demonstration, synthetic nonfinancial data, read-only evidence receipts. No customer funds, signing authority, live settlement, or production certification.

## Acceptance gates

1. Exact candidate CI: all applicable hosted workflows pass; record commit, run IDs, and artifact hashes. Review overlapping PRs #64/#65/#66 and dependency remediation #63 before merge.
2. Receipt verification: separately supplied expected receipt commitment and ledger-root reference; reject malformed records, altered content and recomputed replacements. Trust-anchor authenticity and freshness remain outside this module.
3. Recovery: test synthetic corruption and restoration against independently retained references. Real infrastructure restore and rollback drills are separate and must record measured RPO/RTO against owner-approved objectives.
4. Device: establish authenticated, fresh reports from all seven intended agents; independently validate expected device identity and heartbeat behavior. Missing/stale telemetry must not be treated as healthy.
5. Bitcoin witness: capture sanitized local mainnet RPC observations, exact source revision, restart and consistency results. No keys or credentials in evidence.
6. Production environment: identify isolated target, approved identity/custody provider, monitoring and recovery owners; validate configurations and independent review. No production deployment is authorized by this plan.
7. Pilot: agree on scope, success criteria, owner, data handling, termination and rollback procedures with a real participant. Synthetic demonstration does not establish a commercial agreement.

Current release decision: NOT_CERTIFIED. Record actual results per gate; no invented timestamps, signatures, customer commitments, or deployment evidence.
