"""Apply the official QoL release title to each region's checked link."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from integration import VerifiedStages, checked, work_area, runtime_image
from stage import digest, outside, read_json, require

VERSIONS = {"jpn": "1.1.13", "usa": "1.1.8", "eur": "1.1.8"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("--config", "--stages", "--out"):
        parser.add_argument(option, type=Path, required=True)
    args = parser.parse_args()
    out = outside(args.out)
    ledger = read_json(HERE.parent / "research/release-ledger.json")["releases"]
    pilots = VerifiedStages(args.config, args.stages, "qol", VERSIONS)
    work_area(out)
    report = {}
    for region, version in VERSIONS.items():
        spec, = [x for x in ledger if x["version"] == version and x["region"] == region]
        directory = out / region
        directory.mkdir()
        elf = pilots.output(region) / "MH4GMods.elf"
        checked(elf, spec["elf_sha256"])
        before = (pilots.output(region) / "MH4GMods.3gx").read_bytes()
        info = (pilots.directory(region) / "MH4GMods.plgInfo").read_bytes()
        title = (("MH4G" if region == "jpn" else "MH4U") + " Mods - " + version).encode()
        header, count = re.subn(rb"(?m)^Title: [^\r\n]+", b"Title: " + title, info)
        require(count == 1, "Missing or ambiguous packaging title")
        path = directory / "MH4GMods.plgInfo"
        path.write_bytes(header)
        for name in ["MH4GMods.3gx", "repeat.3gx"]:
            target = directory / name
            subprocess.run([pilots.packer, "-s", elf, path, target], cwd=directory, check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            after = checked(target, spec["plugin_sha256"])
            fields = list(map(int, version.split(".")))
            require(after[8:12] == bytes([0, *reversed(fields)]) and title + b"\0" in after,
                    "Wrong display title or numeric version")
            image = runtime_image(after, spec["title_id"])
            require(runtime_image(before, spec["title_id"]) == image, "Runtime image changed")
        report[region] = dict(build=digest(before), plugin=digest(after), image=digest(image))
        print(f"{region}: two release matches for QoL {version}, plugin {digest(after)}")
    (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"promote: {error}")
