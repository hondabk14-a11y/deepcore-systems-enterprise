# Local evidence storage reference

The SQLite evidence store is intended for an isolated owner-controlled local directory and synthetic advisory receipts. Each write and retrieval verifies against separately supplied digest and root references. Duplicate valid insertions are idempotent; corrupt existing records are rejected instead of silently replaced. SQL writes use transactions and synchronous FULL. This is not a production ledger, trusted anchor registry, encryption mechanism, or replicated database.

The six new tests cover reopen, idempotence, rejected writes, wrong references, corrupted records, and SQLite backup/restore into a separate database. They must execute on the exact candidate before being marked passed. The backup test is a synthetic receipt-store drill only; production recovery, measured RPO/RTO, permissions, disk-failure behavior, retention policy, external anchor authenticity, anti-rollback and independent review remain open. Database deletion or full replacement is not preventable by this module. Keep external anchors and backup inventory separately controlled.

Pilot acceptance remains governed by BKILLINGS-CONTROLLED-PILOT-ACCEPTANCE.md. No production deployment, financial operations, signing, or certification is authorized.
