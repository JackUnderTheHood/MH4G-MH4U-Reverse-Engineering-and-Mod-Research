"""Regenerate appearance catalogs and layouts from user-supplied private game data."""

import argparse
import json
from pathlib import Path

import catalog
import inventory
import layout
import palette
import romfs
import romfs_names
import typography
import western


HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[2]
CODE_HASHES = {
    "jpn": "eb2b6b9c4bc10d2c9ea5b00d05e87a6a5bbad4768298b17c6d24e8f50f6283d5",
    **{region: spec[2] for region, spec in romfs.TARGETS.items()},
}


def private_output(path):
    path = path.resolve()
    if path.is_relative_to(REPOSITORY):
        raise ValueError("Generated game assets must be written outside the source repository")
    if path.exists() and any(path.iterdir()):
        raise ValueError("Select a new or empty output directory")
    path.mkdir(parents=True, exist_ok=True)
    return path


def checked_code(path, region):
    code = path.read_bytes()
    if layout.digest(code) != CODE_HASHES[region]:
        raise ValueError(f"Unexpected {region.upper()} update executable; consult the build fingerprints")
    return code


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def jpn(args, code, out):
    roots = (args.base_data, args.translated_data)
    generated = catalog.generate(code, roots[0] / "core_common.arc", roots, out)
    reports = {}
    for locale, root in zip(catalog.LOCALES, roots, strict=True):
        source = (root / "core_lobby.arc").read_bytes()
        result, info = layout.patch_lobby(source, catalog=True)
        if info["locale"] != locale:
            raise ValueError(f"Expected a {locale} lobby archive")
        dest = out / f"data/tm5_lob_{locale}.arc"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(result)
        reports[locale] = info
    save(out / "generation.json", {"region": "jpn", "code_sha256": layout.digest(code),
                                  "armor_rows": len(generated["rows"]),
                                  "weapon_counts": generated["weapon_counts"], "layouts": reports})


def west(args, code, out):
    game = romfs.Game(args.titles, args.region)
    commons = {loc: game.archive(loc, "common") for loc in western.LANG}
    widths, font = western.font_metrics(commons["eng"])
    if any(western.font_metrics(arc) != (widths, font) for arc in commons.values()):
        raise ValueError("Unexpected variation between the five western fonts")
    source = western.load(HERE / "messages.tsv")
    start = western.load(args.start_labels)
    if not args.early_menu:
        western.regional_text(source, start, commons, args.region)
    messages = {}
    reports = {}
    for loc, common in commons.items():
        western.check_widgets(common, loc)
        messages[loc] = western.expand(source[loc], common, loc)
        lobby, info = western.lobby(game.archive(loc, "lobby"), loc, messages[loc])
        dest = out / loc / "data/core_lobby.arc"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(lobby)
        reports[loc] = info
    records, tables = western.catalog_rows({args.region: code}, {args.region: game}, commons, widths)
    for resource in inventory.WEAPONS:
        grades = sorted({row["rarity"] for row in records[resource] if row["show"] and row["relic"]})
        for terms in messages.values():
            for grade in grades:
                terms[f"relic_{resource}_{grade}"] = terms["rarity"] + " " + " ".join(
                    f"[{other}]" if other == grade else str(other) for other in grades)
    summary = inventory.generate(records, messages, widths, out)
    western.generate(messages, start, widths, out, widened=not args.early_menu)
    armor = json.loads((out / "sets.json").read_text(encoding="utf-8"))
    metrics = typography.budget(commons, armor, records, source, start, out, widened=not args.early_menu)
    inventory_file = out / "inventory.inc"
    localized = inventory_file.read_text(encoding="utf-8")
    reduced, files = romfs_names.export(localized)
    inventory_file.write_text(reduced, encoding="utf-8", newline="\n")
    (out / "catalog_reader.inc").write_text(romfs_names.render_reader(args.region, code, files), encoding="utf-8", newline="\n")
    for relative, data in files.items():
        dest = out / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    save(out / "generation.json", {"region": args.region, "code_sha256": layout.digest(code),
                                  "font_sha256": font, "inventory": summary, "definitions": tables,
                                  "metrics": metrics, "layouts": reports,
                                  "name_tables": {name: layout.digest(data) for name, data in files.items()}})


def hall_palette(args, code, out):
    data, rows, note = palette.build(args.lobby.read_bytes(), args.home_map.read_bytes(), code, args.region != "jpn")
    (out / "core_lobby.arc").write_bytes(data)
    save(out / "palette.json", {"region": args.region, "rows": rows, "evidence": note})


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="operation", required=True)
    japanese = commands.add_parser("jpn", help="Generate the Japanese and Chinese catalog and Item Box layouts")
    japanese.set_defaults(region="jpn", action=jpn)
    japanese.add_argument("--base-data", type=Path, required=True)
    japanese.add_argument("--translated-data", type=Path, required=True)
    western_cli = commands.add_parser("western", help="Generate title-specific western catalogs and layouts")
    western_cli.set_defaults(action=west)
    western_cli.add_argument("--region", choices=("usa", "eur"), required=True)
    western_cli.add_argument("--titles", type=Path, required=True, help="Directory containing unencrypted base and update title trees")
    western_cli.add_argument("--early-menu", action="store_true", help="Use the original narrow START menu and labels")
    western_cli.add_argument("--start-labels", type=Path, default=HERE / "start-baseline.tsv")
    hall = commands.add_parser("palette", help="Append a supplemental hall-only pigment layout to a generated lobby")
    hall.set_defaults(action=hall_palette)
    hall.add_argument("--region", choices=tuple(CODE_HASHES), required=True)
    hall.add_argument("--lobby", type=Path, required=True)
    hall.add_argument("--home-map", type=Path, required=True)
    for command in commands.choices.values():
        command.add_argument("--code", type=Path, required=True)
        command.add_argument("--out", type=Path, required=True)
    return cli


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    args = parser().parse_args()
    try:
        code = checked_code(args.code, args.region)
        args.action(args, code, private_output(args.out))
    except (ValueError, OSError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
