# Signed inventory checkpoints: research reference

The checkpoint verifier binds a version, stream identity, Ed25519 key fingerprint, consecutive sequence, issuance time, predecessor digest and inventory commitment. The existing DeepCore Ed25519 verification primitive is reused. The module does not sign anything; tests use ephemeral synthetic identities. The expected key, latest prior sequence/digest and current time must be supplied by an independently trusted caller. The configured age limit is 300 seconds by default (1–3600 supported). Future timestamps and nonconsecutive or unlinked checkpoints fail closed.

The returned head is an advisory proposal for externally controlled atomic advancement, not a durable authenticated registry. No production keys, timestamp service, key rotation/revocation, concurrent compare-and-swap registry, consensus proof, or live deployment is provided. Rollback of both local records and the external prior head can still evade detection. The pilot must establish separate durable custody, authenticated time, registry lifecycle, and independent review before claiming anti-rollback guarantees. Six synthetic test cases are authored and must be executed against this exact revision.

Production status: NOT_CERTIFIED.
