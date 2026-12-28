#!/usr/bin/env python3
"""Build a local Pillow backport candidate; never publish or change app dependencies.

Only CPython 3.12 on Linux x86_64 is supported. The original Pillow core and
license files remain intact; only the matching ImageMath extension is rebuilt.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import urllib.request
import venv
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

FIX = "f1d7ae17507a9131ee5f7599dd045a6ef4d40e08"
SDIST_HASH = "cdcd1ba258178f7356d74170c9a81ba4eab6a5d55748bc402a5a2a6fe6be3510"
BASE_WHEEL = "pillow-13.0.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl"
WHEEL_HASH = "42d63be3af4f9b951b199b0a9d23365d37ab14687e6d77b74940432c8515c4ca"
PATCHES = {
    "src/_imagingmath.c": "2e588440fe12636b5d6b1f4d9cf8e5755c2a0bd3835d132b798f51b5b09282f1",
    "Tests/test_imagemath_lambda_eval.py": "5ecebf6989587d3d7014444b60f39cea78c7d0b5c8e645805bafba73d69bd47c",
}
VERSION = "13.0.0+deepcore.1"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "DeepCore-backport-review"})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read(70 * 1024 * 1024 + 1)
    if len(data) > 70 * 1024 * 1024:
        raise ValueError("download exceeded review size limit")
    return data


def run(args: list[str], cwd: Path, log: Path) -> None:
    result = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=600)
    log.write_text(result.stdout)
    if result.returncode:
        raise RuntimeError(f"command failed; inspect {log.name}")


def repack(base: Path, target: Path, extension: bytes, provenance: dict) -> None:
    old = "pillow-13.0.0.dist-info/"
    new = f"pillow-{VERSION}.dist-info/"
    with ZipFile(base) as archive:
        files = {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}
    files = {(name.replace(old, new, 1) if name.startswith(old) else name): data
             for name, data in files.items()}
    module = "PIL/_imagingmath" + sysconfig.get_config_var("EXT_SUFFIX")
    if module not in files:
        raise ValueError("base wheel does not match the requested Python ABI")
    files[module] = extension
    metadata = new + "METADATA"
    if b"Version: 13.0.0\n" not in files[metadata]:
        raise ValueError("unexpected base distribution version")
    files[metadata] = files[metadata].replace(b"Version: 13.0.0\n", f"Version: {VERSION}\n".encode(), 1)
    # PIL.__version__ stays 13.0.0 to match the untouched core's ABI check.
    files[new + "WHEEL"] = ("Wheel-Version: 1.0\nGenerator: deepcore-backport-review\n"
                            "Root-Is-Purelib: false\nTag: cp312-cp312-linux_x86_64\n").encode()
    files[new + "deepcore-backport.json"] = (json.dumps(provenance, indent=2) + "\n").encode()
    for suffix in ("RECORD", "RECORD.jws", "RECORD.p7s"):
        files.pop(new + suffix, None)
    records = io.StringIO(newline="")
    writer = csv.writer(records, lineterminator="\n")
    for name, data in sorted(files.items()):
        value = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        writer.writerow([name, "sha256=" + value, len(data)])
    writer.writerow([new + "RECORD", "", ""])
    files[new + "RECORD"] = records.getvalue().encode()
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)


def build(work: Path) -> Path:
    if work.is_relative_to(Path(__file__).resolve().parents[2]):
        raise RuntimeError("review directory must be outside the repository checkout")
    if (sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12)
            or sys.platform != "linux" or platform.machine() != "x86_64"
            or sysconfig.get_config_var("Py_DEBUG")):
        raise RuntimeError("review target requires non-debug CPython 3.12 on Linux x86_64")
    if not shutil.which("cc") or not (Path(sysconfig.get_paths()["include"]) / "Python.h").is_file():
        raise RuntimeError("a C compiler and matching Python headers are required")
    work.mkdir(parents=True, exist_ok=False)  # Never overwrite an existing review.
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    metadata = json.loads(fetch("https://pypi.org/pypi/pillow/13.0.0/json"))
    for name, expected in (("pillow-13.0.0.tar.gz", SDIST_HASH), (BASE_WHEEL, WHEEL_HASH)):
        item = next(x for x in metadata["urls"] if x["filename"] == name)
        if item["digests"]["sha256"] != expected:
            raise ValueError("registry source hash differs from reviewed input")
        data = fetch(item["url"])
        if digest(data) != expected:
            raise ValueError("download hash mismatch")
        (work / name).write_bytes(data)
    commit = json.loads(fetch(f"https://api.github.com/repos/python-pillow/Pillow/commits/{FIX}"))
    if commit["sha"] != FIX or not commit["commit"]["verification"]["verified"]:
        raise ValueError("upstream fix identity or GitHub signature verification changed")
    with tarfile.open(work / "pillow-13.0.0.tar.gz") as archive:
        archive.extractall(work, filter="data")
    source = work / "pillow-13.0.0"
    for index, (name, expected) in enumerate(PATCHES.items()):
        patch = next(x for x in commit["files"] if x["filename"] == name)["patch"]
        data = f"--- a/{name}\n+++ b/{name}\n{patch}\n".encode()
        if digest(data) != expected:
            raise ValueError("upstream patch differs from reviewed input")
        path = work / f"upstream-{index}.patch"
        path.write_bytes(data)
        run(["git", "apply", "--check", str(path)], source, work / f"patch-{index}-check.txt")
        run(["git", "apply", str(path)], source, work / f"patch-{index}-apply.txt")
    venv.EnvBuilder(with_pip=True).create(work / "test-venv")
    python = str(work / "test-venv/bin/python")
    run([python, "-m", "pip", "install", "--upgrade", "pip>=26.2"], work, work / "bootstrap.txt")
    run([python, "-m", "pip", "install", str(work / BASE_WHEEL), "pytest>=9.0.3,<10"],
        work, work / "install.txt")
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    extension = work / ("_imagingmath" + suffix)
    run(["cc", "-shared", "-fPIC", "-O2", "-I" + sysconfig.get_paths()["include"],
         "-I" + str(source / "src"), str(source / "src/_imagingmath.c"),
         "-o", str(extension), "-lm"], work, work / "compile.txt")
    provenance = {"base_version": "13.0.0", "distribution_version": VERSION,
                  "runtime_base_version": "13.0.0", "base_sdist_sha256": SDIST_HASH,
                  "base_wheel_sha256": WHEEL_HASH, "upstream_fix_commit": FIX,
                  "patches_sha256": PATCHES, "github_verified_signature": True,
                  "official_pillow_release": False, "platform_scope": "tested CPython 3.12 Linux x86_64 only"}
    wheel = work / f"pillow-{VERSION}-cp312-cp312-linux_x86_64.whl"
    repack(work / BASE_WHEEL, wheel, extension.read_bytes(), provenance)
    run([python, "-m", "pip", "install", "--force-reinstall", "--no-deps", str(wheel)],
        work, work / "candidate-install.txt")
    run([python, "-m", "pytest", "-c", "/dev/null", "Tests/test_imagemath_lambda_eval.py", "-q"],
        source, work / "upstream-tests.txt")
    run([python, "-m", "pip", "check"], work, work / "pip-check.txt")
    provenance["candidate_wheel_sha256"] = digest(wheel.read_bytes())
    provenance["validation"] = "upstream ImageMath tests and pip check passed; not production certification"
    (work / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    return wheel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", required=True, type=Path,
                        help="new, nonexistent review directory outside the checkout")
    args = parser.parse_args()
    artifact = build(args.work_dir.resolve())
    print(f"Review candidate built: {artifact}")
    print("Not published, not an official Pillow release, and not wired into application requirements.")
