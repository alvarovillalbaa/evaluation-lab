"""Strict, canonical JSON and explicit-root local file access."""

import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result


def loads(data):
    def invalid(value):
        raise ValueError("non-finite JSON number: " + value)
    value = json.loads(data, object_pairs_hook=_pairs, parse_constant=invalid)
    canonical(value)
    return value


def load(path):
    path = Path(path)
    data = path.read_bytes()
    return loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def write(path, value):
    path = Path(path)
    if path.exists():
        raise ValueError("refusing to overwrite evidence: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical(value) + b"\n"
    path.write_bytes(gzip.compress(data, mtime=0) if path.suffix == ".gz" else data)


def local_file(root, locator):
    if not isinstance(locator, str) or not locator:
        raise ValueError("expected a relative file locator")
    parsed = urlsplit(locator)
    path = PurePosixPath(locator)
    if (parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or path.is_absolute()
            or ".." in path.parts or "\\" in locator or "%" in locator or "\x00" in locator):
        raise ValueError("unauthorized file locator")
    root = Path(root).resolve(strict=True)
    target = (root / locator).resolve(strict=True)
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError("file escapes the explicit root or is not regular")
    return target
