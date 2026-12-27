#!/usr/bin/env python3
"""DeepCore cryptographic key-custody preflight.

This checker validates repository custody boundaries without loading, generating,
or printing real private keys. Production key custody must be performed by the
approved HSM/KMS or isolated signing environment and evidenced separately.
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
FORBIDDEN_NAME = re.compile(r"(^|/)(\.env($|\.)|.*\.(pem|key|p12|pfx|jks)$|secrets/|credentials/|wallets/)", re.I)
SENSITIVE_NAME = r"(?:[a-z0-9]+[_-])*(?:api[_-]?key|(?:secret[_-]?)?access[_-]?key|secret|private[_-]?key|password|token)"
# Match literal values, not calls such as private_key = Ed25519PrivateKey.generate().
SECRET_VALUE = re.compile(
    rf"\b{SENSITIVE_NAME}\b['\"]?\s*[:=]\s*b?(?P<quote>['\"])(?P<value>[^'\"\r\n]{{16,}})(?P=quote)",
    re.I,
)
ENV_ASSIGNMENT = re.compile(rf"^\s*{SENSITIVE_NAME}\s*=\s*(.*?)\s*$", re.I)
PRIVATE_KEY_HEADER = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----")


def inspect_content(relative: str, text: str) -> list[str]:
    """Return finding categories only; never include matching values.

    This is a repository preflight heuristic, not a complete secret scanner.
    Empty .env.example credential slots are permitted; populated slots are not.
    """
    findings = []
    if PRIVATE_KEY_HEADER.search(text):
        findings.append("private key material")
    if any(SECRET_VALUE.finditer(text)):
        findings.append("possible embedded secret literal")
    if pathlib.PurePosixPath(relative).name == ".env.example":
        for line in text.splitlines():
            match = ENV_ASSIGNMENT.fullmatch(line)
            if match and match.group(1).strip("'\""):
                findings.append("populated example credential slot")
                break
    return findings


def forbidden_path(relative: str) -> bool:
    # Only this exact template name is exempt from the path rule. Its content
    # still passes the checks above, including empty credential slots.
    if pathlib.PurePosixPath(relative).name == ".env.example":
        relative = str(pathlib.PurePosixPath(relative).with_name("example-template"))
    return bool(FORBIDDEN_NAME.search(relative))


def main() -> int:
    failures: list[str] = []
    gitignore = ROOT / ".gitignore"

    if not gitignore.is_file():
        failures.append(".gitignore missing")
    else:
        text = gitignore.read_text(encoding="utf-8")
        for required in (".env", "*.pem", "*.key", "secrets/", "credentials/", "wallets/"):
            if required not in text:
                failures.append(f".gitignore does not explicitly cover {required}")

    tracked = []
    git_dir = ROOT / ".git"
    if git_dir.exists():
        import subprocess
        result = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files"],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            tracked = result.stdout.splitlines()
            for path in tracked:
                if forbidden_path(path):
                    failures.append(f"forbidden credential/key path tracked: {path}")
                file_path = ROOT / path
                if file_path.is_symlink():
                    failures.append(f"tracked symlink requires explicit custody review: {path}")
                    continue
                if file_path.is_file():
                    try:
                        sample = file_path.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        failures.append(f"unable to inspect tracked file: {path}")
                        continue
                    for finding in inspect_content(path, sample):
                        failures.append(f"{finding} in tracked file: {path}")
                else:
                    failures.append(f"tracked file is unavailable for inspection: {path}")
        else:
            failures.append("unable to enumerate tracked files")
    else:
        failures.append("Git checkout is required to inspect tracked files")

    print("KEY_CUSTODY_PREFLIGHT=" + ("PASS" if not failures else "FAIL"))
    print("SCOPE=repository custody-boundary preflight")
    print("PRIVATE_KEYS=not loaded, generated, printed, or stored by this checker")
    if failures:
        for failure in failures:
            print("FAILURE=" + failure)
        return 1

    print("RESULT=no forbidden tracked key/credential paths or obvious embedded secret patterns detected")
    print("NOTE=HSM/KMS custody, access policy, signing ceremony, rotation, recovery, and production authorization require environment-specific evidence")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
