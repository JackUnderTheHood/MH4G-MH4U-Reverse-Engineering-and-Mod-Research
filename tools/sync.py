"""Compare an external import baseline with both live trees. Read-only."""
import argparse
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from stage import ROOT, relative, read_json, require


def file_hash(path):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise ValueError(f"Review a changed link before following it: {path.name}")
    if not path.exists():
        return None
    require(path.is_file(), f"A tracked file became a directory: {path.name}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def classify(old, new, previous, current):
    upstream = old != new
    local = previous != current
    if upstream and local:
        if new is not None and new == current:
            return "converged"
        if new is None and current is None:
            return "deleted-both"
        return "conflict"
    if upstream:
        return "added-source" if old is None else "deleted-source" if new is None else "changed-source"
    if local:
        return "added-local" if previous is None else "deleted-local" if current is None else "changed-local"
    return None


def local_files(root):
    for current, dirs, files in os.walk(root):
        here = Path(current)
        dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__"))
        for name in dirs:
            folder = here / name
            require(not folder.is_symlink() and not getattr(folder, "is_junction", lambda: False)(),
                    "Local directory links require manual review")
        for name in files:
            yield (here / name).relative_to(root).as_posix()


def watched_files(path, patterns):
    require(path.is_absolute(), "Expected an absolute private watch folder")
    require(all("/" not in p and "\\" not in p for p in patterns), "Watch immediate filenames only")
    if path.exists():
        for entry in sorted(path.iterdir()):
            if (not entry.is_symlink() and entry.is_file() and
                    any(fnmatch.fnmatch(entry.name, p) for p in patterns)):
                yield entry


def compare(baseline, root):
    require(baseline["format"] == 1, "Unsupported import map")
    cache = {}
    local = set()
    sources = set()
    changes = []

    def current(path):
        if path not in cache:
            cache[path] = file_hash(path)
        return cache[path]

    def record(status, dest, component, project, source):
        if status:
            changes.append(dict(status=status, destination=dest, component=component, project=project,
                                source=source))

    for row in baseline["records"]:
        dest, origin = row.get("destination"), row.get("source")
        if not dest:
            continue  # Private excluded inputs are not part of a two-way source comparison.
        local.add(dest)
        a, b = row.get("source_sha256"), row["destination_sha256"]
        require(re.fullmatch("[a-f0-9]{64}", b), "Invalid destination fingerprint")
        before = None
        if origin:
            origin = Path(origin)
            sources.add(origin)
            require(origin.is_absolute() and re.fullmatch("[a-f0-9]{64}", a),
                    "Invalid source path or fingerprint")
            before = current(origin)
        status = classify(a, before, b, current(relative(root, dest)))
        record(status, dest, row["component"], row["project"], str(origin) if origin else None)
    for watch in baseline.get("watches", []):
        folder = Path(watch["directory"])
        known = {folder / s for s in watch["known_names"]}
        for entry in watched_files(folder, watch["patterns"]):
            if entry not in known | sources:
                record("added-source", None, watch["component"], watch["project"], str(entry))
    for dest in sorted(set(local_files(root)) - local):
        record("added-local", dest, "unclassified", "checkout", None)
    return dict(dry_run=True, sources=len(sources), destinations=len(local), changes=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", required=True, help="Compare only, never apply")
    parser.add_argument("--baseline", type=Path, required=True, help="Local, private source-map.json")
    args = parser.parse_args()
    require(not args.baseline.resolve().is_relative_to(ROOT), "Keep private baselines outside the checkout")
    report = compare(read_json(args.baseline), ROOT)
    print(json.dumps(report, indent=2))
    return 2 if report["changes"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, ValueError, OSError, TypeError) as exc:
        sys.exit(f"sync: {exc}")
