# Operational assurance handoff (not certification)

Frozen RC1: 6c3926948aad293fedc69eb33a81033b90349c9a. The follow-up branch adds a read-only registry snapshot commitment that covers head and key lifecycle state, including revocation at an unchanged checkpoint sequence. Compare restored copies against the latest separately authenticated commitment. A digest obtained from the same restored database is not an independent trust anchor. The snapshot is not an immutable history, authentication service, external timestamp or HSM.

Acceptance work, in order:
1. Verify exact follow-up revision CI, packaging, separate CodeQL analysis and independent review. Do not merge on the strength of a prior head.
2. On owner-operated Termux, retain sanitized Bitcoin mainnet RPC observations with UTC timestamps, block and header height, sync flag, and witness revision. Record observations across separate invocations; a process restart is not a node restart. The previously reported five local edge agents are not the seven remote dashboard identities.
3. Configure the existing authenticated uploader only after identifying its actual endpoint, enrollment and credential-management procedure. Never expose Bitcoin RPC beyond loopback. Require seven expected identities, fresh authenticated reports and independent health evidence.
4. Select approved pilot environment and custody provider; document operator authentication, dual authorization, revocation, trusted time and external monotonic anchor retention. No private keys in repository or evidence. This local verifier does not implement these services.
5. Perform backup, restore and rollback drills in an isolated environment using independently retained latest registry and receipt anchors. Record measured RPO/RTO against owner-approved objectives, including revocation state. No tests on a live wallet.
6. Obtain independent security review, authorized release approval and pilot scope before deployment.

Every missing item remains open. No production certification or deployment is granted by this branch.
