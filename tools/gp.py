"""Rebuild and independently verify six historical Charge Blade releases."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "weapons/charge-blade/shared/ips"
BASE = 0x100000
REGIONS = ("jpn", "usa", "eur")


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(data: bytes) -> dict[int, bytes]:
    """Parse IPS without using the original encoder or its round-trip decoder."""
    require(data.startswith(b"PATCH"), "Missing IPS header")
    pos, last, result = 5, 0, {}
    while data[pos:pos + 3] != b"EOF":
        require(pos + 5 <= len(data), "Incomplete record")
        offset = int.from_bytes(data[pos:pos + 3], "big")
        size = int.from_bytes(data[pos + 3:pos + 5], "big")
        pos += 5
        require(offset >= last, "Overlapping or unordered records")
        # Historical packages never used RLE or optional file truncation.
        require(size > 0 and pos + size <= len(data), "Invalid payload or RLE")
        last = offset + size
        require(last <= 0x1000000, "Record beyond IPS address space")
        result[BASE + offset] = data[pos:pos + size]
        pos += size
    require(result and pos + 3 == len(data), "Empty IPS or trailing data")
    return result


def verify_ips(ips, reference, original=None):
    rows = records(ips)
    cave = int(reference["cave"], 16)
    size = reference["size"]
    hooks = {int(h["address"], 16): h for h in reference["hooks"]}
    require(set(rows) == {cave, *hooks}, "Unrelated write or missing record")
    require(len(rows[cave]) == size and digest(rows[cave]) == reference["cave_sha256"],
            "Unexpected cave size or content")
    for site, hook in hooks.items():
        value = int.from_bytes(rows[site], "little")
        require(len(rows[site]) == 4 and value == int(hook["patched"], 16),
                f"Unexpected instruction at {site:#x}")
        require(value >> 24 == 0xEA, f"Expected ARM branch at {site:#x}")
        delta = int.from_bytes(rows[site][:3], "little", signed=True) * 4
        require(cave <= site + 8 + delta < cave + size, "Branch escapes its cave")
        if original is not None:
            word = original[site - BASE:site - BASE + 4]
            require(word == int(hook["original"], 16).to_bytes(4, "little"),
                    f"Original instruction mismatch at {site:#x}")
    if original is not None:
        require(original[cave - BASE:cave - BASE + size] == bytes(size),
                "Executable padding is occupied")
        patched = bytearray(original)
        for address, payload in rows.items():
            off = address - BASE
            patched[off:off + len(payload)] = payload
        cursor = 0
        for address, payload in rows.items():
            off = address - BASE
            require(patched[cursor:off] == original[cursor:off], "Unrelated bytes changed")
            cursor = off + len(payload)
        require(patched[cursor:] == original[cursor:], "Unrelated tail changed")
    require(digest(ips) == reference["ips_sha256"], "IPS SHA-256 mismatch")
    return rows


def verify_zip(path, ref, original=None, exact=False):
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        require(len(entries) == len(ref["members"]) == 6 and
                set(archive.namelist()) == set(ref["members"]), "Unexpected ZIP layout")
        require(all(i.file_size <= 65536 for i in entries), "Oversize ZIP entry")
        payloads = {i.filename: archive.read(i) for i in entries}
        for name, body in payloads.items():
            require(digest(body) == ref["members"][name], f"Changed ZIP member {name}")
    ips = payloads[f"load/mods/{ref['title']}/exefs/code.ips"]
    rows = verify_ips(ips, ref, original)
    manifest = json.loads(payloads["manifest.json"])
    require(manifest["title_id"] == ref["title"] and
            manifest["ips_sha256"].lower() == digest(ips), "Manifest and IPS disagree")
    require(len(manifest["records"]) == len(rows) and
            {int(row["runtime_address"], 16) for row in manifest["records"]} == set(rows),
            "Record set differs from manifest")
    for row in manifest["records"]:
        data = rows[int(row["runtime_address"], 16)]
        require(row["size"] == len(data) and digest(data) == row["sha256"].lower(),
                "Record failed manifest validation")
    archive_hash = digest(path.read_bytes())
    matched = archive_hash == ref["zip_sha256"]
    require(matched or not exact, f"ZIP hash differs ({zlib.ZLIB_RUNTIME_VERSION}). "
            "For historical compression use CPython 3.12 with classic zlib.")
    return {"region": ref["region"], "variant": ref["variant"], "records": len(rows),
            "ips_sha256": digest(ips), "zip_sha256": archive_hash, "zip_exact": matched,
            "members_verified": len(payloads), "native_checked": original is not None}


def images_for(regions, config):
    if not config:
        return {}
    cfg = json.loads(config.read_text(encoding="utf-8-sig"))
    targets = json.loads((ROOT / "catalog/targets.json").read_text(encoding="utf-8"))
    images = {}
    for region in regions:
        path = cfg.get("code", {}).get(region)
        if not path or not Path(path).is_file():
            raise ValueError(f"Set code.{region} to the matching local update image")
        data = Path(path).read_bytes()
        require(digest(data) == targets[region]["code_sha256"], f"Wrong {region} update image")
        images[region] = data
    return images


def run(regions, out=None, config=None, exact=False):
    require(out is None or (not out.exists() and not out.resolve().is_relative_to(ROOT)),
            "Choose a new output directory outside the checkout")
    images = images_for(regions, config)
    results = []
    with tempfile.TemporaryDirectory(prefix="cb-gp-") as temp:
        stage = Path(temp)
        # The packagers cannot see any reference ZIP, IPS or code image here.
        for region in regions:
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8",
                            str(SOURCE / "worker.py"), region, str(stage / region)],
                           cwd=stage, check=True)
        refs = json.loads((SOURCE / "references.json").read_text(encoding="utf-8"))
        deliver = []
        for region in regions:
            selected = [r for r in refs if r["region"] == region]
            require(len(selected) == 2 and {r["variant"] for r in selected} ==
                    {"fast", "combined"}, "Incomplete regional pair")
            archives = stage / region / "release"
            require({p.name for p in archives.glob("*.zip")} ==
                    {r["filename"] for r in selected}, "Unexpected package set")
            for ref in selected:
                archive = archives / ref["filename"]
                results.append(verify_zip(archive, ref, images.get(region), exact))
                deliver.append(archive)
        if out is not None:
            out.mkdir(parents=True)
            for path in deliver:
                with (out / path.name).open("xb") as stream:
                    stream.write(path.read_bytes())
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", choices=(*REGIONS, "all"), default="all")
    parser.add_argument("--out", type=Path, help="New directory for verified archives only")
    parser.add_argument("--config", type=Path, help="Also check your unmodified update images")
    parser.add_argument("--exact-zip", action="store_true", help="Require the original compression")
    args = parser.parse_args()
    try:
        result = run(REGIONS if args.region == "all" else (args.region,), args.out,
                     args.config, args.exact_zip)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"GP verification failed. {exc}\n")
    print(json.dumps({"zlib": zlib.ZLIB_RUNTIME_VERSION, "packages": result}, indent=2))


if __name__ == "__main__":
    main()
