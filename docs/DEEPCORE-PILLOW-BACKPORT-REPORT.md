# Pillow backport review candidate

**A minimal backport candidate builds and passes the upstream regression suite. It has not been published or adopted by the application.** The default Gradio UI's dependency advisory remains open pending a reviewed release strategy.

## Upstream evidence

Pillow 13.0.0 is the newest published release found, including a prerelease search. GitHub advisory `GHSA-rr9w-vmjp-9cg9` / `CVE-2026-137940` lists versions through 13.0.0 as affected and reports no patched release.

The advisory references upstream PR `python-pillow/Pillow#10641` and fix commit `f1d7ae17507a9131ee5f7599dd045a6ef4d40e08`. GitHub reports the commit signature as verified and the PR as merged. The commit is 461 commits ahead of the 13.0.0 tag and identifies itself as 13.1.0.dev0. No application dependency was switched to that development tree.

## Candidate build

[The review builder](../SECURITY/dependency-backports/build_pillow_review.py) pins the published source and matching official CPython 3.12 wheel by SHA-256. It checks the upstream commit identity and GitHub-reported signature verification, then checks the exact source/test patch hashes before applying them to 13.0.0.

It rebuilds only the matching ImageMath extension against Python headers. The rest of the official wheel's native codec binaries and license files are preserved. This avoids requiring replacement JPEG system development packages; no system package was installed or changed.

The output distribution is labeled `13.0.0+deepcore.1`, with embedded provenance, regenerated wheel records and a Linux-specific platform tag. Runtime `PIL.__version__` stays at the 13.0.0 ABI base used by its untouched core. It is a custom review build, not an official Pillow release or a portable manylinux wheel. Validation is limited to the selected CPython 3.12 Linux x86_64 workspace.

## Actual validation

| Check | Result |
| --- | --- |
| Official source/wheel hashes | Matched reviewed PyPI inputs |
| C fix and regression-test patches | Applied cleanly; hashes matched |
| Rebuilt extension | Compiled successfully |
| Custom wheel installation | Succeeded |
| Upstream ImageMath suite after custom-wheel installation, including the added regression | **26 passed** |
| Candidate environment `pip check` | Passed |
| Existing full Gradio requirements installed with candidate retained | Succeeded |
| Existing Gradio app construction with candidate | Passed; analytics disabled; no listener or external preview started |
| Full UI environment `pip check` | Passed |
| Project regression suite | **310 passed; 15 subtests passed** |
| Review-builder syntax | Passed |
| Registry-based audit | **Incomplete: custom Pillow version skipped as unpublished** |

The builder was executed end to end in a fresh directory. A separate exploratory build also passed the same 26 tests. No unpatched-crash demonstration, production interaction, external model call, or private-key operation was performed.

The audit's skipped package is recorded in [audit-limitation.json](verification-pillow-backport/audit-limitation.json). An unpublished local version cannot be called a clean registry audit. This evidence supports review of this specific backport; it does not resolve every dependency or production-certification requirement.

## Reproduction and artifact

```sh
python SECURITY/dependency-backports/build_pillow_review.py \
  --work-dir /workspace/pillow-review-new
```

The directory must not already exist and must be outside this checkout. The script requires the tested Python/OS/architecture, a C compiler, matching Python headers, and Git. It does not overwrite an existing environment or publish anything. Candidate artifacts and downloads stay outside Git; wheel files are ignored by the repository.

The executed build produced `pillow-13.0.0+deepcore.1-cp312-cp312-linux_x86_64.whl` with SHA-256 `2989a66af8ab13f05ec6f8c27ad277af43ca1657e058ef9dac94a2c65bbb70cb`. Exact pinned inputs and actual test/build outputs are retained under [verification-pillow-backport](verification-pillow-backport/).

## Pending release choice

The application and Space requirements remain unchanged. Using this candidate would introduce maintenance and distribution responsibilities for a custom native dependency. The next choice is to prepare a reviewed UI build using this backport, keep the full UI blocked pending an official patched release, or replace the Gradio UI dependency. No choice is inferred from elapsed time or passing tests.

The CLI's clean dependency environment remains available independently. Nothing was merged, published, deployed, or reported production-ready.
