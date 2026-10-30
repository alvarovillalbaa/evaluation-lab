# Fresh-install reproduction gate

The existing clean-export receipt proves source/CLI/test replay with networking
disabled. It deliberately does not prove package installation. M5 is now passed
by the separate [fresh-install receipt](fresh-install.json), which records 17
passing tests and full replay from a new venv with installed wheels.

With the existing Python 3.12 build environment and the real Storage Guard:

```sh
python scripts/check_fresh_install.py \
  --contracts-repo ../research-contracts \
  --storage-guard "$HOME/Library/Application Support/LocalStorageGuard/storage_guard.py" \
  --receipt docs/fresh-install.json
```

Run from a committed, clean evaluation-lab checkout. The interpreter needs the
already available pip/setuptools/wheel build tools; it is never modified. The
helper first requires the actual storage preflight to pass. It then exports
only committed sources into a task-owned temporary directory, builds both
project wheels there, downloads the five pinned public dependency wheels and
creates a venv without system site packages. Installation uses only that local
wheelhouse with --no-index. No source checkout, global cache or shared dependency
environment is modified.

The fresh interpreter must import evaluation-lab and research-contracts from its
own installed site packages. With networking disabled it runs all tests, the CLI
and full published scorecard/contract replay. The receipt records wheel hashes
and the pinned FND-01 source revision. Exports, wheelhouse and venv are removed
after the subprocesses finish. No provider credentials, service, database or
production action is involved.

The 0.05 GiB estimate covers the measured small dependency footprint, source
exports and build products; the default reserve remains 30 GiB.
An unsuccessful preflight stops before any export, download or environment.
Do not replace the real preflight with a stub or create an environment while it
fails. The negative unit fixture checks rejection only and cannot install.

The user subsequently approved an exception for this task: “Apruebo. No hace
falta 30.1GiB. Hazlo.” The helper keeps its default 30 GiB reserve; this one M5
invocation can use --reserve-gib 1 with --reserve-authorization recording that
approval. It still runs the real preflight, retains a small free-space floor
and writes the authorization into the installation receipt. No global policy
or shared environment is changed.

When pip cannot reach the index but verified wheel files are available, pass
--dependency-wheels pointing to a task-owned directory with sources.json.
That manifest records each filename, pinned version, PyPI metadata URL and
SHA-256; the helper verifies every hash before copying a wheel. Installation
still uses --no-index. The receipt retains this acquisition provenance.

For an authorized clean remote environment with its own approved resource
procedure, install the committed project wheels and pinned dependencies there,
then invoke scripts/verify_release.py with --fresh-python pointing to that
installation. That path must not inherit either repository's src directory or
system site packages. Keep remote-resource authorization separate from local
Storage Guard; no CI or remote provisioning is configured by this repository.
