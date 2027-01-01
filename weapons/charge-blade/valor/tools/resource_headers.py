"""Produce derived C++ header inputs from a user's private original W14 materials.

This extracts and transforms only the specified local records. It does not mount a
game, launch a CPU harness or distribute any of the generated data.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import zlib

from private_inputs import ROOT, store_inputs

BASE = 0x100000
PROFILES = 0x102ace0
SHAPES = PROFILES - 0x14
ORDINARY_HDP = (0, 2, 0x0a, 1, 6, 2, 3, 4, 5, 0x14, 6, 7, 9, 0x0a, 0x11, 0x0b,
                0x0c, 0x0d, 0x0e, 0x0f, 0x13, 0x15, 0x10, 0x12, 0x16, 8, 0x1b,
                0x17, 0x1a, 0x19, 0x18, 0x1c, 0x20, 0x21)
SHEATHE_HDP = {7: 0x3f, 8: 0x40, 9: 0x43, 0x0a: 0x3c, 0x0b: 0x3d, 0x0d: 0x3b,
               0x14: 0x42, 0x15: 0x44, 0x18: 0x45, 0x1b: 0x46, 0x1c: 0x47,
               0x1d: 0x48, 0x1e: 0x49}


def u32(blob, offset):
    return struct.unpack_from("<I", blob, offset)[0]


def select_resources(blob, names):
    """Read selected v17 ARC members into memory; archive names are never output paths."""
    if len(blob) < 12:
        raise ValueError("Truncated ARC header")
    magic, version, count, reserved = struct.unpack_from("<4sHHI", blob)
    if (magic, version, reserved) != (b"ARC\0", 17, 0) or 12 + count * 80 > len(blob):
        raise ValueError("Expected a complete v17 ARC index")
    resources = {}
    for index in range(count):
        key, _, packed, flags, offset = struct.unpack_from("<64sIIII", blob, 12 + index * 80)
        key = key.split(b"\0", 1)[0].decode("ascii")
        if key not in names:
            continue
        size = flags & 0xfffffff
        if key in resources or flags >> 28 != 4 or offset < 12 + count * 80 or offset + packed > len(blob):
            raise ValueError("Unadmitted resource entry")
        decoder = zlib.decompressobj()
        raw = decoder.decompress(blob[offset:offset + packed], size + 1)
        if len(raw) != size or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError("Resource readback failed")
        resources[key] = raw
    if set(resources) != set(names):
        raise ValueError("Required W14 resource missing")
    return resources


def hdp_row(hdp, index):
    if len(hdp) != 16 + 80 * 56 or u32(hdp, 8) != 80 or not 0 <= index < 80:
        raise ValueError("Unexpected hit profile layout")
    return hdp[16 + index * 56:16 + (index + 1) * 56]


def native_profile(code, index):
    start = PROFILES - BASE + index * 40
    result = bytearray(code[start:start + 40])
    if len(result) != 40:
        raise ValueError("Native hit profile outside the image")
    return result


def native_shape(code, hts, index):
    if u32(hts, 8) != 12:
        raise ValueError("Unexpected W14 shape count")
    count, offset = struct.unpack_from("<II", hts, 16 + index * 8)
    words = struct.unpack_from("<12I", hts, offset)
    if count != 1 or words[7] or words[11]:
        raise ValueError("Expected the single-shape format")
    base = u32(code, SHAPES + 4 - BASE) - BASE
    tail = code[base + 40:base + 80]
    if len(tail) != 40 or u32(tail, 0) != 0xffff:
        raise ValueError("Unexpected native shape terminator")
    return struct.pack("<10I", *words[:7], *words[8:11]) + tail


def hit_header(code, hdp, hts):
    profiles, shapes = [], []
    for slot, (index, stock_index) in enumerate(((0x39, 0x14), (0x3a, 9))):
        source = hdp_row(hdp, index)
        if source[0x20] != (1, 11)[slot]:
            raise ValueError("Unexpected ED III shape index")
        profile = native_profile(code, stock_index)
        profile[:6] = source[:6]
        profile[0x1e:0x20] = source[0x23:0x25]
        profile[0x19] = slot
        profiles.append(profile)
        shapes.append(native_shape(code, hts, source[0x20]))
    lines = ["#pragma once", ""]
    for name, blobs in (("hitProfiles", profiles), ("hitShapeBytes", shapes)):
        lines.append(f"alignas(4) static constexpr unsigned char {name}[2][{len(blobs[0])}] = {{")
        lines.extend("    {" + ", ".join(f"0x{byte:02x}" for byte in row) + "}," for row in blobs)
        lines.extend(("};", ""))
    lines.append("static constexpr const unsigned char* hitShapes[] = {hitShapeBytes[0], hitShapeBytes[1]};")
    # The accepted hit header retains the historical Windows text writer's CRLF.
    return ("\r\n".join(lines) + "\r\n").encode("ascii")


def saw_header(code, hdp, hts, pma):
    source = hdp_row(hdp, 56)
    if struct.unpack_from("<fI", pma) != (6., 6) or len(pma) != 56:
        raise ValueError("Unexpected saw hit schedule")
    if tuple(struct.iter_unpack("<fhBB", pma[8:])) != tuple((float(n), 56, 0, 0) for n in range(94, 145, 10)):
        raise ValueError("Unexpected saw clocks or hit index")
    profile = native_profile(code, 11)
    if profile[:6] != source[:6] or profile[6] != source[8]:
        raise ValueError("Unexpected saw native profile template")
    profile[11] = source[10]
    profile[0x19] = 0
    profile[0x1d:0x23] = source[0x22:0x28]
    shape = native_shape(code, hts, source[32])
    lines = ["#pragma once", "", "// Generated from W14 PMA 2, HDP 56 and HTS 10. Native G profile 11 supplies contact flags."]
    for name, buf in (("sawProfile", profile), ("sawShape", shape)):
        lines.append(f"alignas(4) static constexpr unsigned char {name}[] = {{")
        for index in range(0, len(buf), 10):
            lines.append("    " + ", ".join(f"0x{byte:02x}" for byte in buf[index:index + 10]) + ",")
        lines.append("};")
    lines.extend((f"constexpr unsigned sawValor = {source[54]};", ""))
    return "\n".join(lines).encode("ascii")


def params(blob):
    magic, version, ints, floats, extra = struct.unpack_from("<4s4I", blob)
    if (magic, version) != (b"FUP\0", 2) or len(blob) != 20 + 4 * (ints + floats) + 12 * extra:
        raise ValueError("Unexpected FUP layout")
    return struct.unpack_from(f"<{ints}i", blob, 20), struct.unpack_from(f"<{floats}f", blob, 20 + 4 * ints)


def gauge_header(common, weapon, hdp, reference_text, cro, ro):
    ints, floats = params(common)
    _, weapon_floats = params(weapon)
    def value(row):
        return struct.unpack_from("<H", hdp_row(hdp, row), 0x36)[0]
    decay = struct.unpack_from("<f", reference_text, 0x2f3918 - BASE)[0]
    extra = struct.unpack_from("<f", cro, 0x3e60)[0]
    capacity = u32(ro, 0xc5bc7c - 0xbf3000)
    spec = {"valorCapacity": capacity, "valorActiveDecay": ints[9], "valorEvadePoints": ints[10],
            "valorDecayRate": round(floats[0x4f], 4), "valorDecayPeriod": decay,
            "valorActivationClock": floats[0x59], "valorWeaponStartClock": floats[0x59] + extra,
            "valorMorphPoints": value(0x3e), "valorBlueEmptySaedFirst": value(0x4e),
            "valorBlueEmptySaedSecond": value(0x4f), "valorChipRate": round(floats[0x6e], 4),
            "valorActiveGain": round(weapon_floats[0x14], 4)}
    rows = [(value(row), value(SHEATHE_HDP.get(i, row))) for i, row in enumerate(ORDINARY_HDP)]
    third = [value(0x39), value(0x3a)]
    lines = ["#pragma once", "", "// Generated from pinned MHXX FUP and W14 HDP records."]
    for name, number in spec.items():
        kind, literal = ("float", f"{number}f") if isinstance(number, float) else ("unsigned", str(number))
        lines.append(f"static constexpr {kind} {name} = {literal};")
    lines.append("static constexpr unsigned short valorHitPoints[][2] = {")
    lines.extend(f"    {{{a}, {b}}}," for a, b in rows[:32])
    lines.append("    // Alternate airborne registrations 20/21 use MHXX HDP 1D/1E.")
    for source_index in (0x1d, 0x1e):
        point = value(source_index)
        lines.append(f"    {{{point}, {point}}},")
    lines.extend(("};", f"static constexpr unsigned short valorThirdHitPoints[] = {{{third[0]}, {third[1]}}};"))
    return ("\n".join(lines) + "\n").encode("ascii")


def sheathe_header(samples):
    """Consume a local native-motion sampling report, with two chest-local wrists per strike."""
    rows = []
    for sample in samples:
        a, b = sample["chest_local_wrist_samples"]
        delta = tuple(y - x for x, y in zip(a, b, strict=True))
        length = math.sqrt(sum(v * v for v in delta))
        if len(delta) != 3 or not length > 0:
            raise ValueError("Degenerate wrist direction")
        rows.append("    {" + ", ".join(f"{v / length:.6f}f" for v in delta) + "},")
    if len(rows) != 3:
        raise ValueError("Expected the roundslash and two charge strikes")
    return "\r\n".join(("#pragma once", "static constexpr float sheatheSwingDirections[3][3] = {", *rows, "};", "")).encode("ascii")


def art_window_extension(base, rows, western):
    """Complete the Meadow Art window header from the user's pre-Arts regional header and source map."""
    if not base.rstrip().endswith("};"):
        raise ValueError("Unexpected Art header ending")
    offset = 0x1f5d8 if western else 0
    text = base.rstrip()[:-2] + f"    {{0x{0x102cade + offset:08x}, 15}},\n}};\n"
    text += ("// Native pointers are verified in each retail image. Timing comes from the\n"
             "// equivalent MHXX Guild rows on standard weapons and Valor rows on W14.\n"
             "struct AttackArtEntry { u32 table; u16 kind; ArtWindow window; u16 earlyEnd; };\n"
             "constexpr AttackArtEntry otherArtRows[] = {\n")
    for row in rows:
        if row["w"] != 14:
            text += "    {0x%08x, %d, {%d, %d, %d}, %d},\n" % (row["key"] + offset, row["w"], *row["frames"], row["early"])
    return (text + "};\n").encode("ascii")


