"""Prepare a complete R2 v1.2.8 build directory from the earlier private inputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile
import zlib

import resources128 as assets
from stage import ROOT, digest, outside, read_json, relative, require

sys.path.insert(0, str(ROOT / "combat/damage-display/plugin-3gx/tools"))
import glyph_inputs
import private_tables
import resource_headers
import valor_contexts


def template():
    inputs = read_json(assets.SOURCES)["compilation"]
    return dict(titles="", meadow="", donors=[""], seven_zip="", dust="",
                compilation={name: "" for name in sorted(inputs)})


def fixed(path, key, label):
    data = path.read_bytes()
    require(digest(data) == key, f"Unexpected {label}. Check the release input manifest")
    return data


def qol(code, title, prior):
    """Measure the stock sprite list with the exact Q17 sword cells in each donor."""
    groups = [private_tables.rotation_groups(code[r], r) for r in assets.release128.REGIONS]
    require(groups[0] == groups[1] == groups[2], "Different Q14 lists")
    raw = title.get("data/quest01.arc")
    common = title.get("data/core_common.arc")
    require(digest(raw) == private_tables.QUEST01 and digest(common) == private_tables.COMMON,
            "Check the Japanese update and localization")
    private_tables.verify_titles(groups[0], private_tables.parse_arc(raw))
    common = private_tables.parse_arc(common)
    stock = private_tables.parse_arc(title.get("data/core_quest.arc"))
    layout, = [body for (name, _), body in stock.items() if name == r"lyt\quest\ui202"]
    spans = []
    for lang in ("ja", "zh"):
        quest = private_tables.parse_arc(prior[f"data/tm5_qst_{lang}.arc"])
        textures = {name.encode("ascii"): data for box in (common, quest) for (name, _), data in box.items()
                    if data.startswith(b"TEX\0")}
        spans.append(private_tables.span_table(layout, textures))
    require(spans[0] == spans[1], "Inconsistent Japanese or translated HUD spans")
    data = (private_tables.render_quests(groups[0]), spans[0])
    return {digest(body): body for line in data for body in (line, line.replace(b"\n", b"\r\n"))}


def valor(code, given):
    decoded = valor_contexts.decode(given["commands"])
    items = valor_contexts.generate(decoded, code)
    hit, size, motion, params = (r"player\hit\pl_we14_hitdata", r"player\hit\pl_we14_hitsize",
                                 r"player\pma\w14\w14_002", r"player\param\pl_w14")
    shared = r"player\param\pl_com"
    w = resource_headers.select_resources(given["w14"], (hit, size, motion, params))
    base = resource_headers.select_resources(given["common"], (shared,))
    sample = json.loads(given["samples"])["resource"]["test60_sheathe_shape_reference"]
    rows = json.loads(given["timing"])["tables"]
    built = [
        resource_headers.hit_header(code["jpn"], w[hit], w[size]),
        resource_headers.saw_header(code["jpn"], w[hit], w[size], w[motion]),
        resource_headers.gauge_header(base[shared], w[params], w[hit], given["xx_text"],
                                      given["xx_cro"], given["xx_rodata"]),
        resource_headers.sheathe_header(sample["motion_directions"]),
    ]
    for k in ("art_jpn", "art_west"):
        previous = given[k].decode("utf8").replace("\r\n", "\n")
        built.append(resource_headers.art_window_extension(previous, rows, k == "art_west"))
    items.update({digest(body): body for body in built})
    return items


def save(path, node):
    with path.open("x", encoding="utf8") as f:
        json.dump(node, f, sort_keys=True, indent=2)
        f.write("\n")


def build(config, recipe, dest):
    require(__debug__, "Run without -O so all comparison checks execute")
    dest = outside(dest)
    setup = read_json(config)
    options = read_json(recipe)
    require(all(options[k] for k in ("titles", "meadow", "donors")) and all(options["donors"]),
            "Provide titles, Meadow and the earlier ARC inputs")
    require(bool(options.get("seven_zip")) != bool(options.get("dust")),
            "Set one of seven_zip and dust")
    targets = read_json(ROOT / "catalog/targets.json")
    code = {r: fixed(Path(setup["code"][r]), row["code_sha256"], r)
            for r, row in targets.items()}
    materials = read_json(assets.SOURCES)["compilation"]
    inputs = options["compilation"]
    require(set(inputs) == set(materials) and all(inputs.values()), "See --example for compilation keys")
    original = {name: fixed(Path(inputs[name]), key, name) for name, key in materials.items()}
    sources = [Path(p) for p in options["donors"]]
    regions = assets.profiles()
    donors = assets.donors(sources, regions)
    prior = {k: donors[v] for k, v in regions["jpn"]["donors"].items()}
    titles = Path(options["titles"])
    pieces = {
        "damage-display": glyph_inputs.generate(original["atlas"]),
        "cb-valor": valor(code, original),
        "qol": qol(code, assets.reproduce.japanese_title(titles), prior),
    }
    home = dest / "resources"
    assets.materialize(argparse.Namespace(
        config=config, titles=titles, donors=sources, meadow=Path(options["meadow"]), out=home,
        seven_zip=Path(options["seven_zip"]) if options.get("seven_zip") else None,
        dust=Path(options["dust"]) if options.get("dust") else None))
    appearance = home / "appearance/local-inputs"
    inventory = read_json(ROOT / "catalog/local-inputs.json")
    pieces["layered-equipment"] = {k: fixed(relative(appearance, k), k, spec["name"])
                                   for k, spec in inventory.items() if spec["owner"] == "layered-equipment"}
    store = dest / "local-inputs"
    store.mkdir()
    for group, items in pieces.items():
        expected = {k for k, v in inventory.items() if v["owner"] == group}
        require(set(items) == expected, f"Unexpected set of {group} tables")
        for key, data in items.items():
            require(digest(data) == key and len(data) == inventory[key]["bytes"], "Invalid private data")
            with relative(store, key).open("xb") as f:
                f.write(data)
    require({p.name for p in store.iterdir()} == set(inventory), "Incomplete compilation set")
    setup["code"] = {k: str(Path(v).resolve()) for k, v in setup["code"].items()}
    for key in ("arm_bin", "sdk"):
        require(setup.get(key), f"Set {key} before preparing the build")
        setup[key] = str(Path(setup[key]).resolve())
    setup["inputs"] = str(store)
    if setup.get("pinyin"):
        setup["pinyin"] = str(Path(setup["pinyin"]).resolve())
    save(dest / "build.json", setup)
    save(dest / "verification.json", dict(
        sources=materials, earlier_archives=sorted(donors), kit_resources=len(assets.release128.plan()["kit_inputs"]),
        by_component={k: sorted(v) for k, v in pieces.items()},
        unchanged_inputs={"compilation": [materials["atlas"]],
                          "weapons": sorted({p["donors"][assets.WEAPON] for p in regions.values()})}))
    print(f"Verified {len(inventory)} private compilation files. Use build.json and resources/kit-inputs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", action="store_true", help="Print a blank private recipe")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--recipe", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.example:
        print(json.dumps(template(), indent=2))
    else:
        require(args.config and args.recipe and args.out, "Set --config, --recipe and --out")
        build(args.config, args.recipe, args.out)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, struct.error, subprocess.CalledProcessError,
            zipfile.BadZipFile, zlib.error) as exc:
        sys.exit(f"prepare128: {exc}")
