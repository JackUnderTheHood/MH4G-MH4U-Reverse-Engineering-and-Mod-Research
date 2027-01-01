"""Recover MapFix background resources from matching local USA and EUR titles."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "equipment/layered-equipment/tools")]
from stage import digest, outside, read_json, require
from romfs import Game

REGIONS = ("usa", "eur")
LANGUAGES = ("eng", "fre", "ger", "ita", "spa")
MAPS = (2, 4, 5, 15, 17, 18)


def expected(region, book):
    tags = [f"{profile}-{region}-{platform}" for profile in ("meadow", "feedback7")
            for platform in ("azahar", "luma")]
    names = {f"{lang}/data/vt/m{number:02}_map.arc" for lang in LANGUAGES for number in MAPS}
    targets = []
    for tag in tags:
        items = {path.split("/romfs/")[-1]: key for path, key, _, product in book[tag]["members"]
                 if not product and path.endswith("_map.arc")}
        require(set(items) == names, f"Unexpected localized background set in {tag}")
        targets.append(items)
    require(all(t == targets[0] for t in targets), f"Background revision diverged for {region}")
    return targets[0]


def gather(titles, book):
    contents = {}
    for region in REGIONS:
        game = Game(titles, region)
        for path, key in expected(region, book).items():
            body = game.get(path.replace("/vt/", "/"))
            require(digest(body) == key, f"Wrong regional map archive for {region} {path}")
            contents[key] = body
    return contents


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--titles", type=Path, required=True, help="Unencrypted title root with USA and EUR")
    parser.add_argument("--out", type=Path, help="Optional new external kit resource store")
    args = parser.parse_args()
    try:
        bodies = gather(args.titles, read_json(ROOT / "catalog/kits.json")["kits"])
        if args.out:
            dest = outside(args.out)
            dest.mkdir(parents=True)
            for key, body in bodies.items():
                with (dest / key).open("xb") as stream:
                    stream.write(body)
        print(f"Verified 60 source routes across eight Western kits. {len(bodies)} distinct private assets.")
    except (KeyError, OSError, ValueError) as exc:
        sys.exit(f"route_maps: {exc}")
