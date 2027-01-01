"""Render an authored Q19 Feedback test.3 overlay from an admitted source file.

The input is an explicit copied source file. The output is a separate file.
This helper checks parent and result hashes and does not mutate the input.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


CHANGES = Path(__file__).parents[1] / "research" / "q19-feedback-test3-changes.json"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def variants(region: str) -> list[dict]:
    table = json.loads(CHANGES.read_text(encoding="utf-8"))
    return table[region]["q19_small_monster_retreat.inc"]


def apply_feedback(data: bytes, region: str) -> bytes:
    rows = variants(region)
    source_hash = digest(data)
    if any(row["result"] == source_hash for row in rows):
        return data
    # Western receipts preserve CRLF. The portable checkout stores LF.
    if region in ("usa", "eur") and b"\r" not in data and b"\n" in data:
        regional_crlf = data.replace(b"\n", b"\r\n")
        if any(digest(regional_crlf) in (row["parent"], row["result"]) for row in rows):
            return apply_feedback(regional_crlf, region).replace(b"\r\n", b"\n")
    selected = next((row for row in rows if row["parent"] == source_hash), None)
    if selected is None:
        raise ValueError("Source does not match an admitted Feedback parent")

    lines = data.splitlines(keepends=True)
    for begin, end, content in reversed(selected["hunks"]):
        if not 0 <= begin <= end <= len(lines):
            raise ValueError("Patch range outside source")
        lines[begin:end] = [content.encode("utf-8")]
    result = b"".join(lines)
    if digest(result) != selected["result"]:
        raise ValueError("Patched source does not match the authored result hash")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", choices=("jpn", "usa", "eur"), required=True)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, help="New source path. Omit to verify only.")
    args = parser.parse_args()
    result = apply_feedback(args.source.read_bytes(), args.region)
    if args.output:
        if args.output.resolve() == args.source.resolve():
            raise ValueError("Source and output must be different files")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.output.exists() and args.output.read_bytes() != result:
            raise ValueError("Output exists with different content")
        if not args.output.exists():
            with args.output.open("xb") as output:
                output.write(result)
    print(f"{args.region}: Q19 Feedback test.3 {digest(result)}")


if __name__ == "__main__":
    main()