def verify_and_store(name, data, output):
    inventory = json.loads((ROOT / "catalog/local-inputs.json").read_bytes())
    key = sha256(data).hexdigest()
    if inventory.get(key, {}).get("name") != f"source/{name}":
        raise ValueError(f"Generated {name} differs from the pinned artifact")
    store_inputs({key: data}, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Private content-addressed input store")
    sub = parser.add_subparsers(dest="kind", required=True)
    hit = sub.add_parser("hit-saw")
    hit.add_argument("--jpn-code", type=Path, required=True)
    hit.add_argument("--w14", type=Path, required=True)
    gauge = sub.add_parser("gauge")
    for arg in ("w14", "common", "xx-text", "xx-rodata", "xx-cro"):
        gauge.add_argument(f"--{arg}", type=Path, required=True)
    sheathe = sub.add_parser("sheathe")
    sheathe.add_argument("--samples", type=Path, required=True)
    art = sub.add_parser("arts")
    art.add_argument("--region", choices=("jpn", "usa", "eur"), required=True)
    art.add_argument("--base", type=Path, required=True)
    art.add_argument("--timing", type=Path, required=True)
    args = parser.parse_args()
    if args.kind == "hit-saw":
        code = args.jpn_code.read_bytes()
        resource = select_resources(args.w14.read_bytes(), (r"player\hit\pl_we14_hitdata", r"player\hit\pl_we14_hitsize", r"player\pma\w14\w14_002"))
        hdp = resource[r"player\hit\pl_we14_hitdata"]
        hts = resource[r"player\hit\pl_we14_hitsize"]
        verify_and_store("valor_hit_data.hpp", hit_header(code, hdp, hts), args.out)
        verify_and_store("valor_saw_data.hpp", saw_header(code, hdp, hts, resource[r"player\pma\w14\w14_002"]), args.out)
    elif args.kind == "gauge":
        resource = select_resources(args.w14.read_bytes(), (r"player\hit\pl_we14_hitdata", r"player\param\pl_w14"))
        common = select_resources(args.common.read_bytes(), (r"player\param\pl_com",))
        header = gauge_header(common[r"player\param\pl_com"], resource[r"player\param\pl_w14"],
                              resource[r"player\hit\pl_we14_hitdata"], args.xx_text.read_bytes(),
                              args.xx_cro.read_bytes(), args.xx_rodata.read_bytes())
        verify_and_store("valor_gauge_data.hpp", header, args.out)
    elif args.kind == "sheathe":
        sample = json.loads(args.samples.read_bytes())
        if "resource" in sample:
            sample = sample["resource"]["test60_sheathe_shape_reference"]
        verify_and_store("valor_sheathe_shape_data.hpp", sheathe_header(sample["motion_directions"]), args.out)
    else:
        data = art_window_extension(args.base.read_text(encoding="utf-8"), json.loads(args.timing.read_bytes())["tables"], args.region != "jpn")
        verify_and_store("valor_art_data.hpp", data, args.out)


if __name__ == "__main__":
    main()
