"""Read the original source map plus checked supplementary volumes."""

from hashlib import sha256
import json
from pathlib import Path
import re

COLUMNS = ["owner", "project", "source_locator", "original_sha256", "evidence"]
PART = re.compile(r"imports-[a-z][a-z0-9-]*\.json")


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"Duplicate key in source map: {k}")
        result[k] = v
    return result


def read_book(directory):
    """Retain the v1 files mapping for consumers. Reject an incomplete or ambiguous set."""
    folder = Path(directory)
    book = json.loads((folder / "imports.json").read_text(encoding="utf8"), object_pairs_hook=unique)
    if not isinstance(book, dict) or book.get("format") != 1 or book.get("reference_columns") != COLUMNS:
        raise ValueError("Unknown source map format")
    rows = book.get("files")
    parts = book.get("parts", [])
    if not isinstance(rows, dict) or not isinstance(parts, list):
        raise ValueError("Invalid source map")
    seen = set()
    for item in parts:
        if not isinstance(item, dict) or set(item) != {"file", "sha256", "destinations", "references"}:
            raise ValueError("Invalid volume reference")
        name = item["file"]
        if not isinstance(name, str) or not PART.fullmatch(name) or name in seen:
            raise ValueError("Invalid or duplicate source volume name")
        seen.add(name)
        path = folder / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1048576:
            raise ValueError(f"Missing or invalid source volume {name}")
        data = path.read_bytes()
        if sha256(data).hexdigest() != item["sha256"]:
            raise ValueError(f"Source volume digest changed at {name}")
        group = json.loads(data.decode("utf8"), object_pairs_hook=unique)
        if not isinstance(group, dict) or set(group) != {"format", "files"} or group["format"] != 1:
            raise ValueError(f"Unknown volume schema at {name}")
        extra = group["files"]
        if (not isinstance(extra, dict) or not extra or len(extra) != item["destinations"] or
                any(not isinstance(x, list) or not x for x in extra.values()) or
                sum(len(x) for x in extra.values()) != item["references"]):
            raise ValueError(f"Source volume count mismatch at {name}")
        if rows.keys() & extra.keys():
            raise ValueError(f"Repeated source destination at {name}")
        rows.update(extra)
    volumes = {p.name for p in folder.glob("imports-*.json")}
    if seen != volumes:
        raise ValueError("Unregistered or missing source volume")
    return book
