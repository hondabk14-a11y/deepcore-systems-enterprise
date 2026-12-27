"""Repository preflight regressions; all suspicious values are synthetic."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess

import pytest

PATH = Path(__file__).resolve().parents[1] / "PRODUCTION-READINESS-GATES/key-custody-check.py"
SPEC = importlib.util.spec_from_file_location("custody_check", PATH)
custody = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(custody)


@pytest.mark.parametrize("relative", [
    ".env", "app/.env.prod", "signer.key", "app/key.pem", "credentials/info.txt",
    "wallets/backup.txt", "secrets/.env.example",
])
def test_forbidden_paths_remain_blocked(relative):
    assert custody.forbidden_path(relative)


def test_empty_example_slots_are_allowed_without_exempting_real_values():
    assert not custody.forbidden_path("app/.env.example")
    assert not custody.inspect_content(".env.example", "OPENAI_API_KEY=\n")
    assert custody.inspect_content(".env.example", "OPENAI_API_KEY=populated\n")


def test_method_calls_are_not_secret_literals():
    assert not custody.inspect_content("code.py", "private_key = Ed25519PrivateKey.generate()")


@pytest.mark.parametrize("name", ["api_key", "OPENAI_API_KEY", "AWS_SECRET_ACCESS_KEY",
                                 "private_key", "password", "token"])
def test_quoted_secret_literals_are_detected_without_disclosing_value(name):
    value = "unit" * 8
    findings = custody.inspect_content("fixture.py", f'{name} = "{value}"')
    assert findings
    assert value not in str(findings)


def test_private_key_header_is_detected_independently_of_variable_name():
    header = "-----BEGIN " + "RSA PRIVATE " + "KEY-----"
    assert custody.inspect_content("notes.txt", header)


def test_main_checks_tracked_content_and_fails_closed_on_git_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(custody, "ROOT", tmp_path)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text(".env\n*.pem\n*.key\nsecrets/\ncredentials/\nwallets/\n")
    template = tmp_path / ".env.example"
    template.write_text("OPENAI_API_KEY=\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-f", ".gitignore", ".env.example"], check=True)
    assert custody.main() == 0
    value = "unit" * 8
    template.write_text(f"OPENAI_API_KEY={value}\n")
    assert custody.main() == 1
    assert value not in capsys.readouterr().out
    template.unlink()
    assert custody.main() == 1
    template.write_text("OPENAI_API_KEY=\n")
    (tmp_path / "linked-template").symlink_to(template)
    subprocess.run(["git", "-C", str(tmp_path), "add", "linked-template"], check=True)
    assert custody.main() == 1
    monkeypatch.setattr(subprocess, "run",
                        lambda *a, **kw: subprocess.CompletedProcess(a, 1, "", "denied"))
    assert custody.main() == 1
