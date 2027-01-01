"""Rebuild the full pilot, final link and Life set or just R2 v1.2.8."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
from pathlib import Path
import subprocess
import sys

import inputs
import life
import release128
from stage import Sources, ROOT, outside, read_json, require


def build(config, work, jobs, profile='all', kit_inputs=None):
    require(__debug__, 'Run without -O so all compiler and linker checks execute')
    require(profile in ('all', release128.FAMILY), 'Unknown build profile')
    require(config.is_file(), "Supply --config with a private copy of config.example.json")
    private = read_json(config)
    require(all(private.get(k) for k in ("sdk", "inputs", "arm_bin", "code")),
            "Set sdk, inputs, arm_bin and the three code paths. See docs/rebuilding.md")
    work = outside(work)
    sources = Sources()
    sources.check()
    inputs.check_sdk(Path(private["sdk"]), None)
    full = profile == "all"
    labels = sorted(sources.index["stages"]) if full else list(release128.LABELS)
    inputs.collect([Path(private["inputs"])], labels, None)
    if kit_inputs:
        release128.check_assets(kit_inputs)
    stages = work / "stages"
    for label in labels:
        sources.prepare(label, config, stages / label)

    def compile_stage(label):
        sources.build(label, stages / label)
        return read_json(stages / label / "verification.json")["compared"]

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        comparisons = sum(pool.map(compile_stage, labels))

    for tool, family in (("qol/tools/promote.py", "qol"),
                         ("integrations/modernized/promote.py", "modern13"),
                         ("integrations/valor-flattened-terrain/link.py", "meadow"),
                         ("integrations/valor-flattened-terrain/link.py", "feedback7"),
                         ("integrations/valor-flattened-terrain/link.py", "r2v128")):
        if not full and family != profile:
            continue
        args = [sys.executable, "-B", "-X", "utf8", str(ROOT / tool), "--config", str(config),
                "--stages", str(stages), "--out", str(work / family)]
        if family in ("meadow", "feedback7", "r2v128"):
            args += ["--profile", family]
        subprocess.run(args, check=True, cwd=ROOT)

    ips = life.rebuild(config, release128.REGIONS, work / "life") if full else []
    archives = None
    if kit_inputs:
        archives = work / "kits"
        args = [sys.executable, "-B", "-X", "utf8", str(ROOT / "tools/kits.py"),
                "--built", str(work), "--inputs", str(kit_inputs.resolve()), "--out", str(archives),
                "--exact-zip"]
        for key in sorted(release128.plan()["archives"]):
            args += ["--only", key]
        subprocess.run(args, check=True, cwd=ROOT)
    report = release128.verify(work, archives)
    receipt = dict(stages=labels, artifacts_compared=comparisons, life_ips=ips, r2v128=report)
    with (work / "verification.json").open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2)
    for mode, item in report["links"].items():
        print(f"{mode} v1.2.8 static margin above reserve: {item['memory']['margin']} bytes")
    print(f"Verified {comparisons} pilot outputs, {len(ips)} historical Life IPS files and "
          f"{len(report.get('kits', {}))} v1.2.8 ZIPs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="New external build root")
    parser.add_argument("--jobs", type=int, default=2, choices=range(1, 9))
    parser.add_argument("--profile", choices=("all", release128.FAMILY), default="all")
    parser.add_argument("--kit-inputs", type=Path,
                        help="Also pack and verify the seven v1.2.8 ZIPs from this resource store")
    args = parser.parse_args()
    try:
        build(args.config.resolve(), args.out, args.jobs, args.profile, args.kit_inputs)
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"build_all: {error}")
