# Dependency backport review tools

These tools produce local review artifacts. They do not publish packages,
change application requirements, merge a PR, or deploy a service.

## Pillow CVE-2026-137940 candidate

Pillow 13.0.0 is still the latest published release checked here. The advisory
references the GitHub-verified upstream fix commit
`f1d7ae17507a9131ee5f7599dd045a6ef4d40e08`, but that commit is 461 commits past
the release. The builder applies only its C change and regression-test change
to the hash-pinned 13.0.0 source.

Run with non-debug CPython 3.12 on Linux x86_64, matching Python headers, `cc`,
and Git:

```sh
python SECURITY/dependency-backports/build_pillow_review.py \
  --work-dir /workspace/pillow-review-new
```

The work directory must be new and outside this checkout. The tool verifies
source/wheel SHA-256 hashes, verifies the expected upstream commit and patch
identities, creates an isolated test environment, rebuilds only `_imagingmath`,
and preserves the other official 13.0.0 binaries and license files. It packages
a custom `13.0.0+deepcore.1` wheel, installs that wheel, runs the upstream
ImageMath suite including the fix's regression test, and checks dependencies.
Core dumps are disabled in the review process.

The wheel uses a Linux platform tag, not the original manylinux tags. It has
only been tested in the selected workspace. Runtime `PIL.__version__` stays at
13.0.0 for compatibility with the untouched core's ABI check; the distribution
metadata and embedded provenance identify the custom build. It is not an
official Pillow release and does not retain any original wheel signature.

Registry-based auditors cannot fully audit the unpublished local version.
Its skipped audit record must remain visible; it must not be called an
all-clear package audit. Production use requires review of the backport,
build provenance, target platform, distribution method, and downstream UI.

See [the backport report](../../docs/DEEPCORE-PILLOW-BACKPORT-REPORT.md) for
actual validation results. The normal UI requirements remain unchanged.
