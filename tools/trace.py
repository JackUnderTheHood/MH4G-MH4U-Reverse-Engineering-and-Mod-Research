"""Follow a repository path to its original source records and evidence."""
import argparse
import json
import sys
from pathlib import PurePosixPath
from stage import ROOT, read_json, require
from import_book import read_book


def query(path, book, groups, hashes):
    key = PurePosixPath(path).as_posix()
    require(key in hashes or key == "catalog/allowlist.json", "Choose a tracked repository file")
    rows = []
    for owner, project, locator, checksum, ev in book["files"].get(key, []):
        rows.append({"owner": owner, "project": project, "source": locator, "source_sha256": checksum,
                     "evidence": ev, "records": groups[ev]["records"]})
    return {"destination": key, "destination_sha256": hashes.get(key),
            "status": "imported or informed by the listed sources" if rows else "repository-native or generated",
            "origins": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Repository-relative file with forward slashes")
    args = parser.parse_args()
    folder = ROOT / "catalog"
    try:
        group_map = {x["id"]: x for x in read_json(folder / "evidence.json")["evidence"]}
        result = query(args.path, read_book(folder), group_map,
                       read_json(folder / "allowlist.json")["files"])
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"trace: {exc}")
