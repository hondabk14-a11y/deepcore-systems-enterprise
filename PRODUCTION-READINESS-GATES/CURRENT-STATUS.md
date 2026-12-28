# Current readiness evidence

Observed on 2026-12-27. Production certification: **NOT CERTIFIED**.
This record supersedes the current-state claims in the historical 2026-09-05
status files; it does not retroactively change those observations.

## Hosted evidence for merged commit bb02508b6970b954307ea36f6ed348dc6e32c1d2

| Check | Observed result | Evidence |
| --- | --- | --- |
| DeepCore CI | Passed | [run 52142069935](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142069935) |
| Security Gate | Passed | [run 52142069933](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142069933) |
| Runtime verification | Passed | [run 52142069948](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142069948) |
| Ledger tests | Passed | [run 52142069839](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142069839) |
| Readiness preflight | Passed | [run 52142069862](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142069862) |
| Production Gate (repository checks) | Passed | [run 52142069881](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142069881) |
| VSIX packaging | Passed | [run 52142069877](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142069877) |
| Dependency graph updates | Passed | [run 52142076904](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142076904), [run 52142077128](https://github.com/hondabk14-a11y/deepcore-systems-enterprise/actions/runs/52142077128) |
| Stale BuildFailed workflow 350815380 | GitHub reports `state: deleted` | [workflow metadata](https://api.github.com/repos/hondabk14-a11y/deepcore-systems-enterprise/actions/workflows/350815380) |

Default CodeQL setup is enabled, as confirmed by the rejected advanced upload
on the previous revision. The duplicate advanced setup has been removed. A
passing Security Gate and the separate AI-findings check do not establish a
successful default CodeQL analysis; review its results separately.

## Dependency remediation in this follow-up

The extension audit found 12 vulnerable dependency entries. A compatible-range
refresh alone left the findings unresolved. Upgrading the pinned VSIX packager
to 4.1.1 and narrowly overriding its minimatch dependency to 11.0.28 produced
zero reported npm audit vulnerabilities. Fresh installation, entrypoint syntax,
and VSIX packaging passed locally. Hosted results for this follow-up must be
checked independently before merging. The separate bridge npm audit reported
zero vulnerabilities. Audits are time-sensitive and do not prove absence of
all security flaws.

Scheduled npm updates now cover both Node projects, and extension pull requests
run packaging and the dependency audit. The cryptography test dependency is
already pinned to 51.0.1 on main; older open upgrade PRs are not evidence that
main still uses 46.0.1.

## Remaining external evidence

No production service URL, deployment context, cloud identity, HSM/KMS target,
backup destination, release controller, or monitoring target is established in
this session. Production health, custody, restore, rollback and alert drills
have not been run. Independent review is also outstanding.

To continue, identify the intended environment, service URL, approved identity
reference, backup/restore scope, rollback mechanism and monitoring destination.
Supply identifiers through configuration or a secret manager; never paste keys
or credentials into issues or this repository. Read-only health verification
comes first. Prepare a concrete drill plan before any operation that could
replace production data or change live traffic. Keep certification blocked until
sanitized evidence and independent review cover the actual environment.
