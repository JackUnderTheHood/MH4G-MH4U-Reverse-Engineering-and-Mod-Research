"""Build R2 v1.2.8 resources from private titles, Meadow transfers and earlier Art donors."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile
import zlib

import kits
import release128
from stage import ROOT, digest, outside, read_json, relative, require

sys.path[:0] = [str(ROOT / p) for p in ("equipment/layered-equipment/tools", "qol/tools",
                                        "terrain/shared", "weapons/charge-blade/valor/tools")]
import common_arts
import outfit_lobby
import quest_arts
import reproduce
import romfs
import route_maps
import transfer

SOURCES = ROOT / "integrations/valor-flattened-terrain/resources.json"
TERRAIN = ROOT / "terrain/flattened-terrain/recipes/0.12.8-meadow/regional-hashes.json"
WEAPON = "data/pl_w14.arc"


def profiles():
    source = read_json(SOURCES)
    require(source["version"] == 1, "Unknown asset manifest")
    targets = read_json(ROOT / "catalog/targets.json")
    profiles = source["regions"]
    require(set(profiles) == set(release128.REGIONS), "Incomplete resource profiles")
    for r, rec in profiles.items():
        title = targets[r]["title_id"]
        require(title == transfer.TITLES[r.upper()], "Wrong title for terrain")
        stock = {f"data/pl_w{i:02}.arc" for i in range(16)} - {WEAPON}
        require(set(rec["stock"]) == stock, "Unexpected stock Art scope")
        locales = ({"data/tm5_qst_ja.arc", "data/tm5_qst_zh.arc"} if r == "jpn" else
                   {f"{language}/data/core_quest.arc" for language in route_maps.LANGUAGES})
        require(set(rec["donors"]) == locales | {WEAPON}, "Unexpected private donor scope")
    return profiles


def routes(region, book):
    """Use the lobby before the final three v1.2.8 rows, as required by kits.py."""
    result = {}
    for platform in ("azahar", "luma"):
        kit = book[f"r2v128-{region}-{platform}"]
        plan = {p.split("/romfs/")[-1]: kit["layouts"].get(key, key)
                for p, key, _, compiled in kit["members"] if not compiled}
        require(len(plan) == len(kit["members"]) - 1 and (not result or result == plan),
                "A route differs between platforms")
        result = plan
    return result


def donors(roots, regions):
    """Read only registered names or hashes. Never unpack an arbitrary ZIP tree."""
    wanted = {}
    for r, rec in regions.items():
        prefix = transfer.root(r.upper(), "Azahar")
        for name, key in rec["donors"].items():
            wanted.setdefault(key, []).extend((key, prefix + name, r + "/" + name, name))
    found = {}

    def accept(body):
        key = digest(body)
        if key in wanted:
            found[key] = body

    for source in roots:
        if source.is_dir():
            for key, names in wanted.items():
                if key in found:
                    continue
                for name in names:
                    file = relative(source, name)
                    if file.is_file() and file.stat().st_size < (32 << 20):
                        accept(file.read_bytes())
                        if key in found:
                            break
        elif source.is_file() and zipfile.is_zipfile(source):
            allowed = {path for names in wanted.values() for path in names}
            with zipfile.ZipFile(source) as archive:
                for item in archive.infolist():
                    if item.filename in allowed and item.file_size < (32 << 20):
                        accept(archive.read(item))
        else:
            require(source.is_file() and source.stat().st_size < (32 << 20),
                    "Expected a donor file, root or registered archive")
            accept(source.read_bytes())
    missing = sorted(set(wanted) - set(found))
    require(not missing, "Need earlier Art donors\n" + "\n".join(wanted[h][-1] + " " + h for h in missing))
    return found


def meadow(region, folder, game):
    upper = region.upper()
    meta = read_json(TERRAIN)[upper]
    recipe = meta["packages"]["Complete45"]
    archive = relative(folder, recipe["path"])
    require(archive.stat().st_size == recipe["size"] and digest(archive.read_bytes()) == recipe["sha256"],
            f"Wrong Meadow transfer for {region}")
    master = transfer.read_zip(archive)
    stock = {k: game.get(transfer.romfs_key(upper, k)) for k in transfer.QUESTS}
    result = transfer.routed_overlay(master, stock, upper, "Azahar", meta)
    return {p.split("/romfs/")[-1]: value for p, value in result.items()}


def materialize(args):
    require(__debug__, "Run with assertions enabled")
    dest = outside(args.out)
    spec = profiles()
    source = donors(args.donors, spec)
    book = read_json(kits.BOOK)["kits"]
    maps = route_maps.gather(args.titles, book)
    games = {r: reproduce.japanese_title(args.titles) if r == "jpn" else romfs.Game(args.titles, r)
             for r in release128.REGIONS}
    private = read_json(args.config)
    for r in games:
        require(digest(Path(private["code"][r]).read_bytes())
                == read_json(ROOT / "catalog/targets.json")[r]["code_sha256"], "Wrong code for " + r)

    dest.mkdir(parents=True)
    base = dest / "appearance"
    reproduce.reproduce(argparse.Namespace(out=base, config=args.config, base_data=None,
                                          translated_data=None, titles=args.titles), games["jpn"])
    first = spec["jpn"]["donors"]["data/tm5_qst_ja.arc"]
    raw = quest_arts.revised(source[first])
    dust = (quest_arts.deflate(raw, args.seven_zip, dest) if args.seven_zip
            else quest_arts.checked_stream(raw, args.dust.read_bytes()))
    out = dest / "kit-inputs"
    out.mkdir()
    builds, produced = {}, {}
    for region, game in games.items():
        plan = routes(region, book)
        prior = spec[region]["donors"]
        blade = source[prior[WEAPON]]
        donor = common_arts.Donor(blade)
        terrain = meadow(region, args.meadow, game)
        appearance = read_json(base / "verification.json")["regions"][region]
        records = {}
        for path, expected in plan.items():
            if path == WEAPON:
                data, route = blade, "retained W14 donor"
            elif path in prior:
                data, route = quest_arts.build(source[prior[path]], dust), "quest HUD and Slide"
            elif path in spec[region]["stock"]:
                original = game.get(path)
                require(digest(original) == spec[region]["stock"][path], "Wrong weapon input " + path)
                data, route = common_arts.build(original, donor), "common Arts"
            elif path in terrain:
                data = terrain[path]
                route = "quest edits" if path.endswith(".vft") else "Meadow transfer"
            elif expected in maps:
                data, route = maps[expected], "title background"
            else:
                body = relative(base / "kit-inputs", appearance[path]).read_bytes()
                if path.endswith("tm5_names.dat"):
                    data, route = body, "appearance names"
                else:
                    language = path[-6:-4] if region == "jpn" else path.split("/")[0]
                    data, route = outfit_lobby.arts(body, language), "Hunter Arts menu"
            require(digest(data) == expected, f"Rebuild differs at {region}/{path}")
            if expected not in produced:
                with relative(out, expected).open("xb") as target:
                    target.write(data)
                produced[expected] = route
            require(produced[expected] == route, "Conflicting resource provenance")
            records[path] = dict(sha256=expected, route=route, size=len(data))
        builds[region] = records
        print(region, len(records), "resource routes verified", flush=True)
    release128.check_assets(out)
    require(set(produced) == set(release128.plan()["kit_inputs"]), "Private resource inventory drift")
    receipt = dict(regions=builds, digest_counts=dict(Counter(produced.values())),
                   donor_count=len(source), slide=digest(dust), zlib=zlib.ZLIB_RUNTIME_VERSION)
    with (dest / "verification.json").open("x", encoding="utf8") as f:
        json.dump(receipt, f, indent=2, sort_keys=True)
        f.write("\n")
    print(len(produced), "distinct resources verified. Two W14 donor archives retained unchanged.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="Private code paths")
    parser.add_argument("--titles", required=True, type=Path, help="Local unencrypted three-region titles")
    parser.add_argument("--donors", required=True, action="append", type=Path, help="Prior Art input, repeatable")
    parser.add_argument("--meadow", required=True, type=Path, help="Rebuilt Meadow root containing Azahar/")
    parser.add_argument("--out", required=True, type=Path, help="New external resource workspace")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--seven-zip", type=Path, help="7z executable to recreate the size-matched stream")
    choice.add_argument("--dust", type=Path, help="Previously verified private Slide stream")
    materialize(parser.parse_args())


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, struct.error, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        sys.exit(f"resources128: {exc}")
