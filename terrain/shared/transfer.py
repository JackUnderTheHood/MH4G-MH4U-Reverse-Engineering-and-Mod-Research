"""Validate private terrain transfers and generate platform-specific routed overlays.

The caller supplies original game archives and the separately authored transfer.
No data is downloaded, installed or included with this tool.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import struct
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import zlib


TITLES = {"JPN": "000400000011D700", "USA": "0004000000126300", "EUR": "0004000000126100"}
ROOMS = {
    1: (4, 6, 7, 8, 9), 2: (1, 3, 4, 6, 7, 8, 9), 4: (3, 9),
    5: (3, 5), 15: (1, 2, 3, 4, 6, 7, 8, 9), 17: (2, 3, 4, 5, 10),
    18: (2, 3, 4, 5, 7, 10),
}
QUESTS = {"quest00": 207, "quest01": 301}
QUEST_TYPE = 0x1BBFD18E


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def header_check(data, *, quest=False):
    value = 2166136261
    for byte in data if quest else data[:92]:
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return f"0x{value:08x}"


def names():
    result = []
    for stage, rooms in ROOMS.items():
        result.append(f"m{stage:02}")
        result.extend(f"m{stage:02}a{room:02}" for room in rooms)
    return (*result, "em_data", *QUESTS)


def romfs_key(region, name, *, routed=False):
    require(region in TITLES and name in names(), "Unsupported title or resource")
    prefix = "data" if region == "JPN" or name == "em_data" else "loc/data"
    extension = ".vft" if routed and name in QUESTS else ".arc"
    return prefix + ("/vt/" if routed else "/") + name + extension


def root(region, platform):
    require(region in TITLES and platform in ("Azahar", "Luma3DS"), "Unsupported install layout")
    base = "load/mods" if platform == "Azahar" else "luma/titles"
    return f"{base}/{TITLES[region]}/romfs/"


def read_zip(path):
    with ZipFile(path) as archive:
        result = {}
        for item in archive.infolist():
            key = item.filename
            parsed = PurePosixPath(key)
            require(not item.is_dir() and not parsed.is_absolute() and key == parsed.as_posix()
                    and ".." not in parsed.parts and "\\" not in key and ":" not in key,
                    "Unexpected ZIP member: " + key)
            require(key not in result, "Duplicate ZIP member: " + key)
            result[key] = archive.read(item)
    return result


def write_zip(path, data):
    """Write a fresh archive with stable ordering and timestamps."""
    with ZipFile(path, "x", compression=ZIP_STORED) as archive:
        for name in sorted(data):
            entry = ZipInfo(name, (2026, 12, 21, 0, 0, 0))
            entry.compress_type = ZIP_STORED
            entry.create_system = 0
            entry.external_attr = 32
            archive.writestr(entry, data[name])


def compare_exports(generated, expected):
    result, reference = read_zip(generated), read_zip(expected)
    require(set(result) == set(reference), "Desktop export path set differs")
    require(all(result[key] == reference[key] for key in reference), "Desktop export payload differs")
    return {"members": len(result), "generatedZip": sha(generated.read_bytes()), "expectedZip": sha(expected.read_bytes())}


def parse_arc(data):
    """Read ARC v19 entries, retaining directory order and checking sizes."""
    require(len(data) >= 12 and data[:4] == b"ARC\x00", "ARC magic")
    version, count = struct.unpack_from("<HH", data, 4)
    require(version == 19 and 12 + 80 * count <= len(data), "ARC version or directory")
    end = 12 + 80 * count
    result = {}
    for offset in range(12, end, 80):
        name = data[offset:offset+64].split(b"\0", 1)[0].decode("ascii")
        kind, packed, flags, start = struct.unpack_from("<4I", data, offset+64)
        key = (name, kind)
        require(key not in result and start >= end and packed >= 6 and start + packed <= len(data),
                "ARC entry range or identity " + name)
        inflater = zlib.decompressobj()
        expected = flags & 0xFFFFFF
        raw = inflater.decompress(data[start:start+packed], expected+1)
        require(inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail and len(raw) == expected,
                "ARC expanded size or zlib stream " + name)
        result[key] = raw
        end = start + packed
    return result


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def quest_identity(member, name, quest):
    require(len(member) >= 0xC8 and len(member) <= 0x2800 and len(member) % 4 == 0,
            "Quest member size")
    require(member[:8] == b"\xA0\0\0\0v005", "Unsupported quest member version")
    require(quest == u32(member, 0xC0) & 65535 and (quest < 10000) == (name == "quest00"),
            "Quest identity mismatch")
    require(member[0xC4] in ROOMS, "Unsupported quest stage")
    return member[0xC4], *struct.unpack_from("<III", member, 40)


def apply_quest_record(member, record, enabled):
    """Apply or undo all aligned words atomically in a local immutable copy."""
    require(len(member) == record["length"] and member[0xC4] == record["stage"]
            and u32(member, 0xC0) & 65535 == record["quest"]
            and member[:8] == b"\xA0\0\0\0v005"
            and tuple(struct.unpack_from("<III", member, 40)) == record["headers"],
            "Quest record identity mismatch")
    edits = record["edits"]
    offsets = [row[0] for row in edits]
    require(0 < len(offsets) <= 50 and offsets == sorted(set(offsets)) and
            all(0xC8 <= at <= len(member)-4 and at % 4 == 0 for at in offsets), "Invalid quest word ranges")
    original = all(u32(member, at) == before for at, before, _ in edits)
    changed = all(u32(member, at) == after for at, _, after in edits)
    require(original or changed, "Mixed or unknown quest state")
    new = bytearray(member)
    for at, before, after in edits:
        struct.pack_into("<I", new, at, after if enabled else before)
    return bytes(new)


def make_quest_table(original, edited, name, *, expected_count=None):
    require(name in QUESTS, "Unsupported quest archive")
    before, after = parse_arc(original), parse_arc(edited)
    count = QUESTS[name] if expected_count is None else expected_count
    require(list(before) == list(after) and len(before) == count, "Quest archive member count or order")
    records = []
    ids = set()
    for key, raw in before.items():
        member, kind = key
        updated = after[key]
        require(kind == QUEST_TYPE and len(raw) == len(updated), "Quest member type or size")
        if raw == updated:
            continue
        quest = int(member[-5:])
        stage, *headers = quest_identity(raw, name, quest)
        require(quest not in ids, "Duplicate quest ID")
        ids.add(quest)
        edits = [(at, u32(raw, at), u32(updated, at)) for at in range(0, len(raw), 4)
                 if raw[at:at+4] != updated[at:at+4]]
        record = dict(quest=quest, stage=stage, length=len(raw), headers=tuple(headers), edits=edits)
        require(apply_quest_record(raw, record, True) == updated and
                apply_quest_record(updated, record, False) == raw, "Quest reversal failed")
        records.append(record)
    encoded = bytearray(struct.pack("<II", 0x31544656, len(records)))
    for record in records:
        edits = record["edits"]
        encoded.extend(struct.pack("<7I", record["quest"], record["stage"], record["length"], *record["headers"], len(edits)))
        for edit in edits:
            encoded.extend(struct.pack("<3I", *edit))
    require(len(encoded) < 0x8800, "Quest table exceeds supported capacity")
    return bytes(encoded)


def inventory(master, region, metadata, *, digest_field="result"):
    paths = {root(region, "Azahar") + romfs_key(region, name): name for name in names()}
    require(set(master) == set(paths), "Transfer must contain exactly the 45 expected public paths")
    require(metadata.get("title") == TITLES[region] and set(metadata["files"]) == set(names()), "Metadata region or scope")
    for path, name in paths.items():
        entry = metadata["files"][name]
        require(entry["path"] == path and sha(master[path]) == entry[digest_field], "Resource hash mismatch: " + name)
    return paths


def verify_delta(parent, complete, delta, rollback, region, metadata):
    paths = inventory(complete, region, metadata)
    inventory(parent, region, metadata, digest_field="previous")
    changed = {path for path in paths if parent[path] != complete[path]}
    require(changed == {path for path, name in paths.items() if metadata["files"][name]["action"] == "replace"}, "Unexpected edit scope")
    require(set(delta) == changed == set(rollback), "Delta or rollback scope")
    require({**parent, **delta} == complete and {**complete, **rollback} == parent, "Delta or rollback readback")
    return changed


def assemble_initial(combined, steppe, region, metadata):
    """Reconstruct the initial 47-path public master using its authored ownership rule."""
    files = metadata["files"]
    require(metadata["titleId"] == TITLES[region] and len(files) == 47, "Initial terrain profile")
    combined_paths = {row["path"] for row in files.values() if row["source"] == "combined"}
    steppe_maps = {row["path"] for row in files.values() if row["source"] == "steppe"}
    shared = {row["path"] for name, row in files.items() if name in (*QUESTS, "em_data")}
    require(len(combined_paths) == 41 and len(steppe_maps) == 6 and len(shared) == 3,
            "Unexpected initial ownership")
    require(set(combined) == combined_paths and set(steppe) == steppe_maps | shared,
            "Expected matching Combined 41 and Steppe nine-resource exports")
    master = dict(combined)
    master.update({key: steppe[key] for key in steppe_maps})
    for row in files.values():
        require(sha(master[row["path"]]) == row["sha256"], "Initial resource mismatch: " + row["path"])
    return master


def verify_web_restoration(parent, complete, delta, delta45, region, metadata):
    """Verify the 47-to-45 transition, including two explicit retail fallback files."""
    files = metadata["files"]
    require(metadata["title"] == TITLES[region] and len(files) == 47, "Historical web restore profile")
    fallback = {files[name]["path"] for name in ("m02a05", "m15a05")}
    all_paths = {row["path"] for row in files.values()}
    changed = {row["path"] for row in files.values() if row["action"] == "replace"}
    require(fallback == {row["path"] for row in files.values() if row["action"] == "stock"}, "Unexpected fallback scope")
    require(set(parent) == all_paths and set(complete) == all_paths - fallback
            and set(delta) == changed | fallback and set(delta45) == changed, "Historical resource scope")
    require(delta45 == {key: delta[key] for key in changed}, "Private delta mismatch")
    for row in files.values():
        key = row["path"]
        require(sha(parent[key]) == row["previous"], "Initial resource mismatch: " + key)
        data = delta[key] if key in fallback else complete[key]
        require(sha(data) == row["result"], "Restored resource mismatch: " + key)
        if key in fallback:
            require(sha(data) == row["original"], "Fallback is not the pinned original resource")
    require({key: value for key, value in {**parent, **delta}.items() if key not in fallback} == complete,
            "Web restoration readback")
    return changed, fallback


def routed_overlay(master, stock, region, platform, metadata):
    """Return the switched data resources, without the separately built runtime plugin."""
    paths = inventory(master, region, metadata)
    result = {}
    for path, name in paths.items():
        data = master[path]
        if name in QUESTS:
            original = stock[name]
            require(sha(original) == metadata["files"][name]["original"], "Wrong regional original quest archive: " + name)
            data = make_quest_table(original, data, name)
        else:
            require(data[:4] == b"ARC\x00" and len(data) >= 92, "Invalid terrain archive: " + name)
        result[root(region, platform) + romfs_key(region, name, routed=True)] = data
    return result


def describe_overlay(overlay, region, platform):
    prefix = root(region, platform)
    result = {}
    for name in names():
        key = romfs_key(region, name, routed=True)
        data = overlay[prefix + key]
        quest = name in QUESTS
        is_map = name.startswith("m")
        stage = int(name[1:3]) if is_map else 0
        room = int(name[4:6]) if len(name) == 6 and is_map else 0
        result[key] = dict(sha256=sha(data), bytes=len(data), check=header_check(data, quest=quest),
                           stage=stage, room=room, kind="quest" if quest else "room" if room else "stage" if stage else "enemy")
    return {"title": TITLES[region], "files": result}


def load_stock_quests(region, stock_romfs=None, title_root=None):
    """Read only the two effective original quest archives needed for VFT1."""
    if stock_romfs is not None:
        return {name: (stock_romfs / romfs_key(region, name)).read_bytes() for name in QUESTS}
    require(title_root is not None, "Supply original effective RomFS or an unencrypted title root")
    reader = Path(__file__).resolve().parents[1] / "flattened-terrain/authoring/local/baseline/regional/mh4u/romfs.py"
    spec = importlib.util.spec_from_file_location("mh4t_title_reader", reader)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    game = module.Game(title_root, region.lower())
    result = {}
    for name in QUESTS:
        key = romfs_key(region, name)
        result[name] = (game.update if key in game.update.entries else game.base).get(key)
    return result


def compare_private_routes(overlay, region, platform, directory, manifest):
    """Compare generated data with an independently preserved official route store."""
    descriptors = describe_overlay(overlay, region, platform)
    require(manifest["title"] == descriptors["title"] and set(manifest["files"]) == set(descriptors["files"]),
            "Official route identity or scope")
    prefix = root(region, platform)
    for data_path, info in descriptors["files"].items():
        official = manifest["files"][data_path]
        require(info["sha256"] == official["sha256"] and info["bytes"] == official["bytes"]
                and int(info["check"], 16) == int(official["check"], 16), "Official route descriptor mismatch: " + data_path)
        require(overlay[prefix + data_path] == (directory / data_path).read_bytes(), "Official routed bytes differ: " + data_path)
    return descriptors


def verify_routed_delta(parent, complete, delta, rollback, stock, region, metadata, platform, official_dir, official):
    changed = verify_delta(parent, complete, delta, rollback, region, metadata)
    before_meta = {**metadata, "files": {key: {**row, "result": row["previous"]} for key, row in metadata["files"].items()}}
    before = routed_overlay(parent, stock, region, platform, before_meta)
    after = routed_overlay(complete, stock, region, platform, metadata)
    expected = {root(region, platform) + romfs_key(region, PurePosixPath(key).stem, routed=True) for key in changed}
    require({key for key in after if before[key] != after[key]} == expected, "Private routed delta scope does not match the authored change")
    descriptor = compare_private_routes(after, region, platform, official_dir, official)
    table_rows = {key: u32(after[root(region, platform) + key], 4) for key in descriptor["files"] if key.endswith(".vft")}
    return {"routes": len(after), "changedRoutes": sorted(expected), "questRows": table_rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compare = sub.add_parser("compare-exports")
    compare.add_argument("--generated", required=True, type=Path)
    compare.add_argument("--expected", required=True, type=Path)
    for command in ("verify", "route"):
        tool = sub.add_parser(command)
        tool.add_argument("--region", choices=TITLES, required=True)
        tool.add_argument("--metadata", type=Path, required=True, help="Regional mapping.json")
        tool.add_argument("--complete", type=Path, required=True, help="Private complete regional terrain master")
    initial = sub.add_parser("assemble-initial")
    initial.add_argument("--region", choices=TITLES, required=True)
    initial.add_argument("--metadata", required=True, type=Path)
    initial.add_argument("--combined", required=True, type=Path)
    initial.add_argument("--steppe", required=True, type=Path)
    initial.add_argument("--output", required=True, type=Path)
    web = sub.add_parser("verify-web-restoration")
    web.add_argument("--region", choices=TITLES, required=True)
    web.add_argument("--metadata", required=True, type=Path)
    for flag in ("parent", "complete", "delta", "delta45"):
        web.add_argument("--" + flag, required=True, type=Path)
    verify = sub.choices["verify"]
    verify.add_argument("--parent", type=Path, required=True)
    verify.add_argument("--delta", type=Path, required=True)
    verify.add_argument("--rollback", type=Path, required=True)
    route = sub.choices["route"]
    stock = route.add_mutually_exclusive_group(required=True)
    stock.add_argument("--stock-romfs", type=Path, help="Effective original regional RomFS with update quest archives")
    stock.add_argument("--title-root", type=Path, help="Read the effective quest source from an original unencrypted title arrangement")
    route.add_argument("--platform", choices=("Azahar", "Luma3DS"), required=True)
    route.add_argument("--output", type=Path, required=True, help="Fresh private ZIP output")
    route.add_argument("--report", type=Path, help="Optional fresh resource descriptor JSON for the plugin build")
    replay = sub.add_parser("verify-routed")
    replay.add_argument("--region", choices=TITLES, required=True)
    replay.add_argument("--metadata", type=Path, required=True)
    for flag in ("parent", "complete", "delta", "rollback"):
        replay.add_argument("--" + flag, type=Path, required=True)
    replay.add_argument("--platform", choices=("Azahar", "Luma3DS", "both"), default="both")
    stock = replay.add_mutually_exclusive_group(required=True)
    stock.add_argument("--stock-romfs", type=Path)
    stock.add_argument("--title-root", type=Path)
    replay.add_argument("--official-dir", type=Path, required=True, help="Read-only official private route root for this region")
    replay.add_argument("--official-manifest", type=Path, required=True, help="Read-only official resource descriptor JSON")
    args = parser.parse_args()
    try:
        if args.command == "compare-exports":
            print("PASS " + json.dumps(compare_exports(args.generated, args.expected), sort_keys=True))
            return
        mapping = json.loads(args.metadata.read_text(encoding="utf-8-sig"))[args.region]
        if args.command == "assemble-initial":
            payload = assemble_initial(read_zip(args.combined), read_zip(args.steppe), args.region, mapping)
            write_zip(args.output, payload)
            require(read_zip(args.output) == payload, "Initial union readback")
            if "completeSha256" in mapping:
                require(sha(args.output.read_bytes()) == mapping["completeSha256"], "Historical initial ZIP identity drift")
            print("PASS: 47 initial resources. Combined owns three shared actor archives.")
            return
        complete = read_zip(args.complete)
        if args.command == "verify-web-restoration":
            changed, fallback = verify_web_restoration(read_zip(args.parent), complete, read_zip(args.delta),
                                                      read_zip(args.delta45), args.region, mapping)
            print(f"PASS: {len(changed)} replacements and {len(fallback)} stock room fallbacks.")
        elif args.command == "verify":
            changed = verify_delta(read_zip(args.parent), complete, read_zip(args.delta),
                                   read_zip(args.rollback), args.region, mapping)
            print(f"PASS: {len(changed)} replacements, full inventory and rollback.")
        elif args.command == "verify-routed":
            original = load_stock_quests(args.region, args.stock_romfs, args.title_root)
            parent, delta, rollback = map(read_zip, (args.parent, args.delta, args.rollback))
            official = json.loads(args.official_manifest.read_text(encoding="utf-8-sig"))
            platforms = ("Azahar", "Luma3DS") if args.platform == "both" else (args.platform,)
            for platform in platforms:
                result = verify_routed_delta(parent, complete, delta, rollback, original, args.region, mapping, platform,
                                             args.official_dir, official)
                print("PASS " + platform + " " + json.dumps(result, sort_keys=True))
        else:
            require(not args.output.exists() and (args.report is None or not args.report.exists()), "Select fresh output paths")
            stock = load_stock_quests(args.region, args.stock_romfs, args.title_root)
            overlay = routed_overlay(complete, stock, args.region, args.platform, mapping)
            write_zip(args.output, overlay)
            require(read_zip(args.output) == overlay, "ZIP readback")
            if args.report is not None:
                with args.report.open("x", encoding="utf8") as report:
                    json.dump(describe_overlay(overlay, args.region, args.platform), report, indent=2, sort_keys=True)
                    report.write("\n")
            print(f"PASS: {len(overlay)} private paths, platform layout, readback. No plugin or install action.")
    except (OSError, ValueError, KeyError, zlib.error, struct.error) as error:
        parser.exit(1, "Terrain transfer refused: " + str(error) + "\nSupply the matching, private regional original and pinned transfer inputs.\n")


if __name__ == "__main__":
    main()
