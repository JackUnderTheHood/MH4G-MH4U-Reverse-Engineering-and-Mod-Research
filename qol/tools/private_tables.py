"""Regenerate the four historical QoL input identities without a prior source stage."""
import argparse
from math import ceil, floor
from pathlib import Path
from struct import error as StructError, unpack_from
import sys
import zlib

from q17_feedback_atlas import HUD_SIZES, KEYS, ORIGINAL_KEYS, word

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "terrain/shared"))
from stage import digest, outside, read_json, require
from transfer import parse_arc

# The control flow and literal pool are checked in each clean regional image.
SITES = {"jpn": (0xA02578, 0xEB93BC), "usa": (0xA1931C, 0xED9008), "eur": (0xA19354, 0xED9008)}
BASE = 0x100000
EXCLUDED_KEYS = set(ORIGINAL_KEYS + KEYS)
FRAME_UVS = tuple(((400 + 16 * i) / 512, 448 / 512, 1 / 32, 1 / 32) for i in range(3))
SPAN_MAX = 256
QUEST01 = "d2fb49c0ba0efcd812de387984dab3ad895ef51d0c3e723d160fb08248ea4d74"
COMMON = "b84f55f1073739a89ad09192e060b69be97fe32c0f40bf703a3d5245abe846ac"


def rotation_groups(data, region):
    site, table = SITES[region]
    require(unpack_from("<II", data, site - BASE) == (0xE3570000, 0x0A000033)
            and word(data, site + 0x128 - BASE) == table, "Unexpected Q14 rotation gate")
    ptrs = unpack_from("<14I", data, table - BASE)
    require(ptrs[-1] == 0, "Missing roster sentinel")
    groups = []
    for ptr in ptrs[6:-1]:
        require(BASE <= ptr < BASE + len(data) and ptr % 2 == 0, "Invalid rotation pointer")
        entries = unpack_from("<40H", data, ptr - BASE)
        require(65535 in entries, "Unterminated rotation group")
        groups.append(entries[:entries.index(65535)])
    require(tuple(map(len, groups)) == (8, 4, 13, 19, 7, 5, 28), "Wrong advanced quest counts")
    return groups


def verify_titles(groups, entries):
    advanced = {}
    for entry in entries.values():
        quest, tier = unpack_from("<HH", entry, 0xC0)
        title = word(entry, word(entry, word(entry, 0xBC)))
        require(title < len(entry), "Title offset outside quest")
        if entry[title:title + 6].decode("utf-16le") in ("\u9ad8\u96e3\u5ea6", "\u9ad8\u96be\u5ea6"):
            require(quest not in advanced, "Duplicate advanced quest")
            advanced[quest] = tier
    expected = {q: tier for tier, group in zip((3, 5, 6, 7, 8, 9, 10), groups) for q in group}
    require(len(advanced) == 84 and advanced == expected, "Quest title and rotation membership differ")


def render_quests(groups):
    ids = sorted(q for group in groups for q in group)
    require(len(ids) == len(set(ids)) == 84, "Expected 84 unique quest IDs")
    return "".join(", ".join(map(str, ids[i:i + 12])) + ",\n" for i in range(0, 84, 12)).encode("ascii")


