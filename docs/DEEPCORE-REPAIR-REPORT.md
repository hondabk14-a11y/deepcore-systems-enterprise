# DeepCore repair and verification

Follow-up: [the toolchain report](DEEPCORE-TOOLCHAIN-REPORT.md) resolves the 12 extension advisories and records the expanded optional-dependency audit and merged baseline's hosted gates. Results below are retained as the historical repair record.

**All reproduced Python and readiness test failures are repaired. Production remains NOT CERTIFIED.** Four hosted repair-commit workflows passed; extension-tooling advisories, unconfirmed release gates, and environment-specific operational evidence remain open.

This follow-up resumes draft PR #54 from commit `b1c72c25b8c74edf74734f1f919e9e1b73fb92e7` on `feat/deepcore-execution-verification`. The earlier November report is a historical baseline. Work used the attached `/workspace` Cloud checkout; the requested environment UUID was not an available execution target. No merge, deployment, production transaction, external signing, or external-model request was performed.

## Repairs

- **Checkpoint tests:** use the implemented authenticated registry interface rather than obsolete callable resolvers. Real Ed25519 verification and wrong-key, tampering, malformed-signature, unknown-key, and revoked-key rejection execute without a compatibility bypass.
- **Persisted JSON fixture:** write a valid hash-chain prefix before appending malformed JSON. The test now reaches the parsing error it intends to check instead of returning false at an earlier invalid record.
- **Consensus fixtures:** mutate each signed proposal field, and verify final committed block hashes separately from the pre-certificate proposal digest. The final hash includes the certificate and cannot itself be signed by that same certificate.
- **HotStuff replay:** compare separate state machines receiving identical signed inputs. Previously the test generated different random identities and therefore different event roots.
- **Weighted quorum:** assert the existing two-thirds weight rule independently of the separate `2f+1` voter-count requirement; test that sufficient weight cannot bypass voter count. Duplicate and unknown voters are still checked.
- **Market fixtures:** calculate canonical request hashes rather than supplying a placeholder hash that includes itself. Build synthetic independent-provider events through the generic event contract, retaining the CoinGecko-only adapter rejection. Add a mutated-request integrity regression. Register dynamic test modules so all seven market test files also run independently.
- **Readiness recorder:** return the actual committed record, including ledger-managed hash fields. Verify existing history before appending, reject corruption before mutation, and replay the resulting history before reporting success.
- **Custody preflight:** distinguish literal credential values from calls such as generated-key APIs. Permit only empty credential slots in the exact `.env.example` template; populated slots remain rejected. Preserve forbidden paths, add private-key-header checks, and reject unreadable/missing tracked files, symlinks, and failed Git enumeration. Regression tests use synthetic data and assert that values never appear in diagnostics. This remains a heuristic repository check, not a comprehensive secret scan or evidence of HSM/KMS custody.
- **Dependency setup:** add the JSON Schema dependency required by advisory tests; correct the optional agent's incompatible `httpx2` range to MCP 2's supported major version. The complete optional requirements install and the actual MCP/HTTP transport imports now succeed.
- **Patched Python dependencies:** replace the vulnerable `cryptography==46.0.1` ledger pin with `51.0.1`, align the root constraint, and require patched pytest releases. Tests ran with cryptography 51.0.1 and pytest 9.2.0.
- **CI coverage:** run the full Python suite, explicitly include the hyphenated readiness test filenames, run the Node health tests, and share one custody preflight across CI/security/production gates.
- **Extension packaging:** lock npm dependencies, use `npm ci`, match the tested Node 24 build environment, exclude editor workspace configuration from the VSIX, and ignore locally generated VSIX artifacts in Git. The AI bridge also has a dependency lockfile.
- **Pages publication boundary:** remove automatic push-triggered deployment and upload only `public-site`, never the repository checkout. A manually dispatched run fails before setup if `public-site/index.html` has not been supplied and reviewed. No public-site artifact was invented or deployment invoked.

No test was skipped or marked expected-failure to achieve these results. Signature verification, consensus commitments, nonce checks, and authoritative ledger rules were not relaxed.

## Executed results

Overlapping test counts must not be added together.

| Check | Actual result |
| --- | --- |
| Baseline root pytest after reproducing PR #54 | 266 passed, 18 failed |
| Final root pytest with patched dependencies | **310 passed; 15 subtests passed** |
| Ledger workflow unittest discovery | **98 passed** |
| SSIL unittest discovery | **51 passed** |
| Three explicitly named readiness test files | **11 passed** |
| Seven market test files, each in a separate pytest process | **All passed**; 41 tests total |
| Node local-inference contract tests | **4 passed** |
| Runtime module demo | Exit 0; public roots and quorum verification evidence emitted |
| Python compile and both bridge/extension JavaScript syntax checks | Exit 0 |
| Root and complete optional agent dependency installation | Succeeded |
| `pip check` | No broken requirements found |
| MCP Client, streamable HTTP transport and httpx2 imports | Succeeded; no endpoint contacted |
| Bridge dotenv/OpenAI SDK imports | Succeeded; no endpoint contacted |
| Local infrastructure, custody, synthetic backup/restore, rollback, observability checks | Each exit 0 |
| Local readiness-manifest verification, SSIL chain verification and audit-record generation | Each exit 0 |
| Extension `npm ci` and `npm run package` | Succeeded; VSIX archive validated |
| VSIX contents | Five archive entries; no credential paths, node_modules, or editor workspace directory |
| Python root + ledger requirement audit after upgrades | **No known vulnerabilities found** |
| AI bridge npm audit | **0 advisories** |
| Extension packaging-tool npm audit | **12 advisories remain: 8 high, 4 moderate** |
| Hosted repair-commit runs | **DeepCore CI, ledger, runtime, and VSIX packaging passed** at `723ae70` |
| `git diff --check` | Exit 0 |

