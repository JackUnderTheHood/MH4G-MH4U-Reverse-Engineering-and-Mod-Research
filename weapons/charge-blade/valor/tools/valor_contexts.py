"""Read the private MHXX Valor Charge Blade command list and rebuild three command headers.

This reader is deliberately limited to the two XFS layouts in the named ARC.
Addresses inside a generated header are data pointers, never function matches.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from, calcsize, error as StructError
import sys
import zlib

import command_builder
import red_tables
from private_inputs import ROOT, store_inputs

ARC = "a48f2c388ea9e0b46df75e69eee4d5df031f550030a9b63e49300c63de5cbf8c"
TARGET = r"player\cmd\w14\plcmd_w14_tatsujin"
COMMAND = ("act_st", "act_no", "act_param", "cmd_type",
           "cmd_param0", "cmd_param1", "cmd_param2", "cmd_param3")
SCALARS = {3: "B", 5: "H", 6: "I", 10: "i", 12: "f"}
BASE = 0x100000


def need(value, why):
    if not value:
        raise ValueError(why)


def string(data, start, limit):
    end = data.find(b"\0", start, limit)
    need(start < end < limit, "Bad XFS string")
    return data[start:end].decode("ascii"), end + 1


def xfs(data):
    """Walk the nested object sizes and property counts without native structures."""
    magic, major, minor, count, types, size = unpack_from("<4sHHqii", data)
    need((magic, major, minor) == (b"XFS\0", 15, 1) and 1 <= count <= 1000
         and types in (1, 4) and types * 4 < size <= len(data) - 32, "Unsupported XFS layout")
    defs = []
    for i in range(types):
        start = 24 + unpack_from("<I", data, 24 + i * 4)[0]
        need(24 + types * 4 <= start and start + 8 <= 24 + size, "Bad class offset")
        n = unpack_from("<I", data, start + 4)[0] & 32767
        need(start + 8 + 40 * n <= 24 + size, "Bad property span")
        fields = []
        for j in range(n):
            pos, kind = unpack_from("<IB", data, start + 8 + j * 40)
            name, _ = string(data, 24 + pos, 24 + size)
            fields.append((name, kind))
        defs.append(fields)
    remaining = count

    def parse(at, limit, depth):
        nonlocal remaining
        ref, _, length = unpack_from("<HHI", data, at)
        end = at + 4 + length
        remaining -= 1
        need(remaining >= 0 and depth <= 8 and at + 8 <= end <= limit
             and ref & 1 and ref >> 1 < types, "Invalid XFS object")
        row, cur = {}, at + 8
        for name, kind in defs[ref >> 1]:
            need(cur + 4 <= end and name not in row, "Bad XFS field")
            number, = unpack_from("<I", data, cur)
            need(number <= 1000, "Unexpected XFS array")
            cur += 4
            values = []
            for _ in range(number):
                if kind in (1, 2):
                    value, cur = parse(cur, end, depth + 1)
                elif kind == 128:
                    need(cur < end and data[cur] == 2, "Unrecognized resource pair")
                    key, cur = string(data, cur + 1, end)
                    value, cur = string(data, cur, end)
                    need(key == "rPlBaseCmd", "Wrong command reference")
                else:
                    need(kind in SCALARS, "Unsupported XFS field type")
                    fmt = "<" + SCALARS[kind]
                    value, = unpack_from(fmt, data, cur)
                    cur += calcsize(fmt)
                    if kind == 3:
                        need(value in (0, 1), "Invalid boolean")
                        value = bool(value)
                need(cur <= end, "XFS property overrun")
                values.append(value)
            if name != "mpArray":
                need(len(values) == 1, "Expected one scalar or reference")
                row[name] = values[0]
            else:
                row[name] = values
        need(cur == end, "Unexpected XFS tail")
        return row, end

    result, stop = parse(24 + size, len(data), 0)
    need(stop == len(data) and not remaining, "XFS object count or length mismatch")
    return result


def decode(archive):
    need(sha256(archive).hexdigest() == ARC, "Expected the MHXX Valor W14 style command archive")
    magic, version, count, _ = unpack_from("<4sHHI", archive)
    need((magic, version, count) == (b"ARC\0", 17, 138), "Wrong command ARC")
    resources = {}
    previous = 12 + count * 80
    for index in range(count):
        raw, kind, size, flags, pos = unpack_from("<64s4I", archive, 12 + index * 80)
        name = raw.split(b"\0", 1)[0].decode("ascii")
        need(name not in resources and kind == (0x4B4C2BD3 if name == TARGET else 0x5139901D)
             and flags >> 24 == 64 and previous <= pos < pos + size <= len(archive), "Wrong ARC member")
        expected = flags & 0xFFFFFF
        decoder = zlib.decompressobj()
        data = decoder.decompress(archive[pos:pos + size], expected + 1)
        need(decoder.eof and len(data) == expected, "Unexpected command member size")
        resources[name] = xfs(data)
        previous = pos + size
    tables = resources[TARGET]["TblList"]["mpArray"]
    rows = []
    for t, group in enumerate(tables):
        for index, record in enumerate(group["Command"]["mpArray"]):
            action = record["CmdBase"]
            cmd = resources[action]
            frames = [record[name] for name in ("PreFrame", "StartFrame", "EndFrame")]
            need(all(v == int(v) for v in frames), "Fractional command frame")
            rows.append(dict(table=t, row=index, name=action, active=record["Active"],
                             frames=list(map(int, frames)), command=[cmd[k] for k in COMMAND]))
    need(len(tables) == 116 and len(rows) == 747, "Incomplete Valor context list")
    return dict(count=len(tables), rows=rows)


def relocate(header, original, regional):
    """Use a separate exact local window for every literal. Fail on repeated or missing matches."""
    sites = {int(x, 16) for x in re.findall(rb"\b0x([0-9a-fA-F]{6,8})\b", header)}
    need(len(sites) == 44, "Unknown W14 command header")
    result = {}
    for site in sorted(sites):
        at = site - BASE
        # The previous row of one table includes region-specific references.
        # The other tables need left context to distinguish repeated input lists.
        origin = 0 if site == 0x0102BAF8 else 44
        start = at - origin
        window = original[start:start + 88]
        need(start >= 0 and len(window) == 88 and original.find(window) == start
             and original.find(window, start + 1) < 0, f"Ambiguous original table at {site:#x}")
        pos = regional.find(window)
        need(pos >= 0 and regional.find(window, pos + 1) < 0 and not (pos + origin) % 2,
             f"Ambiguous regional command table for {site:#x}")
        result[site] = BASE + pos + origin
    need(len(set(result.values())) == len(sites), "Unexpected alias between command tables")
    return result


def generate(decoded, code):
    need(__debug__, "Enable the checks in the original command compiler")
    targets = json.loads((ROOT / "catalog/targets.json").read_bytes())
    for r in targets:
        need(sha256(code[r]).hexdigest() == targets[r]["code_sha256"], f"Wrong {r} code")
    header = command_builder.generate(decoded, code["jpn"])
    inventory = json.loads((ROOT / "catalog/local-inputs.json").read_bytes())
    outputs = {}
    for region, image in code.items():
        body = header
        if region != "jpn":
            body = command_builder.regional_header(header, relocate(header, code["jpn"], image))
        key = sha256(body).hexdigest()
        need(key in inventory and "r2v128-" + region in inventory[key]["stages"], "Header mismatch")
        outputs[key] = body
        overlays = red_tables.generate(image, body, region != "jpn")
        for data in overlays.values():
            key = sha256(data).hexdigest()
            need(key in inventory and "r2v128-" + region in inventory[key]["stages"], "Overlay mismatch")
            outputs[key] = data
    need(len(outputs) == 5, "Missing private command data")
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--commands", required=True, type=Path, help="Private MHXX W14 Valor command ARC")
    parser.add_argument("--ledger", type=Path, help="Optional independent 747-row source check")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    decoded = decode(args.commands.read_bytes())
    if args.ledger:
        ledger = command_builder.decode_ledger(args.ledger.read_text(encoding="utf8"))
        need(decoded == ledger, "Different command ledger")
    files = json.loads(args.config.read_bytes())["code"]
    output = generate(decoded, {r: Path(files[r]).read_bytes() for r in ("jpn", "usa", "eur")})
    if args.out:
        store_inputs(output, args.out)
    print("Verified 747 rows, 44 data references per western image, two headers and three overlays.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, StructError, zlib.error) as error:
        sys.exit(f"valor_contexts: {error}")
