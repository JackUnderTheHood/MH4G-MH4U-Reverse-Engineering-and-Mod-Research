"""Collect only declared private build inputs. Never edit the supplied folders."""
import argparse
from pathlib import Path
import json
import re
import sys

from stage import ROOT, digest, outside, read_json, relative, require


def sdk_manifest():
    pins = ROOT / "shared/build"
    headers = read_json(pins / "headers.json")
    lock = read_json(pins / "dependencies.lock.json")
    data = json.dumps(headers, separators=(",", ":")).encode()
    require(digest(data) == lock["header_tree_sha256"], "SDK inventory is inconsistent")
    specs = list(headers) + [(i["path"], i["sha256"]) for i in lock["build_inputs"]]
    require(len(dict(specs)) == len(specs), "Duplicate SDK path")
    return specs, headers


def check_sdk(root, out=None):
    specs, headers = sdk_manifest()
    files = []
    for key, expected in specs:
        require(key.startswith("vendor/"), "Unexpected SDK subdirectory")
        path = relative(root, key)
        require(path.is_file(), f"Supply {key} under the private SDK directory")
        data = path.read_bytes()
        require(digest(data) == expected, f"Wrong SDK revision at {key}")
        files.append((key, data))
    if out:
        dest = outside(out)
        dest.mkdir(parents=True)
        files.append(("evidence/upstream/header_files.json", json.dumps(headers).encode("ascii")))
        for key, body in files:
            target = relative(dest, key)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(body)
    print(f"Checked {len(headers)} SDK headers and {len(specs) - len(headers)} build inputs")


def local_data(root, name):
    """Read an exact private file or extract a named modified command table."""
    target = relative(root, name)
    if target.is_file():
        return target.read_bytes()
    if name.startswith("source/private_red"):
        table = Path(name).stem.removeprefix("private_")
        source = relative(root, "source/valor_steps.inc")
        if source.is_file():
            block = re.search(r"^(?:static )?constexpr u16 " + re.escape(table)
                              + r"\[\]\[11\] = \{.*?^\};", source.read_text(encoding="utf-8-sig"),
                              re.MULTILINE | re.DOTALL)
            if block:
                return (block.group(0) + "\n").encode()
    return None


def collect(roots, labels, out=None):
    pins = read_json(ROOT / "catalog/local-inputs.json")
    wanted = {key: item for key, item in pins.items() if not labels or set(item["stages"]) & set(labels)}
    require(wanted, "Unknown stages. See catalog/stages.json")
    files = {}
    for key, spec in wanted.items():
        for root in roots:
            path = relative(root, key)
            data = path.read_bytes() if path.is_file() else local_data(root, spec["name"])
            if data is not None and len(data) == spec["bytes"] and digest(data) == key:
                files[key] = data
                break
    missing = sorted(set(wanted) - set(files))
    if missing:
        for key in missing:
            print(wanted[key]["name"], key, file=sys.stderr)
        raise ValueError(f"Missing {len(missing)} pinned input(s). Supply another --from directory")
    if out:
        dest = outside(out)
        dest.mkdir(parents=True)
        for key, data in files.items():
            with (dest / key).open("xb") as stream:
                stream.write(data)
    print(f"Verified {len(files)} private inputs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--from", dest="roots", type=Path, action="append", help="Stage root or digest store")
    src.add_argument("--sdk-from", type=Path, help="SDK root containing vendor/")
    parser.add_argument("--stage", action="append", help="Limit collection to a label such as modernized-jpn")
    parser.add_argument("--out", type=Path, help="New external directory, omitted for verification only")
    args = parser.parse_args()
    try:
        if args.sdk_from:
            require(not args.stage, "--stage applies to local inputs only")
            check_sdk(args.sdk_from, args.out)
        else:
            catalog = read_json(ROOT / "catalog/stages.json")["stages"]
            require(all(s in catalog for s in args.stage or ()), "Unknown stage name")
            collect(args.roots, args.stage, args.out)
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"inputs: {error}")
