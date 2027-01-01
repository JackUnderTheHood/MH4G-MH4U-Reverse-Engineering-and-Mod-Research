"""Resolve pinned per-component sources and verify an isolated 3GX build."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "catalog/stages.json"
HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def load(path):
    return path.read_text(encoding="utf-8-sig")


def read_json(path):
    return json.loads(load(path))


def relative(root, key):
    parts = PurePosixPath(key)
    require(key and not parts.is_absolute() and ".." not in parts.parts
            and "\\" not in key and ":" not in key and parts.as_posix() == key,
            f"Expected a relative path, got {key!r}")
    result = root.joinpath(*parts.parts).resolve()
    require(result.is_relative_to(root.resolve()), f"Path leaves the work area: {key}")
    return result


def outside(root):
    root = root.resolve()
    require(not root.is_relative_to(ROOT), "Choose a new work directory outside the checkout")
    require(not root.exists(), f"Output already exists. Choose a new directory: {root}")
    return root


def apply_delta(source, change):
    """Apply exact UTF-8 unified hunks. No fuzzy matching or shell dependency."""
    source = source.decode("utf-8").splitlines(keepends=True)
    lines = change.decode("utf-8").splitlines(keepends=True)
    require(len(lines) > 2 and lines[0].startswith("--- ") and lines[1].startswith("+++ "),
            "Missing delta header")
    result = []
    cursor, i = 0, 2
    while i < len(lines):
        match = HUNK.fullmatch(lines[i])
        require(match, f"Invalid hunk at line {i + 1}")
        a, n, b, m = [int(x or "1") for x in match.groups()]
        pos = a - int(n != 0)
        require(cursor <= pos <= len(source), "Overlapping or invalid hunk")
        result.extend(source[cursor:pos])
        require(len(result) == b - int(m != 0), "Wrong destination offset")
        cursor, i, produced = pos, i + 1, 0
        while i < len(lines) and not lines[i].startswith("@@ "):
            sign, content = lines[i][0], lines[i][1:]
            require(sign in (" ", "+", "-"), "Unknown delta instruction")
            if sign != "+":
                require(cursor < len(source) and source[cursor] == content, "Delta context changed")
                cursor += 1
            if sign != "-":
                result.append(content)
                produced += 1
            i += 1
        require((cursor - pos, produced) == (n, m), "Wrong hunk length")
    return "".join(result + source[cursor:]).encode("utf-8")


def hook_rows(header, stock=None):
    rows = re.findall(rb"\{(0x[0-9a-f]+), (0x[0-9a-f]+), Group::(\w+)\}", header)
    require(len(set(a for a, _, _ in rows)) == len(rows), "Duplicate hook site")
    require(Counter(g for _, _, g in rows) == {b"Resident": 17, b"Observer": 3, b"Q9": 39},
            "Unexpected hook ownership")
    for site, word, _ in rows:
        pos = int(site, 16) - 0x100000
        require(pos >= 0 and pos % 4 == 0, "Unaligned or out-of-range hook")
        if stock is not None:
            require(pos + 4 <= len(stock) and struct.unpack_from("<I", stock, pos)[0] == int(word, 16),
                    f"Native preimage differs at {site.decode()}")
    return rows


def generated_sources(files, expected, private=None):
    """Recreate the two original private Mandarin tables in the Japanese stage."""
    from runpy import run_path
    api = run_path(str(ROOT / "equipment/layered-equipment/tools/full_pinyin.py"))
    catalog = "source/catalog_entries.inc"
    if private is not None:
        tables = api["verify"]({key: (private/key).read_bytes()
                                for key in ("pinyin-search.inc", "pinyin-compose.inc")})
    else:
        tables = api["generate"](files[catalog])
    old = br"\u5207\u6362\u82f1\u6570\u8f93\u5165\u62fc\u97f3\u9996\u5b57\u6bcd"
    new = br"\u8f93\u5165\u9996\u5b57\u6bcd\u3001\u5168\u62fc\u6216\u6c49\u5b57"
    require(files[catalog].count(old) == 1, "Unknown input hint in equipment catalog")
    files[catalog] = files[catalog].replace(old, new).replace(b"\r\n", b"\n")
    for name, token in (("source/menu.cpp", "search"), ("source/transmog_file.hpp", "compose")):
        marker = f"/* @JP:{token}@ */\n".encode("ascii")
        require(files[name].count(marker) == 1, f"Missing or duplicate private table site in {name}")
        files[name] = files[name].replace(marker, tables[f"pinyin-{token}.inc"])
    require({k: digest(files[k]) for k in (catalog, "source/menu.cpp", "source/transmog_file.hpp")}
            == expected, "Generated Japanese files differ from the release")


class Sources:
    def __init__(self):
        self.index = read_json(INDEX)
        self.local = read_json(ROOT / "catalog/local-inputs.json")
        self.targets = read_json(ROOT / "catalog/targets.json")
        self.cache = {}

    def public(self, key, chain=()):
        require(key not in chain, "Cycle in source deltas")
        if key in self.cache:
            return self.cache[key]
        item = self.index["sources"][key]
        data = relative(ROOT, item["path"]).read_bytes()
        if "base" in item:
            require(digest(data) == item["delta_sha256"], f"Changed delta: {item['path']}")
            parent = self.index["sources"][item["base"]]
            require(item["owner"] == parent["owner"] and item["recipe"] == parent["recipe"],
                    f"Wrong delta parent: {item['path']}")
            data = apply_delta(self.public(item["base"], chain + (key,)), data)
        parts = item.get("parts", {})
        if parts:
            for slot, part in parts.items():
                token = f"/* @Q22:{slot}@ */".encode("ascii")
                source = self.index["sources"][part]
                require(source["owner"] == "qol" and source["recipe"] == "q22/" + slot
                        and data.count(token) == 1, f"Invalid Q22 splice at {slot}")
                data = data.replace(token, self.public(part, chain + (key,)))
            require(b"@Q22:" not in data, "Unfilled Q22 slot")
        require(digest(data) == key, f"Source digest mismatch: {item['path']}")
        self.cache[key] = data
        return data

    def resolve(self, label, vault=None, pinyin=None):
        stage = self.index["stages"][label]
        header = self.public(stage["inventory"])
        hook_rows(header)
        result, missing = {}, []
        for name, key in {**self.index["common"], **stage["sources"]}.items():
            relative(ROOT, name)
            if key in self.local:
                desc = self.local[key]
                require(name == desc["name"] and label in desc["stages"], f"Unrelated input for {label}")
                if vault is None:
                    missing.append((name, key))
                    continue
                path = relative(vault, key)
                require(path.is_file(), f"Supply {name} ({desc['role']}) in the local input store as {key}")
                data = path.read_bytes()
                require(len(data) == desc["bytes"] and digest(data) == key, f"Unexpected local data: {name}")
            else:
                data = self.public(key)
                recipe = self.index["sources"][key].get("recipe", name)
                require(recipe == name or (name.startswith("include/") and
                        recipe == "source/" + name[8:]), f"Mismatched source identity: {name} vs {recipe}")
            if name == "regional_hook_inventory.hpp":
                require(data == header, "Regional header mismatch")
                data = data.replace(b"\n", b"\r\n")
            result[name] = data
        require(digest(header.replace(b"\n", b"\r\n")) == stage["artifacts"]["hook_inventory.hpp"],
                "Inconsistent historical hook header")
        compile(result["build.py"], "build.py", "exec")
        if "generated" in stage:
            require(label == "r2v128-jpn", "Unexpected private generation step")
            if vault is not None:
                generated_sources(result, stage["generated"], pinyin)
        return result, missing

    def check(self):
        for key in self.index["sources"]:
            self.public(key)
        used = set()
        for label, item in self.index["stages"].items():
            require(label == item["profile"] + "-" + item["region"], "Inconsistent stage label")
            require(item["region"] in self.targets, "Unknown target")
            _, missing = self.resolve(label)
            used.update(k for _, k in missing)
        require(used == self.local.keys(), "Unreferenced local data")
        print(f"{len(self.cache)} source revisions, {len(self.index['stages'])} stages, "
              f"{len(used)} declared local inputs. No private compilation in this check.")

    def source_map(self, label):
        result = {}
        for name, key in self.index["stages"][label]["sources"].items():
            paths = []
            if key in self.local:
                paths.append(f"local input {key}")
            else:
                self.public(key)
                while key:
                    item = self.index["sources"][key]
                    paths.extend(self.index["sources"][k]["path"] for k in item.get("parts", {}).values())
                    paths.append(item["path"])
                    key = item.get("base")
            if name in self.index["stages"][label].get("generated", {}):
                paths[:0] = ["equipment/layered-equipment/tools/full_pinyin.py",
                             "equipment/layered-equipment/tools/pinyin-rules.json"]
            result[name] = list(reversed(paths))
        return result

    def prepare(self, label, config, out):
        item = self.index["stages"][label]
        region = item["region"]
        out = outside(out)
        require(config and config.is_file(), "Use --config with a private copy of config.example.json")
        conf = read_json(config)

        def setting(key, value, directory=True):
            require(isinstance(value, str) and value.strip(), f"Configure {key} in your private JSON")
            p = Path(value).expanduser()
            require(p.is_absolute() and (p.is_dir() if directory else p.is_file()),
                    f"Set {key} to an existing absolute path")
            return p.resolve()

        vault = setting("inputs", conf.get("inputs"))
        stock = setting(f"code.{region}", conf.get("code", {}).get(region), directory=False)
        code = stock.read_bytes()
        require(digest(code) == self.targets[region]["code_sha256"],
                f"Wrong {region} update. Check catalog/targets.json")
        hook_rows(self.public(item["inventory"]), code)
        pinyin = setting("pinyin", conf["pinyin"]) if "generated" in item and conf.get("pinyin") else None
        files, missing = self.resolve(label, vault, pinyin)
        require(not missing, "Incomplete input set")
        settings = {"stock": str(stock), "r3_reference": ""}
        for key in ["arm_bin", "sdk"] + (["r3_reference"] if region == "jpn" and conf.get("r3_reference") else []):
            settings[key] = str(setting(key, conf.get(key)))
        for name in ["g++", "as", "nm"]:
            require((Path(settings["arm_bin"]) / f"arm-none-eabi-{name}.exe").is_file(),
                    f"Missing Arm GNU {name} executable. See docs/rebuilding.md")
        require((Path(settings["sdk"]) / "evidence/upstream/header_files.json").is_file(),
                "Missing SDK header inventory. See docs/rebuilding.md")
        if settings["r3_reference"]:
            require((Path(settings["r3_reference"]) / "manifest.json").is_file(),
                    "Missing private R3 comparison data. See docs/rebuilding.md")
        out.mkdir(parents=True)
        for name, data in files.items():
            p = relative(out, name)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        (out / "build_config.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        return out

    def build(self, label, out):
        temporary = out / "scratch"
        temporary.mkdir()
        env = dict(os.environ, TEMP=str(temporary), TMP=str(temporary), TMPDIR=str(temporary))
        with (out / "compile.log").open("wb") as log:
            run = subprocess.run([sys.executable, "-I", "-B", "build.py"], cwd=out, env=env,
                                 stdout=log, stderr=subprocess.STDOUT)
        require(run.returncode == 0, f"Compilation failed. See {out / 'compile.log'}")
        output = out / "outputs/preview"
        expected = self.index["stages"][label]["artifacts"]
        built = {name: digest(relative(output, name).read_bytes()) for name in expected}
        require(built == read_json(output / "build.json")["artifacts"], "Build record mismatch")
        differences = sorted(name for name in expected if expected[name] != built[name])
        receipt = dict(stage=label, compared=len(built), artifacts=built, differences=differences)
        (out / "verification.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        require(not differences, f"{label} differs at {', '.join(differences)}. See verification.json")
        print(f"{label}: all {len(built)} outputs match, 3GX {built['MH4GMods.3gx']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=["modernized", "p7", "meadow", "feedback7", "qol", "r2v128"])
    parser.add_argument("--region", choices=["jpn", "usa", "eur"])
    parser.add_argument("--config", type=Path)
    parser.add_argument("--out", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check every public source and delta")
    mode.add_argument("--map", action="store_true", help="Explain the selected source paths")
    mode.add_argument("--build", action="store_true", help="Compile the staged source and compare every artifact")
    args = parser.parse_args()
    sources = Sources()
    if args.check:
        sources.check()
        return
    if not args.profile or not args.region:
        parser.error("Use --check, or specify both --profile and --region")
    label = f"{args.profile}-{args.region}"
    if args.map:
        print(json.dumps(sources.source_map(label), indent=2))
        return
    if not args.config or not args.out:
        parser.error("Supply --config (a private copy of config.example.json) and --out (a new external directory)")
    out = sources.prepare(label, args.config, args.out)
    if args.build:
        sources.build(label, out)
    else:
        print(f"Verified and staged {label}. No compilation requested.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError) as error:
        sys.exit(f"stage: {error}")
