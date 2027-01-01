"""Verify regional hook identities and the six official 1.2.8 package manifests offline."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

from native_index import ROOT, address, file_hash, records, require

PORTS = ROOT / "regional"
TOP = ROOT.parent
REGIONS = ("jpn", "usa", "eur")
TARGETS = json.loads((TOP / "catalog/targets.json").read_text(encoding="utf8"))
HEADER = "id component owner phase unit profiles jpn usa eur basis".split()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def render(header, items):
    output = io.StringIO()
    writer = csv.DictWriter(output, header, delimiter="\t", lineterminator="\n",
                            quotechar=None, quoting=csv.QUOTE_NONE)
    writer.writeheader()
    writer.writerows(items)
    return output.getvalue().encode()


def stamp(label):
    return hashlib.sha256(label.encode()).hexdigest()[:14]


def images(config):
    supplied = read(config)["code"]
    checked = {}
    for region, info in TARGETS.items():
        path = Path(supplied[region])
        require(path.is_absolute() and file_hash(path) == info["code_sha256"], f"Wrong {region} code")
        checked[region] = path.read_bytes()
    return checked


def verify_word(code, region, addr, expected):
    start = int(addr, 0) - int(TARGETS[region]["image_base"], 0)
    require(start >= 0 and start % 4 == 0 and start + 4 <= len(code[region]) and
            code[region][start:start+4] == int(expected, 0).to_bytes(4, "little"),
            f"Stock check failed at {region} {addr}")


def sites(code=None):
    catalog = read(TOP / "catalog/hooks.json")["regions"]
    grouped = defaultdict(dict)
    for region in REGIONS:
        data = catalog[region]
        require(not data["feedback7_remove"], "Review removals before merging builds")
        for group, profiles in (("meadow", "meadow;feedback7"), ("feedback7_add", "feedback7")):
            for addr, word, owner, phase, component, unit in data[group]:
                if code is not None:
                    verify_word(code, region, addr, word)
                key = (owner, phase, component, unit, profiles)
                require(region not in grouped[key], f"Ambiguous hook {key}")
                grouped[key][region] = address(int(addr, 0))
    return list(normalize(grouped, "R2", "catalog/hooks.json"))


def normalize(groups, group, basis):
    for key, by_region in sorted(groups.items()):
        owner, phase, component, unit, profiles = key
        yield dict(id=group + "-" + stamp("|".join(key)), component=component, owner=owner, phase=phase,
                   unit=unit, profiles=profiles, **{r: by_region.get(r, "") for r in REGIONS}, basis=basis)


def suite(release):
    receipts = []
    for suffix, platform, cap in (("azahar", "Azahar", 10), ("luma", "Luma3DS", 5)):
        manifest = release / f"manifest-{suffix}.json"
        info = read(manifest)
        require(info["version"] == "1.2.8" and info["status"] == "official" and
                info["platform"] == platform and info["memory_mib"] == cap and
                info["normal_transitions"] and info["terrain"] == "0.12.8" and
                info["hardware_tested"] is False, "Wrong 1.2.8 manifest")
        for region in REGIONS:
            r = info["regions"][region]
            p = (release / r["file"]).resolve()
            require(p.is_relative_to(release.resolve()) and p.stat().st_size == r["bytes"] and
                    file_hash(p) == r["sha256"], f"Wrong package for {region} on {platform}")
            with zipfile.ZipFile(p) as z:
                members = {m.filename: hashlib.sha256(z.read(m)).hexdigest()
                           for m in z.infolist() if not m.is_dir()}
                require(members == r["members"] and len(members) == sum(
                    not m.is_dir() for m in z.infolist()), f"Member mismatch in {region} {platform}")
                require([v for k, v in members.items() if k.lower().endswith(".3gx")] == [r["plugin"]],
                        f"Wrong plugin hash for {region} on {platform}")
            receipts.append(dict(region=region, platform=platform, memory_mib=cap, members=len(members),
                                 package_sha256=r["sha256"], plugin_sha256=r["plugin"],
                                 linked_elf=r["elf"], manifest_sha256=file_hash(manifest)))
    require(len(set(r["plugin_sha256"] for r in receipts[:3])) == 1 and
            len(set(r["plugin_sha256"] for r in receipts[3:])) == 3 and
            sum(r["members"] for r in receipts) == 560, "Unexpected program or package count")
    return receipts


def extensions(code, inputs, releases):
    notes, rows = [], []
    ids = {(r["region"], r["platform"]): r["linked_elf"] for r in releases}
    for group, component, count, source in inputs:
        grouped = defaultdict(dict)
        for region in REGIONS:
            seen = []
            for role, platform in (("az", "Azahar"), ("lm", "Luma3DS")):
                path = source / "evidence" / role / f"{region}-sites.json"
                data = read(path)
                sites_by_region = {}
                for addr, row in data["pilot_sites"].items():
                    verify_word(code, region, addr, row["native"])
                    key = (row["owner"], row["phase"], component, group, "1.2.8 study")
                    require(key not in sites_by_region, f"Ambiguous {group} owner")
                    sites_by_region[key] = address(int(addr, 0))
                require(len(sites_by_region) == count, f"Missing sites for {group}")
                seen.append(sites_by_region)
                notes.append(dict(group=group, region=region, platform=platform, sites=count,
                                  sites_sha256=file_hash(path), tested_elf=data["linked_elf"],
                                  current_manifest_elf=ids[region, platform],
                                  same_build="yes" if data["linked_elf"] == ids[region, platform] else "no"))
            require(seen[0] == seen[1], f"Regional and shared site records differ for {group} {region}")
            for key, loc in seen[0].items():
                grouped[key][region] = loc
        rows.extend(normalize(grouped, group, "study-builds.tsv"))
    return rows, notes


def check():
    path = PORTS / "hook-map.tsv"
    rows = list(records(path))
    original = sites()
    require(rows[:len(original)] == [{k: str(v) for k, v in r.items()} for r in original],
            "Hook locations no longer match the regional inventories")
    require(len({r["id"] for r in rows}) == len(rows), "Duplicate regional identity")
    detail = list(records(PORTS / "study-builds.tsv"))
    builds = list(records(PORTS / "packages-128.tsv"))
    require(len(builds) == 6 and len(detail) == 12 and sum(int(r["members"]) for r in builds) == 560,
            "Incomplete study build list")
    for group, weight in (("Q22", 31), ("Outfits", 4)):
        for reg in REGIONS:
            subset = [r for r in detail if r["group"] == group and r["region"] == reg]
            require(len(subset) == 2 and sum(1 for r in rows if r["unit"] == group and r[reg]) == weight,
                    f"Missing {group} region {reg}")
            for test in subset:
                release = next(r for r in builds if r["region"] == reg and r["platform"] == test["platform"])
                require(test["current_manifest_elf"] == release["linked_elf"] and
                        (test["same_build"] == "yes") == (test["tested_elf"] == release["linked_elf"]),
                        f"Test scope mislabeled: {group} {reg}")
    return rows


def rebuild(config, release, guild, outfits):
    code = images(config)
    records128 = suite(release)
    extra, matched = extensions(code, [("Q22", "qol", 31, guild),
                                       ("Outfits", "layered-equipment", 4, outfits)], records128)
    all_rows = sites(code) + extra
    require(len({a["id"] for a in all_rows}) == len(all_rows), "Identifier collision")
    return {"packages-128.tsv": render(list(records128[0]), records128),
            "study-builds.tsv": render(list(matched[0]), matched),
            "hook-map.tsv": render(HEADER, all_rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("config", "release", "guild", "outfits", "out"):
        parser.add_argument("--" + opt, type=Path)
    args = parser.parse_args()
    roots = (args.config, args.release, args.guild, args.outfits)
    if any(roots) != all(roots) or args.out and not args.release:
        parser.error("provide all four inputs or none")
    try:
        if all(roots):
            result = rebuild(*roots)
            if args.out:
                require(not args.out.exists() and not args.out.resolve().is_relative_to(TOP),
                        "Choose a fresh path outside the repository")
                args.out.mkdir(parents=True)
            for name, data in result.items():
                if args.out:
                    with (args.out / name).open("xb") as f:
                        f.write(data)
                else:
                    require(data == (PORTS / name).read_bytes(), f"Different {name}")
            print("Verified three code images, both sets of study records and six 1.2.8 ZIPs.")
        if not args.out:
            rows = check()
            print(f"{len(rows)} hook identities across the recorded builds.")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, KeyError, StopIteration) as exc:
        print(f"regional verification: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
