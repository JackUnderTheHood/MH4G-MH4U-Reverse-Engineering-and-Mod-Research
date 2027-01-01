"""Repack the verified 1.2.1 ELF files with the original v1.3 release labels."""
from pathlib import Path
import argparse
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from integration import VerifiedStages, checked, work_area, runtime_image
from stage import digest, outside, read_json, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("--config", "--stages", "--out"):
        parser.add_argument(option, type=Path, required=True)
    args = parser.parse_args()
    out = outside(args.out)
    baseline = read_json(HERE / "promotion.json")
    pilots = VerifiedStages(args.config, args.stages, "modernized", baseline["regions"])
    work_area(out)
    results = {}
    for r, spec in baseline["regions"].items():
        directory = out / r
        directory.mkdir()
        elf = pilots.output(r) / "MH4GMods.elf"
        checked(elf, spec["elf"])
        old = checked(pilots.output(r) / "MH4GMods.3gx", spec["previous"])
        info = (pilots.directory(r) / "MH4GMods.plgInfo").read_text(encoding="ascii")
        prior = "MH4GMH4U Modernized Pack V1.2.1"
        require(info.count(prior) == 2 and "Minor: 2\n  Revision: 1" in info,
                "Expected the V1.2.1 labeling template")
        info = info.replace(prior, baseline["name"]).replace("Minor: 2\n  Revision: 1", "Minor: 3\n  Revision: 0")
        header = directory / "MH4GMods.plgInfo"
        header.write_bytes(info.encode("ascii"))
        for name in ["MH4GMods.3gx", "repeat.3gx"]:
            plugin = directory / name
            subprocess.run([pilots.packer, "-s", elf, header, plugin], cwd=directory, check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            data = checked(plugin, spec["plugin"])
            image = runtime_image(data, spec["title"])
            require(runtime_image(old, spec["title"]) == image and digest(image) == spec["image"],
                    "Changed runtime image")
            require(old[0x30:0x58] == data[0x30:0x58], "Unexpected header change")
        results[r] = {"elf": digest(elf.read_bytes()), "plugin": digest(data), "image": digest(image)}
        print(f"{r}: two v1.3 plugin matches and identical load image {digest(image)}")
    (out / "verification.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"promote: {error}")
