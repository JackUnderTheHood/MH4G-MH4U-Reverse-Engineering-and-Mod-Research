"""Compare one clean web-restore author replay with a verified historical reference.

Run from a staged private author workspace. The original reference is read-only;
this check does not write or duplicate complete resource archives.
"""
import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED

from inputs import baseline, source
from stage import DROP, REPLACE, read_build
from area_data import TITLE, sha


PIN = "bf7784cb8d6303f0ec64d668fb1abeaed85641651931c333c266d0a4339e6cbd"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(payload):
    target = io.BytesIO()
    with ZipFile(target, "w", compression=ZIP_STORED) as archive:
        for key, data in sorted(payload.items()):
            entry = ZipInfo(key, date_time=(2026, 12, 21, 0, 0, 0))
            entry.create_system = 0
            entry.external_attr = 32
            archive.writestr(entry, data)
    return sha(target.getvalue())


def read_reference(reference, record, pins):
    path = reference / record["path"]
    require(sha(path.read_bytes()) == record["sha256"] == pins[record["path"]], "Historical ZIP identity")
    with ZipFile(path) as archive:
        payload = {key: archive.read(key) for key in archive.namelist()}
        require(len(payload) == len(archive.namelist()) == record["entries"], "Historical route count")
    return payload


def verify(reference, run=1):
    raw = (reference / "SHA256SUMS.txt").read_bytes()
    require(sha(raw) == PIN, "Historical web transfer inventory")
    pins = {n: h for h, n in (row.split("  ", 1) for row in raw.decode().splitlines())}
    mapping = (reference / "mapping.json").read_bytes()
    require(sha(mapping) == pins["mapping.json"], "Historical web mapping")
    metadata = json.loads(mapping)
    result = {}
    for region in TITLE:
        paths, previous = baseline(region)
        original = source(region, paths)
        rebuilt = read_build(run, region, previous)
        recorded = metadata[region]
        require(recorded["title"] == TITLE[region] and len(rebuilt) == 45, "Region or route count")
        require(set(previous) - set(rebuilt) == DROP, "Unexpected dropped route")
        require({key for key in rebuilt if rebuilt[key] != previous[key]} == REPLACE, "Unexpected edited route")
        complete = {paths[key]: value for key, value in rebuilt.items()}
        delta45 = {paths[key]: rebuilt[key] for key in REPLACE}
        delta = {**delta45, **{paths[key]: original[key] for key in DROP}}
        for key, path in paths.items():
            row = recorded["files"][key]
            rebuilt_bytes = original[key] if key in DROP else rebuilt[key]
            require(path == row["path"] and sha(original[key]) == row["original"]
                    and sha(previous[key]) == row["previous"] and sha(rebuilt_bytes) == row["result"], "Resource mismatch " + key)
        for tag, payload in (("Complete45", complete), ("Delta45", delta45), ("Delta", delta)):
            record = recorded["packages"][tag]
            require(payload == read_reference(reference, record, pins), "Historical package body differs " + tag)
            require(canonical(payload) == record["sha256"], "Canonical package digest differs " + tag)
        result[region] = dict(routes=len(rebuilt), replacements=len(REPLACE), stockFallbacks=sorted(DROP),
                              fullSha256=recorded["packages"]["Complete45"]["sha256"],
                              deltaSha256=recorded["packages"]["Delta"]["sha256"],
                              delta45Sha256=recorded["packages"]["Delta45"]["sha256"])
        print(region, "PASS 45 private routes, 8 edited paths, 2 original fallback rooms and 3 exact canonical ZIP identities", flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--run", type=int, default=1)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = verify(args.reference, args.run)
    if args.report:
        with args.report.open("x", encoding="utf8") as report:
            json.dump(result, report, indent=2, sort_keys=True)
            report.write("\n")
