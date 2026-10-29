"""Bounded clean source export; fresh-install mode is a separate guarded step."""

import argparse
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]

CHECK = r'''
import contextlib, io, json, pathlib, runpy, socket, sys, unittest
root=pathlib.Path(sys.argv[1])
sys.path.insert(0,str(root))
if sys.argv[2] == "export":
    sys.path.insert(0,str(root/"src"))
    sys.path.insert(0,sys.argv[3])
import evaluation_lab, research_contracts
if sys.argv[2] == "export":
    assert pathlib.Path(evaluation_lab.__file__).is_relative_to(root)
else:
    assert pathlib.Path(evaluation_lab.__file__).is_relative_to(pathlib.Path(sys.prefix))
    assert pathlib.Path(research_contracts.__file__).is_relative_to(pathlib.Path(sys.prefix))
def denied(*args,**kwargs):
    raise RuntimeError("Network disabled during offline reproduction")
socket.socket=denied
socket.create_connection=denied
tests=unittest.defaultTestLoader.discover(str(root/"tests/unit"))
result=unittest.TextTestRunner(stream=io.StringIO()).run(tests)
assert result.wasSuccessful(), (result.failures,result.errors)
sys.argv=[str(root/"scripts/verify.py")]
capture=io.StringIO()
with contextlib.redirect_stdout(capture):
    runpy.run_path(str(root/"scripts/verify.py"),run_name="__main__")
verification=json.loads(capture.getvalue())
sys.argv=["evaluation-lab","validate","fixtures/known-bundle.json.gz","--root",str(root)]
with contextlib.redirect_stdout(io.StringIO()):
    try:
        runpy.run_module("evaluation_lab",run_name="__main__")
    except SystemExit as exc:
        assert exc.code==0
print(json.dumps({"status":"PASS","tests":result.testsRun,"verification":verification,
 "mode":sys.argv[0],"network":"disabled","python":sys.version,
 "package_from_fresh_install":not pathlib.Path(evaluation_lab.__file__).is_relative_to(root)}))
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--contracts-src", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--fresh-python", type=Path, help="Interpreter of a separately created guarded fresh installation")
    args = parser.parse_args()
    if args.receipt.exists():
        raise ValueError("Preserve prior receipts")
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT).strip():
        raise ValueError("Commit tracked source before verification")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    archive = subprocess.check_output(["git", "archive", "HEAD"], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="ai01-source-export-") as name:
        export = Path(name) / "export"
        export.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(export, filter="data")
        python = str(args.fresh_python) if args.fresh_python else sys.executable
        mode = "install" if args.fresh_python else "export"
        completed = subprocess.run([python, "-I", "-c", CHECK, str(export), mode, str(args.contracts_src.resolve())],
                                   capture_output=True, text=True)
        if completed.returncode:
            raise RuntimeError(completed.stderr or completed.stdout)
        receipt = json.loads(completed.stdout)
    receipt.update({"source_revision": revision, "mode": mode,
                    "dependency_installation_proven": args.fresh_python is not None})
    args.receipt.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
