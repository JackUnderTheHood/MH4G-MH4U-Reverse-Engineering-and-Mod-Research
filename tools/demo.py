"""Exercise change detection and rollback on disposable, asset-free copies."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile

import gp
import impact
from stage import ROOT, read_json, require

sys.path.insert(0, str(ROOT / "tests"))
from test_terrain_transfer import arc, fixture, transfer


def guard_point(root):
    cb = gp.SOURCE.parents[1]
    for sub in ("shared/ips", "fast-morph-gp/src/ips", "charged-double-slash-gp/src/ips"):
        shutil.copytree(cb / sub, root / sub)
    source = root / "charged-double-slash-gp/src/ips/build_mh4g_v4_double_charge_slash_gp_v1.py"
    original = source.read_bytes()
    marker = b"CHARGE_HOLD = 0x00340400"
    require(original.count(marker) == 1, "Revisit the demo marker for this source revision")
    refs = read_json(gp.SOURCE / "references.json")

    def generate(name):
        result = {}
        stage = root / name
        stage.mkdir()
        for region in gp.REGIONS:
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(root / "shared/ips/worker.py"),
                            region, str(stage / region)], check=True, cwd=stage)
        for ref in refs:
            with zipfile.ZipFile(stage / ref["region"] / "release" / ref["filename"]) as archive:
                data = archive.read(f"load/mods/{ref['title']}/exefs/code.ips")
            result[ref["region"], ref["variant"]] = data
        return result

    baseline = generate("before")
    for ref in refs:
        gp.verify_ips(baseline[ref["region"], ref["variant"]], ref)
    # A deliberately invalid test marker. Keep it inside the temporary tree.
    source.write_bytes(original.replace(marker, b"CHARGE_HOLD = 0xDEAD0400"))
    trial = generate("trial")
    different = []
    for ref in refs:
        key = ref["region"], ref["variant"]
        if trial[key] == baseline[key]:
            gp.verify_ips(trial[key], ref)
            continue
        require(key[1] == "combined", "Unexpected Fast Morph edit")
        before, after = gp.records(baseline[key]), gp.records(trial[key])
        cave = int(ref["cave"], 16)
        require(set(before) == set(after) and [k for k in before if before[k] != after[k]] == [cave],
                "This rehearsal should change the charge predicate only")
        try:
            gp.verify_ips(trial[key], ref)
        except ValueError as error:
            require("cave" in str(error), "Unexpected failure")
        else:
            raise ValueError("Historic hash guard did not stop the edit")
        different.append(key[0])
    require(set(different) == set(gp.REGIONS), "Expected all ports to consume this literal")
    source.write_bytes(original)
    require(generate("restored") == baseline, "GP rollback drift")
    consumers = impact.affected(impact.graph(), ["release/gp-combined"])
    require("release/life-v6" in consumers, "Life parent missing")
    return dict(changed_combined=sorted(different), preserved_fast=3, rollback_ips=len(baseline),
                recheck=consumers)


def terrain_area():
    routes = []
    for region in transfer.TITLES:
        stock, _, parent, meta = fixture(region)
        for row in meta["files"].values():
            row.update(previous=row["result"], action="keep")
        name = "m01a08"
        row = meta["files"][name]
        key = row["path"]
        delta = {key: arc([("fixture", 123, b"synthetic one-area revision")])}
        rollback = {key: parent[key]}
        new = {**parent, **delta}
        row.update(result=transfer.sha(new[key]), action="replace")
        require(transfer.verify_delta(parent, new, delta, rollback, region, meta) == {key},
                "Area rollback mismatch")
        for platform in ("Azahar", "Luma3DS"):
            previous = json.loads(json.dumps(meta))
            previous["files"][name].update(result=row["previous"], action="keep")
            a = transfer.routed_overlay(parent, stock, region, platform, previous)
            b = transfer.routed_overlay(new, stock, region, platform, meta)
            path = transfer.root(region, platform) + transfer.romfs_key(region, name, routed=True)
            require(len(a) == 45 and a.keys() == b.keys() and {k for k in a if a[k] != b[k]} == {path},
                    "Unexpected routed change")
            transfer.describe_overlay(b, region, platform)
            reverted = transfer.routed_overlay({**new, **rollback}, stock, region, platform, previous)
            require(reverted == a, "Routed rollback drift")
            routes.append(dict(region=region, platform=platform, changed=path, preserved=44, restored=45))
    return routes


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="mh4-rehearsal-") as tmp:
        result = {"gp": guard_point(Path(tmp)), "area": terrain_area()}
        print(json.dumps(result, indent=2))