def ia8_texel(width, x, y):
    tile = (y // 8 * (width // 8) + x // 8) * 64
    texel = sum(((x >> bit) & 1) << (2 * bit) | ((y >> bit) & 1) << (2 * bit + 1) for bit in range(3))
    return 20 + 2 * (tile + texel)


def atlas_alpha(atlas, x, y, width=512):
    if atlas[13] == 0x10:
        return (atlas[20 + (ia8_texel(width, x, y) - 20) // 2] & 0xf) * 17
    tile = y // 8 * (width // 8) + x // 8
    block = (y & 4) // 2 + (x & 4) // 4
    alpha, = unpack_from("<Q", atlas, 20 + 64 * tile + 16 * block)
    return ((alpha >> (4 * ((x & 3) * 4 + (y & 3)))) & 15) * 17


def opaque_span(atlas, uv, *, repeat_u=False):
    flags = word(atlas, 8)
    width, height = (flags >> 6) & 8191, flags >> 19
    u, v, w, h = uv
    left, top, right, bottom = u * width, v * height, (u + w) * width, (v + h) * height
    full = (0, 0, SPAN_MAX, SPAN_MAX)
    if atlas[13] not in (0x0c, 0x10) or not (0 <= top < bottom <= height):
        return full
    if repeat_u:
        start, end = 0, width
    elif 0 <= left < right <= width:
        start, end = max(0, floor(left) - 1), min(width, ceil(right) + 1)
    else:
        return full
    # Include texels just outside the UV window to account for linear filtering.
    used = [(x, y) for y in range(max(0, floor(top) - 1), min(height, ceil(bottom) + 1))
            for x in range(start, end)
            if atlas_alpha(atlas, x, y, width)]
    if not used:
        return full
    xs, ys = zip(*used)
    return (0 if repeat_u else max(0, floor(SPAN_MAX * (min(xs) - 0.5 - left) / (right - left))),
            max(0, floor(SPAN_MAX * (min(ys) - 0.5 - top) / (bottom - top))),
            SPAN_MAX if repeat_u else min(SPAN_MAX, ceil(SPAN_MAX * (max(xs) + 1.5 - left) / (right - left))),
            min(SPAN_MAX, ceil(SPAN_MAX * (max(ys) + 1.5 - top) / (bottom - top))))


def span_table(layout, textures):
    require(layout.startswith(b"lyt\0"), "Not a LYT resource")
    directory, count = word(layout, 0x24), word(layout, 0xc)
    require(0 < count <= len(layout) // 8, "Bad texture directory")
    atlases = []
    for i in range(count):
        name = word(layout, directory + 8 * i + 4)
        atlases.append(textures.get(layout[name:layout.index(0, name)]))
    spans = {}
    at = word(layout, 0x28)
    while word(layout, at) != 0xff:
        kind = word(layout, at)
        if kind == 0 and word(layout, at + 8) not in EXCLUDED_KEYS:
            key, texture = word(layout, at + 8), word(layout, at + 0x60)
            if texture < count and atlases[texture]:
                marker = (texture, word(layout, at + 0x5c), *unpack_from("<4I", layout, at + 0x30))
                # The HP and stamina frames tile horizontally. Scan every column for their Y span.
                repeat_u = key in (0x3e056cf9, 0x34c065e0) and marker[:2] == (1, 0x71310)
                clip = opaque_span(atlases[texture], unpack_from("<4f", layout, at + 0x30), repeat_u=repeat_u)
                if clip != (0, 0, SPAN_MAX, SPAN_MAX):
                    require(key not in spans, "Duplicate sprite key")
                    spans[key] = (*marker, clip)
        require(kind < len(HUD_SIZES), "Unexpected LYT node kind")
        at += HUD_SIZES[kind]
    rows = []
    for key, (texture, material, *fields) in sorted(spans.items()):
        uv, clip = fields[:4], fields[4]
        words = ", ".join(f"0x{v:08x}" for v in uv)
        edges = ", ".join(map(str, clip))
        rows.append(f"    {{0x{key:08x}, {texture}, 0x{material:08x}, {{{words}}}, {{{edges}}}}},")
    frame = [opaque_span(atlases[0], uv) for uv in FRAME_UVS]
    outlines = ", ".join("{" + ", ".join(map(str, clip)) + "}" for clip in frame)
    return (
        f"constexpr float spanUnits = {SPAN_MAX};\n"
        + "constexpr struct SpanHint { u32 key, texture, material, uv[4]; u16 edges[4]; } opaqueSpans[] = {\n"
        + "\n".join(rows) + "\n};\n"
        + f"constexpr u16 swordOpaqueSpans[][4] = {{{outlines}}};\n").encode("ascii")


def read_pinned(path, allowed):
    data = path.read_bytes()
    require(digest(data) in allowed, f"Unexpected input revision for {path.name}")
    return data


def generate(config, data, quest_hud):
    targets = read_json(ROOT / "catalog/targets.json")
    code = read_json(config)["code"]
    groups = {}
    for region, (site, _) in SITES.items():
        require(code.get(region), f"Configure code.{region}")
        image = read_pinned(Path(code[region]), [targets[region]["code_sha256"]])
        groups[region] = rotation_groups(image, region)
    require(groups["jpn"] == groups["usa"] == groups["eur"], "Check regional roster differences")
    verify_titles(groups["jpn"], parse_arc(read_pinned(data / "quest01.arc", [QUEST01])))
    common = parse_arc(read_pinned(data / "core_common.arc", [COMMON]))
    pins = read_json(ROOT / "qol/research/q17-feedback-atlas-rebuild.json")
    archive = parse_arc(read_pinned(quest_hud, [pins["input_archive"], pins["output_archive"]]))
    textures = {name.encode("ascii"): item for entries in (common, archive)
                for (name, kind), item in entries.items() if item.startswith(b"TEX\0")}
    layout, = [item for (name, _), item in archive.items() if name == r"lyt\quest\ui202"]
    bodies = (render_quests(groups["jpn"]), span_table(layout, textures))
    outputs = {digest(item): item for body in bodies for item in (body, body.replace(b"\n", b"\r\n"))}
    expected = {key for key, spec in read_json(ROOT / "catalog/local-inputs.json").items()
                if spec["owner"] == "qol"}
    require(set(outputs) == expected, "QoL source tables differ from the selected stages")
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True, help="JPN v1.2 RomFS data directory")
    parser.add_argument("--hud", type=Path, required=True, help="JPN QoL 1.1.12 or 1.1.13 core_quest.arc")
    parser.add_argument("--out", type=Path, help="Optional new external digest store")
    args = parser.parse_args()
    try:
        tables = generate(args.config, args.data, args.hud)
        if args.out:
            dest = outside(args.out)
            dest.mkdir(parents=True)
            for key, content in tables.items():
                with (dest / key).open("xb") as stream:
                    stream.write(content)
        print("Verified 84 Q14 quests in all three images and Q17 spans. Matched four private inputs.")
    except (KeyError, OSError, ValueError, IndexError, StructError, zlib.error) as error:
        sys.exit(f"private_tables: {error}")
