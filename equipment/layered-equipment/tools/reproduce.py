"""Rebuild the regional appearance inputs and match 22 Modernized resource paths."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import zlib

import build_assets
import palette
import romfs
import western

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from stage import Sources, digest, outside, read_json, require


def japanese_title(titles):
    """Use the same bounded reader with a private JPN table, without changing the western API."""
    spec = importlib.util.spec_from_file_location("appearance_jpn_romfs", Path(romfs.__file__))
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    reader.TARGETS["jpn"] = ("0011d700", "00000004", build_assets.CODE_HASHES["jpn"])
    return reader.Game(titles, "jpn")


class TitleFile:
    def __init__(self, layer, name):
        self.layer = layer
        self.name = name

    def is_file(self):
        return self.name in self.layer.entries

    def read_bytes(self):
        return self.layer.get(self.name)


class TitleData:
    """Expose names for the equipment model checks. Read only the requested archives."""
    def __init__(self, layer):
        self.layer = layer
        self.names = tuple(Path(n[5:]) for n in layer.entries
                           if n.startswith("data/pl_") and "/" not in n[5:])

    def glob(self, pattern):
        return (name for name in self.names if name.match(pattern))

    def __truediv__(self, name):
        require(name in ("core_common.arc", "core_lobby.arc", "v00a01.arc"),
                "Unexpected Japanese archive")
        return TitleFile(self.layer, "data/" + name)


def select_home(bases, loc, game):
    if game:
        return game.get(f"{loc}/data/v00a01_map.arc")
    order = bases if loc == "ja" else tuple(reversed(bases))
    for base in order:
        path = base / "v00a01.arc"
        if path.is_file():
            return path.read_bytes()
    raise ValueError("Missing JPN home resource v00a01.arc")


def reproduce(args, title=None):
    dest = outside(args.out)
    tables, resources, receipts = {}, {}, {}
    sources = Sources()
    kits = read_json(ROOT / "catalog/kits.json")["kits"]
    paths = read_json(args.config)["code"]
    require(bool(args.base_data) == bool(args.translated_data), "Supply both Japanese data trees or omit both")
    if args.base_data:
        roots = args.base_data, args.translated_data
    else:
        game = title or japanese_title(args.titles)
        roots = TitleData(game.base), TitleData(game.update)
    for region in ("jpn", "usa", "eur"):
        require(paths.get(region), f"Configure code.{region}")
        code = build_assets.checked_code(Path(paths[region]), region)
        target = dest / "source" / region
        japanese = region == "jpn"
        if japanese:
            command = argparse.Namespace(base_data=roots[0], translated_data=roots[1])
            build_assets.jpn(command, code, build_assets.private_output(target))
        else:
            parameters = ["western", "--region", region, "--titles", str(args.titles),
                          "--code", paths[region], "--out", str(target)]
            command = build_assets.parser().parse_args(parameters)
            command.action(command, code, build_assets.private_output(target))
        selected = sources.index["stages"]["modernized-" + region]["sources"]
        members = kits["modern13-" + region + "-azahar"]["members"]
        result = {}
        for path in sorted(target.glob("*.inc")):
            product = path.read_bytes()
            key = selected["source/" + path.name]
            if key in sources.local:
                require(digest(product) == key, "Changed private table " + path.name)
                tables[key] = product
            else:
                require(product.replace(b"\r\n", b"\n") == sources.public(key),
                        "Different linked menu or reader " + path.name)
            result[path.name] = digest(product)

        def verify_resource(name, body):
            expected, = [sha for path, sha, _, _ in members if path.endswith("/romfs/" + name)]
            require(digest(body) == expected, "Different resource " + name + ". Check input and zlib versions")
            result[name] = expected
            resources[expected] = body

        game = None if japanese else romfs.Game(args.titles, region)
        for loc in (("ja", "zh") if japanese else western.LANG):
            lobby = f"data/tm5_lob_{loc}.arc" if japanese else f"{loc}/data/core_lobby.arc"
            home = select_home(roots, loc, game)
            supplemented, _, _ = palette.build((target / lobby).read_bytes(), home, code, not japanese)
            verify_resource(lobby, supplemented)
            if game:
                names = f"{loc}/data/tm5_names.dat"
                verify_resource(names, (target / names).read_bytes())
        receipts[region] = result
    require(set(tables) == {k for k, v in sources.local.items() if v["owner"] == "layered-equipment"},
            "Incomplete set of private appearance tables")
    for folder, group in (("local-inputs", tables), ("kit-inputs", resources)):
        (dest / folder).mkdir()
        for key, body in group.items():
            with (dest / folder / key).open("xb") as stream:
                stream.write(body)
    with (dest / "verification.json").open("x", encoding="utf-8") as stream:
        json.dump(dict(regions=receipts, compressor=zlib.ZLIB_RUNTIME_VERSION), stream, indent=2)
    print(f"Verified {len(tables)} input digests, two regional menu/reader pairs, 12 lobbies and 10 name tables.")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Enable assertions for the private resource checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--base-data", type=Path, help="Optional stock JPN data folder")
    parser.add_argument("--translated-data", type=Path, help="Matching translated JPN data folder")
    parser.add_argument("--titles", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    try:
        reproduce(parser.parse_args())
    except (ValueError, KeyError, OSError, zlib.error) as exc:
        sys.exit(f"appearance: {exc}")
