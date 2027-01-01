"""Verify just the 54 named map editor regression inputs or reassemble missing copies privately."""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sqlite3
import struct
import sys
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "terrain/editor/tests/exports.json"


def verify(blob, expected, suffix):
    if hashlib.sha256(blob).hexdigest() != expected:
        raise ValueError("Export digest mismatch")
    if suffix != ".zip":
        return
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        if archive.testzip() is not None:
            raise ValueError("Export member CRC mismatch")


def recover(exports, store, out=None):
    names = json.loads(MANIFEST.read_text(encoding="utf8"))
    if len(names) != 54 or any(not re.fullmatch("[a-f0-9]{64}", v) for v in names.values()):
        raise ValueError("Unexpected test inventory")
    if not store.is_file() or any(Path(str(store) + s).exists() for s in ("-wal", "-journal")):
        raise ValueError("Use a clean, offline copy of the archive database")
    if out is not None:
        out = out.resolve()
        if any(out.is_relative_to(p) for p in (ROOT, exports.resolve(), store.resolve().parent)):
            raise ValueError("Choose a private directory outside the inputs and checkout")
    conn = sqlite3.connect(store.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    conn.execute("PRAGMA query_only=ON")
    conn.execute("PRAGMA temp_store=MEMORY")

    @lru_cache(maxsize=256)
    def part(key):
        row = conn.execute("SELECT digest,z,data FROM piece WHERE id=?", (key,)).fetchone()
        if not row:
            raise ValueError("Missing export fragment")
        digest, zipped, payload = row
        content = zlib.decompress(payload) if zipped else payload
        if hashlib.sha256(content).digest() != digest:
            raise ValueError("Fragment checksum mismatch")
        return content

    seen = {}
    try:
        for name, target in sorted(names.items()):
            entry = PurePosixPath(name)
            if (entry.is_absolute() or ".." in entry.parts or entry.suffix not in (".zip", ".mhset", ".terrain") or
                    ":" in name or "\\" in name or entry.as_posix() != name):
                raise ValueError("Invalid fixture path")
            path = exports / name
            if not path.resolve().is_relative_to(exports.resolve()):
                raise ValueError("Fixture path leaves the input directory")
            if path.is_file():
                content = path.read_bytes()
                source = "original"
            else:
                row = conn.execute(
                    "SELECT p.sha,p.size,f.sequence FROM path p JOIN file f ON p.sha=f.digest "
                    "WHERE p.name=? AND p.sha=?", ("exports/" + name, target)).fetchone()
                if row is None:
                    raise ValueError(f"Missing recovery record for {name}")
                _, length, recipe = row
                content = b"".join(part(piece) for piece, in struct.iter_unpack("<I", recipe))
                if len(content) != length:
                    raise ValueError(f"Wrong export length for {name}")
                source = "reconstructed"
            verify(content, target, entry.suffix)
            if out is not None:
                dst = out / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                if not dst.resolve().is_relative_to(out):
                    raise ValueError("Unexpected output redirection")
                if dst.is_symlink() or getattr(dst, "is_junction", lambda: False)():
                    raise ValueError("Refusing an output link")
                if not dst.exists():
                    with dst.open("xb") as handle:
                        handle.write(content)
                verify(dst.read_bytes(), target, entry.suffix)
            seen[name] = {"sha256": target, "bytes": len(content), "source": source}
    finally:
        conn.close()
    return seen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exports", required=True, type=Path)
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--out", type=Path, help="private folder, existing copies must match")
    args = parser.parse_args()
    try:
        results = recover(args.exports, args.store, args.out)
        print(json.dumps(results, sort_keys=True, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error, zipfile.BadZipFile, zlib.error) as exc:
        print(f"export check: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
