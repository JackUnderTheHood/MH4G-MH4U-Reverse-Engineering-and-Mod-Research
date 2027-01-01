"""Build the original Life v6 payloads on freshly generated Combined GP code."""
from __future__ import annotations

import argparse
from pathlib import Path
import json
import sys
import tempfile
import zipfile

import gp
from stage import outside

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "equipment/honing-life/standalone"))
import build_ips


def rebuild(config, regions, out=None):
    if out:
        out = outside(out)
    images = gp.images_for(regions, config)
    refs = json.loads((gp.SOURCE / "references.json").read_text(encoding="utf-8"))
    deliver = {}
    with tempfile.TemporaryDirectory(prefix="life-gp-") as tmp:
        folder = Path(tmp) / "fresh-gp"
        gp.run(regions, folder, config, False)
        for region in regions:
            ref, = [x for x in refs if x["region"] == region and x["variant"] == "combined"]
            with zipfile.ZipFile(folder / ref["filename"]) as archive:
                ips = archive.read(f"load/mods/{ref['title']}/exefs/code.ips")
            records = gp.verify_ips(ips, ref, images[region])
            profile = build_ips.load_profile(region)
            cave = records[profile["cave_base"]]
            gp.require(profile["gp_hooks"] ==
                       {k: int.from_bytes(v, "little") for k, v in records.items() if k != profile["cave_base"]},
                       "GP hook owners changed")
            for fix in ([False, True] if region == "jpn" else [False]):
                version = "v6.1-selector-candidate" if fix else "v6"
                result = build_ips.build_payload(region, images[region], cave, selector_fix=fix)
                parsed = gp.records(result)
                gp.require(all(parsed[k] == v for k, v in records.items() if k != profile["cave_base"]),
                           "A shared GP branch changed")
                gp.require(sum(map(len, parsed.values())) == 896, "Different write footprint")
                deliver[f"{region}-{version}"] = result
    if out:
        out.mkdir(parents=True)
        for name, data in deliver.items():
            (out / name).mkdir()
            (out / name / "code.ips").write_bytes(data)
    return {k: gp.digest(v) for k, v in deliver.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", choices=(*gp.REGIONS, "all"), default="all")
    parser.add_argument("--config", type=Path, required=True, help="Private copy of config.example.json")
    parser.add_argument("--out", type=Path, help="Optional new directory outside the checkout")
    args = parser.parse_args()
    try:
        selected = gp.REGIONS if args.region == "all" else (args.region,)
        print(json.dumps(rebuild(args.config, selected, args.out), indent=2))
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"life: {exc}")
