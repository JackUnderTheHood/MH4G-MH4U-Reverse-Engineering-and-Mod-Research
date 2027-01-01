"""Verify historical kit layouts or assemble them from verified local inputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import zipfile
import zlib

from stage import ROOT, digest, outside, read_json, relative, require

sys.path.insert(0, str(ROOT / "equipment/layered-equipment/tools"))
BOOK = ROOT / "catalog/kits.json"
TITLE = re.compile(r"00040000[0-9A-Fa-f]{8}")


def check_book(book):
    require(book["format"] == 1, "Unknown kit manifest version")
    targets = read_json(ROOT / "catalog/targets.json")
    stage = read_json(ROOT / "catalog/stages.json")["stages"]
    valor = read_json(ROOT / "integrations/valor-flattened-terrain/releases.json")["variants"]
    modern = read_json(ROOT / "integrations/modernized/promotion.json")["regions"]
    life = read_json(ROOT / "equipment/honing-life/standalone/inputs.json")
    qol = read_json(ROOT / "qol/research/release-ledger.json")["releases"]
    code = {}
    for r in targets:
        code[f"life/{r}-v6/code.ips"] = life[r]["release_ips_sha256"]
        code[f"modern13/{r}/MH4GMods.3gx"] = modern[r]["plugin"]
        version = "1.1.13" if r == "jpn" else "1.1.8"
        entry, = [x for x in qol if x["region"] == r and x["version"] == version]
        code[f"qol/{r}/MH4GMods.3gx"] = entry["plugin_sha256"]
        for family in ["modernized", "p7"]:
            label = family + "-" + r
            code[f"stages/{label}/outputs/preview/MH4GMods.3gx"] = stage[label]["artifacts"]["MH4GMods.3gx"]
    for label, record in valor.items():
        path = label.replace("-", "/") + "/preview/MH4-Valor-Regional.3gx"
        code[path] = record["plugin"]

    seen = set()
    for key, spec in book["kits"].items():
        names = set()
        plugins = 0
        layouts = spec.get("layouts", {})
        if spec["family"] == "r2v128":
            require(len(layouts) == (2 if spec["region"] == "jpn" else 5), f"Missing lobby layouts at {key}")
        else:
            require(not layouts, f"Unexpected lobby generator at {key}")
        used = set()
        require(Path(spec["filename"]).name == spec["filename"] and spec["filename"].endswith(".zip"),
                f"Invalid filename at {key}")
        targets_here = {x["title_id"] for r, x in targets.items() if spec["region"] in ("all", r)}
        require(targets_here, f"Unknown region at {key}")
        for name, sha, meta, product in spec["members"]:
            relative(ROOT, name)
            require(name.casefold() not in names, f"Duplicate ZIP path at {key}")
            names.add(name.casefold())
            require(0 <= meta < len(spec["entries"]), f"Unknown metadata at {key}")
            require(all(t.upper() in targets_here for t in TITLE.findall(name)), f"Title mismatch at {key}")
            executable = name.endswith((".ips", ".3gx"))
            require(bool(product) == executable, f"Unclassified executable at {key}")
            if executable:
                require(code.get(product) == sha, f"Unknown or stale executable {product}")
                require(TITLE.search(name), f"No target for {name}")
                plugins += 1
            else:
                source = layouts.get(sha, sha)
                if sha in layouts:
                    require(source != sha and name.endswith(".arc") and "lob" in name
                            and re.fullmatch("[0-9a-f]{64}", sha), f"Invalid layout member at {key}")
                    used.add(sha)
                require(source in book["local"], f"Missing local dependency for {name}")
                seen.add(source)
        require(used == set(layouts), f"Unused layout at {key}")
        require(plugins == (6 if spec["region"] == "all" else 2 if spec["platform"] == "both" else 1),
                f"Unexpected executable count at {key}")
    require(seen == book["local"].keys(), "Unused private dependency")
    print(f"{len(book['kits'])} archive recipes, {len(code)} executable identities, {len(seen)} local inputs")


def inputs_for(kits):
    return {kit.get("layouts", {}).get(sha, sha) for kit in kits.values()
            for _, sha, _, product in kit["members"] if not product}


def collect(book, selected, sources, out):
    """Select known non-executable content without extracting an archive tree."""
    wanted = inputs_for(selected)
    sizes = {book["local"][h]["bytes"] for h in wanted}
    leaves = {book["local"][h]["leaf"] for h in wanted}
    output = outside(out)
    output.mkdir(parents=True)
    need = set(wanted)

    def keep(body):
        key = digest(body)
        if key in need:
            require(not body.startswith((b"3GX$", b"PATCH", b"\x7fELF", b"MZ")),
                    "Executable found among private resources")
            with (output / key).open("xb") as stream:
                stream.write(body)
            need.remove(key)

    for source in sources:
        if source.is_dir():
            for h in sorted(need):
                local = relative(source, h)
                if local.is_file() and local.stat().st_size == book["local"][h]["bytes"]:
                    keep(local.read_bytes())
            for kit in selected.values():
                for name, key, _, product in kit["members"]:
                    key = kit.get("layouts", {}).get(key, key)
                    if product or key not in need:
                        continue
                    candidate = relative(source, name)
                    if candidate.is_file() and candidate.stat().st_size == book["local"][key]["bytes"]:
                        keep(candidate.read_bytes())
        elif zipfile.is_zipfile(source):
            with zipfile.ZipFile(source) as archive:
                for entry in archive.infolist():
                    if Path(entry.filename).name in leaves and entry.file_size in sizes:
                        keep(archive.read(entry))
        elif source.is_file() and source.stat().st_size in sizes:
            keep(source.read_bytes())
        else:
            raise ValueError(f"Missing or unrecognized input: {source.name}")
    if need:
        for h in sorted(need):
            print(book["local"][h]["leaf"], h, file=sys.stderr)
        raise ValueError(f"{len(need)} inputs missing. Pass the partial store and additional sources to a new run")
    print(f"Collected {len(wanted)} fixed local resources outside the checkout")


def assemble(spec, built, vault, directory):
    directory.mkdir()
    path = relative(directory, spec["filename"])
    with zipfile.ZipFile(path, "x") as output:
        for name, expected, index, product in spec["members"]:
            source = spec.get("layouts", {}).get(expected, expected)
            body = relative(built, product) if product else relative(vault, source)
            require(body.is_file(), f"Missing {product or name}. Supply {source}")
            data = body.read_bytes()
            if source != expected:
                require(not product and digest(data) == source, f"Wrong input lobby for {name}")
                from outfit_lobby import upgrade
                data = upgrade(data)
            require(digest(data) == expected, f"Input mismatch for {name}")
            date, system, attributes, mode = spec["entries"][index]
            info = zipfile.ZipInfo(name, tuple(date))
            info.create_system, info.external_attr = system, attributes
            output.writestr(info, data, compress_type=mode, compresslevel=spec["deflate"])
    with zipfile.ZipFile(path) as reopened:
        require(reopened.namelist() == [v[0] for v in spec["members"]], "Changed file order")
        for name, checksum, index, _ in spec["members"]:
            info = reopened.getinfo(name)
            actual = [list(info.date_time), info.create_system, info.external_attr, info.compress_type]
            require(actual == spec["entries"][index], f"ZIP metadata differs at {name}")
            require(digest(reopened.read(info)) == checksum, f"ZIP member differs at {name}")
    result = digest(path.read_bytes())
    return {"members": len(spec["members"]), "sha256": result, "zip_exact": result == spec["sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--only", action="append", help="Recipe ID, repeat to add another")
    parser.add_argument("--writer", choices=["zlib", "zlib-ng"], help="Select the corresponding historical set")
    parser.add_argument("--collect", action="append", type=Path, help="Read one local directory, file or archive")
    parser.add_argument("--built", type=Path, help="Root of new builds")
    parser.add_argument("--inputs", type=Path, help="Local kit resource store")
    parser.add_argument("--out", type=Path, help="New directory outside the checkout")
    parser.add_argument("--exact-zip", action="store_true")
    args = parser.parse_args()
    book = read_json(BOOK)
    check_book(book)
    if args.check:
        return
    require(set(args.only or []).issubset(book["kits"]), "Unknown kit ID")
    selected = {k: v for k, v in book["kits"].items() if (not args.only or k in args.only)
                and (not args.writer or v["writer"] == args.writer)}
    require(selected, "No matching recipes")
    require(args.out, "Specify a new external output location with --out")
    if args.collect:
        collect(book, selected, args.collect, args.out)
        return
    require(args.built and args.inputs, "Set --built and --inputs. See docs/rebuilding.md")
    output = outside(args.out)
    output.mkdir(parents=True)
    report = {}
    for label, spec in selected.items():
        row = assemble(spec, args.built, args.inputs, output / label)
        report[label] = row
        print(label, row["members"], "ZIP match" if row["zip_exact"] else "Member match only", flush=True)
    evidence = dict(compressor=zlib.ZLIB_RUNTIME_VERSION, builds=report)
    (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    if args.exact_zip:
        require(all(row["zip_exact"] for row in report.values()), "Check compression library and version")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        sys.exit(f"kits: {exc}")