The Python audit initially reported 15 advisory entries across cryptography and pytest (some duplicated advisory IDs). Upgrades removed those findings in a fresh requirements audit. This audit scope is the root and ledger requirement files, not the full optional Gradio/MCP dependency graph, operating system, or production services.

Extension `npm audit fix` was executed within the configured semver constraints. It changed the lockfile but left 12 findings in the VSCE/HTML/CSS/glob dependency tree. Packaging still succeeds; the advisories are **not resolved or suppressed**. Further dependency-graph remediation and review are needed before treating the packaging toolchain as clean. Packaging warnings also note the existing missing license/repository metadata; no license was invented.

## Reproduction and evidence

From the repository root:

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r CORE/event-sourced-ledger/requirements-test.txt
.venv/bin/python -m pip install -r AI/deepcore-hf-agent/requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q --tb=no
.venv/bin/python -m unittest discover -s CORE/event-sourced-ledger -p 'test_*.py'
.venv/bin/python -m unittest discover -s SECURITY/SSIL -p 'test_ssil*.py'
.venv/bin/python -m unittest PRODUCTION-READINESS-GATES/test-readiness-evidence-event.py PRODUCTION-READINESS-GATES/test-record-readiness-evidence.py PRODUCTION-READINESS-GATES/test-write-readiness-ssil-audit-record.py
.venv/bin/python -m CORE.deepcore_runtime
node --test AI/deepcore-ai-bridge/test-local-inference-health-check.mjs
```

For the extension, run `npm ci`, `npm run package`, and `npm audit` in `AI/deepcore-ai-bridge/vscode-extension`. In this Cloud environment npm required a writable cache, supplied with `--cache /workspace/deepcore-evidence/npm-cache`; the default home cache was read-only. Dependency audit commands used a separate tool environment and a writable audit cache.

[Raw test summaries and structured diagnostics](verification-repair/) include final outputs, package versions, exact changed source/configuration SHA-256 hashes, independent-market-test results, dependency findings, and command receipts. The readiness manifest uses **synthetic local run ID 1**, explicitly labeled `local-synthetic-verification`; it does not represent a hosted GitHub run. Its source commit is the parent revision, with the tested working-tree bytes identified by `source-files-sha256.json`. Passing synthetic checks do not certify production infrastructure or recovery.

## Remaining blocks

- **Hosted release gates and PR association:** the previously inspected run `48954548311`, job `150569341962`, had zero executed steps and a billing-lock annotation. After the repair push, hosted runs **52137819350 (CI), 52137819375 (ledger), 52137819371 (runtime), and 52137819477 (VSIX packaging)** completed successfully for `723ae70`; actual job/step summaries are retained in `github-repair-runs.json`. Billing therefore did not prevent these four repair-commit runs. Hosted security/CodeQL, production-gate, and readiness-preflight results for this commit are not yet confirmed. Both Git and the branch-ref API confirm the pushed repair SHA, while the PR API still reports its prior head `b1c72c2`; PR-head association remains unconfirmed. GitHub Dependabot alert details returned HTTP 403; no account or permission changes were attempted.
- **Extension toolchain:** the 12 npm audit findings above remain open after the supported remediation attempt. The current dependency graph and findings are recorded for review.
- **Deployment:** the Pages workflow has no reviewed public-site artifact and now requires a separate manual action. No deployment was attempted. Live infrastructure, production HSM/KMS custody, external recovery drills, independent security review, and production observability evidence remain absent.
- **Missing implementations:** an execution-DAG verifier and QSI stability calculations still have no executable implementation in this checkout. Neither was fabricated or reported as tested. Bitcoin/Lightning/Liquid, distributed network operation, BLS, and formal model/proof tooling remain outside the executed reference suites.
- **Empire:** its review/cost-policy skills were consulted. The router script was not installed in this workspace and no OpenRouter environment credential was configured. No external model was called, no source was sent to a model, and no external-model cost was incurred; all repairs and verification were performed locally by Codex.

**Release decision:** the reproduced functional test failures are cleared locally. Production certification and a claim that all security findings are resolved remain blocked by the explicit items above. Review the draft PR; do not merge or deploy solely on these local results.
