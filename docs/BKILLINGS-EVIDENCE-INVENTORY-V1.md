# Evidence inventory and rollback reference

A bounded read-only SQLite snapshot is checked against an exact externally retained inventory of receipt digest/root pairs. Canonical versioned inventory commitments are domain-separated SHA-256 digests. Each stored receipt is independently recalculated. Missing, unexpected, malformed, or corrupted records fail closed. An older backup is rejected when it does not match the latest supplied inventory.

The owner must retain the latest inventory and commitment separately from the database, authenticate them and establish freshness independently. This module does not provide an authenticated registry, monotonic hardware counter, timestamp authority, or consensus finality. Rolling back both the database and the externally supplied anchors cannot be detected here. The 128-record limit is for a bounded synthetic pilot, not production scalability.

Seven new tests cover matching inventory, old backup, deletion, corruption, unexpected record, invalid commitment/duplicate inventory and missing database. Test execution on the exact revision is required. Production recovery, key custody, live telemetry and independent security review are still required. No financial actions or deployment.
