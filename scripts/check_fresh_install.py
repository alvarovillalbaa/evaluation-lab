"""Guarded, disposable wheel installation and offline M5 reproduction.

Run with an existing build-capable interpreter. Neither source checkout nor the
interpreter's dependency environment is modified. Downloads have no shared cache.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def execute(command, **kwargs):
    subprocess.run([str(part) for part in command], check=True, **kwargs)


def export(repository, revision, destination):
    data = subprocess.check_output(["git", "archive", revision], cwd=repository)
    destination.mkdir()
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(destination, filter="data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contracts-repo", type=Path, required=True)
    parser.add_argument("--storage-guard", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--reserve-gib", type=float, default=30)
    parser.add_argument("--reserve-authorization", help="Explicit user authorization for a task-scoped reserve below 30 GiB")
    parser.add_argument("--dependency-wheels", type=Path, help="Preverified dependency wheelhouse with sources.json, for offline installation")
    args = parser.parse_args()
    if args.reserve_gib < 0:
        parser.error("reserve must be nonnegative")
    if args.reserve_gib < 30 and not args.reserve_authorization:
        parser.error("a lower reserve requires explicit user authorization")
    # This must precede exports, wheels, downloads and environment creation.
    execute([sys.executable, args.storage_guard, "preflight", "--need-gib", "0.05", "--reserve-gib", args.reserve_gib])
    if args.receipt.exists():
        raise ValueError("Preserve existing verification receipts")
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT).strip():
        raise ValueError("Commit tracked source before verifying the release")
    contracts_revision = subprocess.check_output(
        ["git", "rev-parse", "v0.1.0^{}"], cwd=args.contracts_repo, text=True).strip()
    task_env = dict(os.environ)
    for key in ("PYTHONPATH", "PYTHONHOME", "PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL"):
        task_env.pop(key, None)
    task_env.update(PIP_CONFIG_FILE=os.devnull, PIP_NO_CACHE_DIR="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    pip = [sys.executable, "-m", "pip", "--no-cache-dir"]
    with tempfile.TemporaryDirectory(prefix="ai01-install-check-") as name:
        scratch = Path(name)
        own_source, contracts_source = scratch / "evaluation", scratch / "contracts"
        export(ROOT, "HEAD", own_source)
        export(args.contracts_repo, contracts_revision, contracts_source)
        wheels = scratch / "wheels"
        wheels.mkdir()
        for source in (contracts_source, own_source):
            print("Building task-owned source wheel: " + source.name, flush=True)
            execute([*pip, "wheel", "--no-deps", "--no-build-isolation", "--wheel-dir", wheels, source], env=task_env)
        requirements = [line.strip() for line in (own_source / "requirements.lock").read_text().splitlines()
                        if line.strip() and not line.startswith("research-contracts==")]
        dependency_sources = None
        if args.dependency_wheels:
            dependency_root = args.dependency_wheels.resolve(strict=True)
            dependency_sources = json.loads((dependency_root / "sources.json").read_text())
            for filename, metadata in dependency_sources["files"].items():
                source = (dependency_root / filename).resolve(strict=True)
                if not source.is_relative_to(dependency_root) or Path(filename).name != filename or not filename.endswith(".whl"):
                    raise ValueError("Invalid dependency wheel locator")
                data = source.read_bytes()
                if hashlib.sha256(data).hexdigest() != metadata["sha256"]:
                    raise ValueError("Dependency wheel hash mismatch: " + filename)
                (wheels / filename).write_bytes(data)
            print("Using SHA-256-verified, preloaded dependency wheels", flush=True)
        else:
            print("Downloading only the frozen public dependency wheels", flush=True)
            execute([*pip, "download", "--only-binary=:all:", "--no-deps", "--index-url", "https://pypi.org/simple",
                     "--timeout", "20", "--retries", "1", "--dest", wheels, *requirements], env=task_env)
        fresh = scratch / "venv"
        execute([sys.executable, "-m", "venv", "--without-pip", fresh], env=task_env)
        fresh_python = fresh / "bin/python"
        print("Installing into the isolated disposable environment without network access", flush=True)
        execute([sys.executable, "-m", "pip", "--python", fresh_python, "--no-cache-dir", "install",
                 "--no-index", "--find-links", wheels, "-r", own_source / "requirements.lock", "evaluation-lab==0.1.0"], env=task_env)
        execute([sys.executable, ROOT / "scripts/verify_release.py", "--contracts-src", contracts_source / "src",
                 "--fresh-python", fresh_python, "--receipt", args.receipt], env=task_env, cwd=ROOT)
        receipt = json.loads(args.receipt.read_text())
        receipt["installation"] = {"contracts_revision": contracts_revision,
            "dependency_sources": dependency_sources,
            "wheel_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(wheels.glob("*.whl"))},
            "mode": "Fresh venv, no system site packages; wheel installation with --no-index; networking disabled during replay",
            "temporary_resources": "Only task-owned exports, wheels and venv; removed after subprocesses completed"}
        receipt["storage_preflight"] = {"reserve_gib": args.reserve_gib, "estimated_need_gib": 0.05,
            "authorization": args.reserve_authorization,
            "scope": "This verification invocation only; global storage policy unchanged"}
        args.receipt.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print("Fresh installation receipt: " + str(args.receipt), flush=True)


if __name__ == "__main__":
    main()
