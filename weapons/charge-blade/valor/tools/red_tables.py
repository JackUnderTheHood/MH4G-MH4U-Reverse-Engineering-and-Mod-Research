"""Generate the three private Hybrid command overlays from local title inputs."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from private_inputs import ROOT, store_inputs

MAIN_BASE = 0x100000
END = (0xff,) + (0,) * 10
ROW = struct.Struct("<11H")


def native_table(code: bytes, address: int, count: int) -> list[tuple[int, ...]]:
    start = address - MAIN_BASE
    if start < 0 or start + count * ROW.size > len(code):
        raise ValueError("Native command table outside the image")
    rows = [ROW.unpack_from(code, start + n * ROW.size) for n in range(count)]
    if rows[-1] != END or any(row[0] == END[0] for row in rows[:-1]):
        raise ValueError("Unexpected native command table length")
    return rows


def header_table(header: bytes, name: str) -> list[tuple[int, ...]]:
    matches = re.findall(rb"(?m)^static constexpr unsigned short " + name.encode("ascii")
                         + rb"\[\]\[11\] = \{\n(.*?)^\};", header, re.DOTALL)
    if len(matches) != 1:
        raise ValueError(f"Missing or duplicate command table {name}")
    rows = [tuple(int(value.strip(), 16) for value in entry.split(b","))
            for entry in re.findall(rb"\{([^}]+)\}", matches[0])]
    if not rows or rows[-1] != END or any(len(row) != 11 for row in rows):
        raise ValueError(f"Invalid command layout {name}")
    return rows


def render_include(name: str, rows: list[tuple[int, ...]], static: bool) -> bytes:
    qualifier = "static constexpr" if static else "constexpr"
    lines = [f"{qualifier} u16 {name}[][11] = {{"]
    lines.extend("    {" + ", ".join(map(hex, row)) + "}," for row in rows)
    lines.append("};")
    return ("\n".join(lines) + "\n").encode("ascii")


def red_ii(stock: list[tuple[int, ...]], valor: list[tuple[int, ...]]) -> list[tuple[int, ...]]:
    """Use the original discharge and guard response, with chord-only high output and new steps."""
    if len(stock) != 10 or stock[1][:2] != (4, 0x29):
        raise ValueError("Unexpected stock ED II layout")
    if stock[1][4] != 0x13:
        raise ValueError("Expected the original A-or-chord high-output key")
    steps = [row for row in valor if row[0] == 0 and row[1] in (0xb6, 0xb7, 0xb8)]
    if [row[1] for row in steps] != [0xb8, 0xb7, 0xb6] or any(row[8] != 120 for row in steps):
        raise ValueError("Unexpected step routes or clocks")
    changed = (*stock[1][:4], 0x12, *stock[1][5:])
    return [stock[0], changed, *stock[2:6], *steps, *stock[6:]]


def red_side(stock: list[tuple[int, ...]], left: list[tuple[int, ...]],
             right: list[tuple[int, ...]]) -> list[tuple[int, ...]]:
    """Retain all matching Valor routes except ordinary X, which gets the native roundslash."""
    if len(stock) != 5 or len(left) != 10 or left != right or stock[:3] != left[:3]:
        raise ValueError("Unexpected or asymmetric lateral command tables")
    if stock[3][:2] != (4, 0x4c) or left[3][:2] != (4, 0x43) or left[4][:2] != (4, 0x47):
        raise ValueError("Expected roundslash, shield thrust and rising-slash rows")
    return [*left[:4], stock[3], *left[5:]]


def generate(code: bytes, header: bytes, western: bool) -> dict[str, bytes]:
    delta = 0x1f5d8 if western else 0
    tables = {}
    for title, address in (("Loaded", 0x1029cb4), ("Empty", 0x102bf86)):
        name = f"red{title}II"
        rows = red_ii(native_table(code, address + delta, 10),
                      header_table(header, f"edII{title}Steps"))
        tables[name] = render_include(name, rows, static=True)
    rows = red_side(native_table(code, 0x102abd4 + delta, 5),
                    header_table(header, "afterStep94"), header_table(header, "afterStep95"))
    tables["redSwordSide"] = render_include("redSwordSide", rows, static=False)
    return tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", choices=("jpn", "usa", "eur"), required=True)
    parser.add_argument("--code", type=Path, required=True)
    parser.add_argument("--step-header", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="Private content-addressed input store")
    args = parser.parse_args()
    inventory = json.loads((ROOT / "catalog/local-inputs.json").read_bytes())
    targets = json.loads((ROOT / "catalog/targets.json").read_bytes())
    code = args.code.read_bytes()
    header = args.step_header.read_bytes()
    if sha256(code).hexdigest() != targets[args.region]["code_sha256"]:
        raise ValueError("Incorrect native code revision")
    header_record = inventory.get(sha256(header).hexdigest(), {})
    if header_record.get("name") != "source/valor_step_commands.hpp" or not any(
            name.endswith(f"-{args.region}") for name in header_record["stages"]):
        raise ValueError("Incorrect region's private step header")
    result = {}
    for name, data in generate(code, header, args.region != "jpn").items():
        key = sha256(data).hexdigest()
        record = inventory.get(key)
        if record is None or record["name"] != f"source/private_{name}.inc":
            raise ValueError(f"Generated private table differs from pinned input {name}")
        result[key] = data
    store_inputs(result, args.out)
    print(f"Generated and verified {len(result)} private overlays for {args.region}")


if __name__ == "__main__":
    main()
