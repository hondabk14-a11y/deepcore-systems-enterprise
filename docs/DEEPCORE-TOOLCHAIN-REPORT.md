# DeepCore toolchain follow-up

See [the CLI isolation follow-up](DEEPCORE-CLI-ISOLATION-REPORT.md) for a clean CLI install/audit path that excludes the optional UI and its unresolved Pillow dependency.

**The 12 extension-toolchain advisories are resolved: fresh npm audits report zero findings.** One newly audited optional UI dependency advisory remains without an advertised patched release. Production remains NOT CERTIFIED.

PR #54 was merged outside this execution. This work starts from merged main commit `bb02508b6970b954307ea36f6ed348dc6e32c1d2` on a new branch, `feat/deepcore-toolchain-remediation`. The merged baseline contains the separate fix that leaves CodeQL analysis under GitHub default setup instead of uploading a conflicting advanced-setup result.

## Changes

- Upgrade the VSIX build tool from VSCE 3 to VSCE 4.1.1. The newer tool removes the vulnerable HTML/CSS/glob dependency chain.
- Scope a minimatch 11.0.28 override specifically to VSCE. Its declared 10.x matcher still has an advisory; the patched matcher preserves the CommonJS `minimatch` function that VSCE uses. The lockfile records the tested graph. This compatibility override should be reviewed and removed when VSCE adopts a patched dependency itself.
- Add two tests that invoke VSCE's actual CLI on temporary, empty fixtures. They verify nested sensitive-file exclusions, required public assets, dot files, and ignore negation. They do not reproduce an exploit or use real credential material.
- Exclude nested environment files, key/certificate files, custody directories, and packaging tests from the VSIX. The final archive contains only its two VSIX metadata entries and extension.js, package.json, and README.
- Make extension CI run both the packaging tests and `npm audit --audit-level=low` before building its artifact. No advisory is ignored or suppressed.
- Require patched pip (`>=26.2`) in the five dependency-installing Python workflows and document that bootstrap for the optional agent. The installed workspace pip was upgraded from 25.0.1 to 26.3.1.

## Executed verification

| Command/check | Actual result |
| --- | --- |
| Extension `npm ci` | Exit 0 |
| Extension `npm test` after clean installation | **2 passed** |
| Extension `npm audit --audit-level=low` and JSON audit | **0 vulnerabilities**, exit 0 |
| Extension `npm run package` | Exit 0; final VSIX opened and validated |
| Bridge npm audit | **0 vulnerabilities** |
| Root `python -m pytest -q --tb=no` | **310 passed; 15 subtests passed** |
| Ledger unittest discovery | **98 passed** |
| Three explicit readiness unittest files | **11 passed** |
| Node local-inference health tests | **4 passed** |
| Patched pip bootstrap and `pip check` | Exit 0; no broken requirements |
| Full installed Python graph audit after pip upgrade | **1 advisory in Pillow**, exit 1 |
| Repository custody preflight | Exit 0 |
| Workflow YAML parsing and JavaScript syntax | Passed |
| `git diff --check` | Passed |

The full installed-Python audit expands the previous root/ledger-only audit to include the optional Gradio/MCP stack. It initially found advisory entries in the bundled pip and Pillow. Upgrading pip clears its findings. **Pillow 13.0.0, CVE-2026-137940, remains flagged; the audit feed provides no patched version.** No ignore rule, unsupported downgrade, or vendor-library workaround was added. The Gradio app has text/JSON controls and no direct Pillow calls, but this is not a claim that the dependency is harmless or production-certified. The optional UI needs upstream remediation or a separately reviewed dependency change before its complete audit can pass.

The audit outputs are summarized without reproducing advisory exploit details. They describe the packages installed in this workspace and current registry data, not every production image or host.

## Hosted gates

The merged main commit `bb02508` has successful hosted **DeepCore CI, Runtime Verification, Ledger Tests, Security Gate, Production Gate, Readiness Preflight, and VS Code Extension Package** runs. Run IDs and links are preserved in [merged-baseline-runs.json](verification-toolchain/merged-baseline-runs.json). This resolves the prior uncertainty about hosted release-gate execution and PR #54's head association. These baseline results are separate from results for the new branch.

The new branch's hosted results will be inspected after its PR is created. No pre-existing run is relabeled as a pass for unexecuted changes. A successful repository production gate still reports production certification as NOT CERTIFIED.

## Reproduction

With Node 24, from `AI/deepcore-ai-bridge/vscode-extension`:

```sh
npm ci
npm test
npm audit --audit-level=low
npm run package
```

In this Cloud workspace, npm used the writable cache `/workspace/deepcore-evidence/npm-cache`. Equivalent commands used `npm --cache PATH ...`; no proxy or authentication protections were changed.

From repository root:

```sh
.venv/bin/python -m pip install --upgrade 'pip>=26.2' -r requirements.txt
.venv/bin/python -m pytest -q --tb=no
.venv/bin/python -m unittest discover -s CORE/event-sourced-ledger -p 'test_*.py'
.venv/bin/python -m unittest PRODUCTION-READINESS-GATES/test-readiness-evidence-event.py PRODUCTION-READINESS-GATES/test-record-readiness-evidence.py PRODUCTION-READINESS-GATES/test-write-readiness-ssil-audit-record.py
node --test AI/deepcore-ai-bridge/test-local-inference-health-check.mjs
```

For the expanded audit, the separate pip-audit environment used `--path .venv/lib/python3.12/site-packages` and a writable cache. [Verification evidence](verification-toolchain/) contains actual command summaries, dependency findings, matcher versions, VSIX contents, and archive SHA-256.

## Remaining limits

- The optional UI's unpatched Pillow advisory is open. The extension and bridge npm audit findings are cleared.
- Live infrastructure, HSM/KMS custody, operational recovery, and independent production approval still require real environment-specific evidence. None was invented, and no deployment or merge was performed here.
- Execution-DAG and QSI stability implementations remain absent from the checkout. Architecture descriptions are not executable tests; implementing a new subsystem without its acceptance contract is outside this repair.
- Local verification used the attached Cloud workspace, not the unavailable UUID originally requested.

The fixes remain on a separate review branch. No production-readiness claim follows merely from passing unit tests or repository gates.
