# DeepCore Systems Enterprise Production Readiness Gates

This directory defines the evidence gates required before DeepCore Systems Enterprise can be classified as production-certified.

## Gate policy

A gate is **GREEN** only when its required evidence has actually been produced and independently checked. Creating a script or checklist does not make the gate pass.

See [current evidence](CURRENT-STATUS.md) for exact commit and workflow links.

| Gate | Current evidence state |
| --- | --- |
| CI / repository security / packaging / readiness preflight | Hosted runs passed for the recorded commit; independent review pending |
| Default CodeQL analysis | Setup enabled; successful analysis not independently established here |
| Workflow hygiene | Old BuildFailed registration is deleted |
| Production infrastructure / key custody / backup / rollback / observability | Target environment and executable evidence still required |

## Release rule

`PRODUCTION-CERTIFIED` requires all mandatory gates to be GREEN. A passing unit-test suite is necessary evidence for the implemented core, but is not sufficient evidence for the complete distributed enterprise system.

## Evidence standard

Each gate should record:

1. exact commit/release identifier;
2. execution timestamp;
3. environment and configuration scope;
4. commands or workflow used;
5. expected result;
6. observed result;
7. logs/artifacts or equivalent evidence;
8. reviewer/verification record;
9. rollback or remediation outcome when applicable.

## Safety boundary

Never commit secrets, private keys, wallet seeds, credentials, production tokens, or unredacted sensitive data. Evidence must be sanitized before entering the repository.

## Current classification

**PRODUCTION-CANDIDATE / CI-VERIFIED CORE**

This framework intentionally keeps unexecuted controls RED. Humans have apparently decided that changing a checkbox is easier than proving a distributed system works, so this repository does the opposite.