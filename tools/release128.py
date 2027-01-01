"""List private dependencies or independently check an R2 v1.2.8 build."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import sys
import zipfile

import kits
from stage import ROOT, Sources, digest, read_json, relative, require

FAMILY = "r2v128"
REGIONS = ("jpn", "usa", "eur")
LABELS = tuple(FAMILY + "-" + r for r in REGIONS)
STEM = "MH4-Valor-Regional"
MIB = 1 << 20


def selected(book):
    result = {k: v for k, v in book["kits"].items() if v["family"] == FAMILY}
    wanted = {label + "-" + p for label in LABELS for p in ("azahar", "luma")}
    require(set(result) == wanted | {"r2v128-jpn-both"}, "Incomplete v1.2.8 release set")
    return result


def plan():
    """All paths below are repository identifiers or names inside a build."""
    src = Sources()
    local = {key: dict(row, stages=sorted(set(row["stages"]) & set(LABELS)))
             for key, row in src.local.items() if set(LABELS) & set(row["stages"])}
    book = read_json(kits.BOOK)
    specs = selected(book)
    parents = {h: book["local"][h] for h in sorted(kits.inputs_for(specs))}
    layouts = {k: v for s in specs.values() for k, v in s["layouts"].items()}
    return dict(targets=src.targets, sdk_manifest="shared/build/dependencies.lock.json",
                sdk_headers="shared/build/headers.json", inputs=local,
                generated_sources=src.index["stages"][LABELS[0]]["generated"],
                kit_inputs=parents, generated_lobbies=layouts,
                archives={k: s["sha256"] for k, s in specs.items()})


def check_assets(vault):
    for key, row in plan()["kit_inputs"].items():
        path = relative(vault, key)
        require(path.is_file() and path.stat().st_size == row["bytes"]
                and digest(path.read_bytes()) == key, f"Missing or wrong {row['leaf']} ({key})")


def header(data, titles, expected_end):
    """Use the original conservative reservation, including its extra page on a boundary."""
    require(len(data) >= 256 and data[:8] == b"3GX$0002", "Unexpected 3GX version")
    count, start = struct.unpack_from("<II", data, 0x80)
    require(count == len(titles) and count in (1, 3) and start + 4 * count <= len(data),
            "Wrong title list bounds")
    actual = struct.unpack_from(f"<{count}I", data, start)
    require(actual == tuple(int(title[-8:], 16) for title in titles), "Wrong target IDs")
    require(struct.unpack_from("<I", data, 0x30)[0] == (0x23 if count == 1 else 0x2B),
            "Wrong memory mode")
    require(struct.unpack_from("<3I", data, 0x88) == (0, 0, 0), "Unexpected symbol trailer")
    image = 256 + sum(struct.unpack_from("<4I", data, 100))
    require(image == expected_end, "Header and ELF disagree on the end of BSS")
    block = (5 if count == 1 else 10) * MIB
    pages = (image + 4096) & ~4095
    tail = block - pages - 0xA9000 - 8192 - MIB
    require(tail >= MIB, "Below the release reservation")
    return dict(block=block, image=image, charged=pages, tail=tail, margin=tail - MIB)


def pinned(folder, name, key):
    data = relative(folder, name).read_bytes()
    require(digest(data) == key, f"Identity mismatch in {folder.name}/{name}")
    return data


def check_linked(directory):
    variants = read_json(ROOT / "integrations/valor-flattened-terrain/releases.json")["variants"]
    src = Sources()
    reports = {}
    for mode in ("universal", *REGIONS):
        d = relative(directory, mode + "/preview")
        row = variants[FAMILY + "-" + mode]
        profiles = REGIONS if mode == "universal" else (mode,)
        require(row["targets"] == [src.targets[r]["title_id"] for r in profiles],
                f"Target drift in {mode}")
        pinned(d, STEM + ".elf", row["elf"])
        data = pinned(d, STEM + ".3gx", row["plugin"])
        require(len(data) == row["bytes"], f"Truncated 3GX for {mode}")
        end = int(row["memory"]["end_bss"], 16) - 0x07000000
        memory = header(data, row["targets"], end)
        require(memory["block"] == row["memory"]["declared_block"], "Declared block drift")
        require(set(row["profiles"]) == set(profiles), f"Unexpected banks for {mode}")
        for r in profiles:
            bank = row["profiles"][r]
            expect = src.index["stages"][FAMILY + "-" + r]["artifacts"]
            require(bank["pilot"] == expect["MH4GMods.elf"], f"Wrong pilot for {mode}/{r}")
            pinned(d, r + ".symbols", bank["map"])
            pinned(d, r + ".o", bank["object"])
            if mode != "universal":
                left = relative(d, r + ".partial.o").read_bytes()
                right = relative(directory, f"universal/preview/{r}.partial.o").read_bytes()
                require(left == right, f"Different input banks for {r}")
                base = variants[FAMILY + "-universal"]["profiles"][r]
                require(all(bank[k] == base[k] for k in ("initializers", "bss", "alignment")),
                        f"Profile drift in {r}")
        reports[mode] = dict(memory=memory, bytes=len(data), elf=row["elf"], plugin=row["plugin"])
    return reports


def check_kits(directory, built):
    rows = {}
    for label, recipe in selected(read_json(kits.BOOK)).items():
        path = relative(relative(directory, label), recipe["filename"])
        require(path.stat().st_size == recipe["bytes"] and digest(path.read_bytes()) == recipe["sha256"],
                f"Archive differs at {label}. Check ZIP writer and compressor")
        with zipfile.ZipFile(path) as archive:
            require(archive.namelist() == [r[0] for r in recipe["members"]], "Changed member order")
            for name, key, _, source in recipe["members"]:
                value = archive.read(name)
                require(digest(value) == key, f"Member differs at {label}/{name}")
                if source:
                    require(value == relative(built, source).read_bytes(), f"Unrelated plugin in {name}")
            rows[label] = dict(members=len(archive.namelist()), sha256=recipe["sha256"])
    return rows


def verify(built, archives=None):
    src = Sources()
    pilots = {}
    for label in LABELS:
        artifacts = src.index["stages"][label]["artifacts"]
        folder = relative(built, "stages/" + label + "/outputs/preview")
        for name, key in artifacts.items():
            pinned(folder, name, key)
        pilots[label] = len(artifacts)
    result = dict(pilots=pilots, links=check_linked(relative(built, FAMILY)))
    if archives is not None:
        result["kits"] = check_kits(archives, built)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="Print the private input manifest")
    mode.add_argument("--built", type=Path, help="External build_all output")
    parser.add_argument("--kits", type=Path, help="Include the seven exact archives")
    args = parser.parse_args()
    require(args.built or not args.kits, "--kits requires --built")
    result = plan() if args.plan else verify(args.built, args.kits)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        sys.exit(f"release128: {error}")
