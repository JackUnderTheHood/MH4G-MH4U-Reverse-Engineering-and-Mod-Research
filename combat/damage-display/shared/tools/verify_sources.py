"""Read-only verifier for the migrated author-source manifest."""

import argparse
import hashlib
import json
from pathlib import Path


COMPONENT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = COMPONENT / "native-cro/source-manifest.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify(component: Path, manifest: Path, allow_line_endings: bool = False) -> tuple[int, list[str]]:
    """Check author-file hashes and EV532 membership within the component root."""
    document = json.loads(manifest.read_text(encoding="utf-8"))
    if document["schema"] != 1 or document["baseline"] != "EV532":
        raise ValueError("unknown source manifest")
    errors = []
    root = component.resolve()
    indexed = {}
    for item in document["files"]:
        key = item["path"]
        path = (root / key).resolve()
        if key in indexed or not path.is_relative_to(root):
            errors.append(f"invalid or duplicate manifest path: {key}")
            continue
        indexed[key] = item
        try:
            data = path.read_bytes()
        except OSError:
            errors.append(f"missing: {key}")
            continue
        if sha256(data) != item["sha256"]:
            normalized = sha256(data.replace(b"\r\n", b"\n"))
            if not allow_line_endings or normalized != item.get("normalized_lf_sha256"):
                errors.append(f"hash mismatch: {key}")
    names = set()
    for item in document["ev532"]:
        key = item["path"]
        if item["name"] in names:
            errors.append(f"duplicate EV532 name: {item['name']}")
        names.add(item["name"])
        selection = "selected" if item["selected"] else "not-selected"
        expected_path = f"native-cro/src/ev532/{selection}/{item['name']}.S"
        if key != expected_path or key not in indexed:
            errors.append(f"invalid EV532 membership: {key}")
        elif indexed[key]["sha256"] != item["expected_ev532_sha256"]:
            errors.append(f"EV532 hash disagreement: {key}")
    return len(indexed), errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component", type=Path, default=COMPONENT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--allow-line-endings", action="store_true",
                        help="Accept only the recorded LF-normalized alternative for text checkouts")
    args = parser.parse_args()
    count, errors = verify(args.component, args.manifest, args.allow_line_endings)
    for error in errors:
        print(error)
    if errors:
        parser.exit(1, f"{len(errors)} source verification errors\n")
    print(f"Verified {count} author source files")


if __name__ == "__main__":
    main()
