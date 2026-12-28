# Advisory CLI dependency isolation

The subsequent [Pillow backport review](DEEPCORE-PILLOW-BACKPORT-REPORT.md) validates a local candidate while leaving the default UI dependency configuration unchanged.

The optional UI's Pillow advisory still has no published patched version. Pillow 13.0.0 remains the newest registry release checked during this follow-up. This change provides a clean CLI installation path without removing or disguising the full UI's finding.

## Change

`AI/deepcore-hf-agent/requirements-cli.txt` now contains the MCP transport, HTTP client, JSON Schema validation, and optional summary SDK dependencies. The existing `requirements.txt` includes that file plus Gradio, preserving the Hugging Face Space's complete UI dependency set. The Space upload instructions now include both requirement files.

CLI previews and offline tests use the smaller file in a new virtual environment. Existing environments must not be assumed clean merely because a smaller requirements file was installed: pip does not remove already installed UI packages. The new CI job therefore creates a fresh environment, asserts that Gradio and Pillow are absent, runs the offline tests and presence-only health check, and audits the actual installed packages using a separate audit-tool environment.

## Actual results

| Check | Result |
| --- | --- |
| Clean CLI environment installation with patched pip | Succeeded |
| Installed package boundary | **Gradio absent; Pillow absent** |
| MCP Client, HTTP transport and httpx2 imports | Passed |
| Offline agent tests in clean environment | **6 passed** |
| CLI health command | Exit 0; credential presence only, no values |
| `pip check` in clean environment | No broken requirements |
| Audit of all packages installed in clean CLI environment | **No known vulnerabilities found** |
| Complete UI requirements resolution (`pip install --dry-run`) | Exit 0; include file resolves |
| Root regression suite | **310 passed; 15 subtests passed** |
| New CI job YAML parsing | Passed |
| Hosted DeepCore CI at `c1cc43d` | Main verification and isolated advisory CLI jobs both passed (`52204396197`) |
| Hosted runtime verification at `c1cc43d` | Passed (`52204396155`) |
| Repository custody preflight and whitespace check | Passed |

[Verification evidence](verification-cli/) includes the actual installed package versions, negative dependency-boundary checks, test summaries, health output, and audit result. No external CMC or OpenAI call was performed. UI resolution is not UI execution or deployment.

## Reproduction

Create a **new** virtual environment, then use its Python executable:

```sh
python -m venv .venv-cli
.venv-cli/bin/python -m pip install --upgrade 'pip>=26.2'
.venv-cli/bin/python -m pip install -r AI/deepcore-hf-agent/requirements-cli.txt
.venv-cli/bin/python -m pip check
.venv-cli/bin/python -m unittest discover -s AI/deepcore-hf-agent/tests -v
.venv-cli/bin/python AI/deepcore-hf-agent/agent.py --health
```

The recorded audit used a separate pip-audit installation with `--path` pointing at the clean environment's `lib/python3.12/site-packages`. It does not substitute a root-requirements-only audit for the installed graph.

## Remaining limits

The full Gradio UI still has the Pillow 13.0.0 advisory **CVE-2026-137940**, with no patched version advertised. It has not been suppressed, made an expected failure, or claimed fixed. The CLI no longer needs that dependency; the UI still needs upstream remediation or a separately reviewed replacement.

Live endpoint integration, production custody/infrastructure/recovery evidence, and production certification remain unverified. Nothing was merged or deployed. Draft PR #63 remains the review location. Actual hosted job and step summaries are retained in [hosted-runs.json](verification-cli/hosted-runs.json). The installed CLI audit covered 37 distributions with no skipped package records. These results do not claim that the complete UI dependency graph is clear.
