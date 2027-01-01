"""Audit the exact source candidate and optionally export it to a fresh directory."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import unquote, urlsplit

import impact
from import_book import read_book
import inputs
import kits
from stage import ROOT, Sources, digest, outside, read_json, require

ALLOW = "catalog/allowlist.json"
ROOT_NAMES = {".gitattributes", ".gitignore", ".github/workflows/ci.yml"}
VIEWER_SOURCES = {"knowledge-base/tools/explorer.css", "knowledge-base/tools/explorer.js"}
TYPES = {".c", ".cpp", ".cs", ".diff", ".h", ".hpp", ".in", ".inc", ".json", ".ld", ".md",
         ".mhfield", ".mhice", ".mhset", ".plgInfo", ".ps1", ".py", ".S", ".sha256", ".terrain",
         ".tsv", ".txt", ".xaml"}
HEX = re.compile(r"[0-9a-f]{64}")
HOSTS = {"github.com", "gitlab.com", "www.nexusmods.com", "schemas.microsoft.com"}
SECRETS = [
    re.compile(r"(?<![\w-])[a-zA-Z]:[\\/]|(?:^|[\s\"'=])/(?:Users|home|mnt|tmp|var/tmp)/", re.M),
    re.compile(r"(?i)(?:\\{2}[^\\\s]+\\(?:users|documents)|file:[/]+|https?://(?:localhost|127\.))"),
    re.compile(r"(?i)(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[a-z0-9]{24,}|github_pat_[a-z0-9_]{24,}|AKIA[A-Z0-9]{16})"),
    re.compile(r"""(?im)^\s*["']?(?:password|secret|api[_-]?key|access[_-]?token)["']?\s*[:=]\s*["'][^"'\r\n]{8,}"""),
    re.compile(r"(?:[A-Za-z0-9+/]{192}|(?:0x[0-9A-Fa-f]{2},\s*){150})"),
]
LINK = re.compile(r"!?\[[^\]\n]*\]\(([^()\n]+)\)")


def canonical(path):
    key = PurePosixPath(path)
    require(path and not key.is_absolute() and key.as_posix() == path and ".." not in key.parts
            and key.parts and ":" not in path and "\\" not in path and not any(
                x.startswith(".") and x not in (".gitignore", ".gitattributes", ".github")
                for x in key.parts), f"Unexpected path {path!r}")
    require(path in ROOT_NAMES or path in VIEWER_SOURCES or key.suffix in TYPES, f"Unsupported file type at {path}")
    return path


def candidate(root):
    files = {}
    folded = set()

    def walk(folder):
        for entry in os.scandir(folder):
            if folder == root and entry.name == ".git":
                continue
            path = Path(entry.path)
            require(not entry.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
                    "Directory links and symlinks are outside this candidate")
            if entry.is_dir():
                require(entry.name != ".git", "Nested repository")
                walk(path)
            else:
                require(entry.is_file(), "Unexpected special file")
                name = canonical(path.relative_to(root).as_posix())
                require(name.casefold() not in folded, f"Case collision at {name}")
                folded.add(name.casefold())
                require(entry.stat().st_size <= 1_048_576, f"Large file needs manual review: {name}")
                files[name] = path

    walk(root)
    return files


def no_duplicate_keys(items):
    obj = {}
    for name, value in items:
        require(name not in obj, f"Duplicate JSON key {name}")
        obj[name] = value
    return obj


def review(name, data):
    require(data and b"\x00" not in data and not data.startswith((b"PK\x03\x04", b"\x7fELF", b"MZ",
            b"PATCH", b"3GX$", b"\x1f\x8b", b"\x89PNG", b"\xff\xd8\xff")), f"Binary or empty file {name}")
    text = data.decode("utf-8")
    require(all(ch in "\r\n\t" or ord(ch) >= 32 for ch in text), f"Control characters in {name}")
    for index, test in enumerate(SECRETS):
        match = test.search(text)
        if match:
            line = text.count("\n", 0, match.start()) + 1
            raise ValueError(f"Review private path, credential or encoded data in {name} line {line}, rule {index}")
    for url in re.findall(r"""https?://[^'"\s)<>\]]+""", text):
        address = urlsplit(url)
        require(address.hostname in HOSTS and not address.username and not address.password
                and not address.port and not address.query, f"Review external location in {name}")
    if name.endswith(".json"):
        json.loads(text, object_pairs_hook=no_duplicate_keys)
    if name.endswith(".py"):
        compile(data, name, "exec")
    return text


def links(name, text, paths, dirs):
    count = 0
    for match in LINK.finditer(re.sub(r"(?ms)^```.*?^```[^\n]*", "", text)):
        raw = match[1].strip().strip("<>")
        if raw.startswith("https://"):
            continue
        left = unquote(raw.split("#", 1)[0])
        require(not left.startswith("/") and ":" not in left and "\\" not in left, f"Nonportable link in {name}")
        if not left:
            continue
        location = list(PurePosixPath(name).parent.parts)
        for part in PurePosixPath(left).parts:
            if part == "..":
                require(location, f"Link escapes checkout in {name}")
                location.pop()
            else:
                location.append(part)
        target = "/".join(location)
        require(target in paths or target in dirs, f"Broken link in {name} to {left}")
        count += 1
    return count


def keyed(rows):
    result = {r["id"]: r for r in rows}
    require(len(result) == len(rows), "Duplicate stable ID")
    return result


def catalog(paths, dirs):
    registry = read_json(ROOT / "catalog/modules.json")
    modules = keyed(registry["modules"])
    owners = keyed(registry["modules"] + registry["support"])
    releases = keyed(read_json(ROOT / "catalog/releases.json")["releases"])
    groups = keyed(read_json(ROOT / "catalog/evidence.json")["evidence"])
    book = read_json(kits.BOOK)
    targets = read_json(ROOT / "catalog/targets.json")
    verified = read_json(ROOT / "catalog/verification.json")
    require(len(modules) == 10, "Review the component scope")
    require({k: (x["title_id"], x["update"]) for k, x in targets.items()} == {
        "jpn": ("000400000011D700", "1.2"), "usa": ("0004000000126300", "1.1"),
        "eur": ("0004000000126100", "1.1")}, "Unknown title or update")
    for k, t in targets.items():
        require(k == t["id"] and HEX.fullmatch(t["code_sha256"]) and t["language_routes"], "Invalid target")
    for row in groups.values():
        require(row["records"] and set(row["records"]) <= paths and row["limits"], f"Evidence gap {row['id']}")
    for key, item in owners.items():
        require(item["directory"] in dirs and set(item["dependencies"]) <= owners.keys(), f"Owner {key}")
    for key, item in modules.items():
        require(item["readme"] in paths and set(item["recipes"]) <= paths, f"Broken entry point in {key}")
        require(item["source"] and set(item["source"]) <= paths | dirs, f"Source missing for {key}")
        require(item["releases"] and set(item["toolchain"]) <= registry["toolchains"].keys(), f"Build gap {key}")
        related = {r for r, x in releases.items() if key in x["components"]}
        require(set(item["releases"] + item["consumed_by"]) == related, f"Release references for {key}")
    for key, row in [*modules.items(), *releases.items()]:
        require(row["targets"] and set(row["targets"]) <= targets.keys(), f"Bad target for {key}")
        require(row["evidence"] and set(row["evidence"]) <= groups.keys(), f"Evidence reference in {key}")
    used = set()
    for key, item in releases.items():
        require(set(item["components"]) <= modules.keys(), f"Release owner {key}")
        for kit in item["kits"]:
            require(kit not in used and kit in book["kits"], f"Unknown or duplicate kit {kit}")
            require(book["kits"][kit]["region"] in {"all", *item["targets"]}, f"Region mismatch {kit}")
            used.add(kit)
    require(used == book["kits"].keys(), "Unassigned kit")
    records = read_book(ROOT / "catalog")
    require(records["format"] == 1, "Unknown import schema")
    for path, origins in records["files"].items():
        require(path in paths and origins, f"Unknown import destination {path}")
        for owner, project, source, sha, ev in origins:
            require(owner in owners and project and ev in groups and HEX.fullmatch(sha), f"Import at {path}")
            require(source and ":" not in source and "\\" not in source and not source.startswith("/")
                    and ".." not in PurePosixPath(source).parts, f"Nonportable source locator at {path}")

    sources = Sources()
    sources.check()
    require(all(row["owner"] in owners for row in sources.index["sources"].values()), "Unregistered source owner")
    require(all(row["owner"] in owners for row in sources.local.values()), "Unregistered private owner")
    inputs.sdk_manifest()
    kits.check_book(book)
    graph = impact.graph()
    for region in targets:
        for profile in impact.R2:
            rows = impact.hooks(region, profile)
            require(all(row[4] in owners for row in rows), "Unknown hook owner")
            count = 237 if region == "jpn" and profile == "feedback7" else 235
            if profile == "r2v128":
                count = 276 if region == "jpn" else 273
            require(len(rows) == count, "Bank cardinality mismatch")
    verify_records(verified, book, sources, releases, records["files"])
    print(f"{len(modules)} components, {len(releases)} releases, {len(groups)} evidence groups, "
          f"{len(graph)} dependency nodes and {len(records['files'])} mapped destinations.")


def verify_records(receipt, book, sources, releases, origins):
    refs = read_json(ROOT / impact.GP)
    require(len(refs) == len(receipt["gp"]) == 6, "Incomplete GP release pairs")
    for ref in refs:
        region, variant = ref["region"], ref["variant"]
        released = releases["gp-" + variant]["artifacts"][region]
        trial, = [v for v in receipt["gp"] if (v["region"], v["variant"]) == (region, variant)]
        require(ref["title"] == sources.targets[region]["title_id"] and trial["native_checked"]
                and trial["zip_exact"] and trial["members_verified"] == len(ref["members"]) == 6
                and ref["filename"] == released["filename"] and ref["cave_sha256"] == released["cave_sha256"]
                and all(ref[k] == released[k] == trial[k] for k in ("ips_sha256", "zip_sha256")),
                "Historical GP record mismatch")
    require(receipt["pilots"].keys() == sources.index["stages"].keys(), "Pilot scope")
    for label, stage in sources.index["stages"].items():
        built = receipt["pilots"][label]
        require(built["checked"] == len(stage["artifacts"]) and not built["differences"]
                and built["plugin"] == stage["artifacts"]["MH4GMods.3gx"], f"Stale receipt {label}")
    require(receipt["kits"].keys() == book["kits"].keys(), "Archive scope")
    for key, kit in book["kits"].items():
        result = receipt["kits"][key]
        require(result["sha256"] == kit["sha256"] and result["members"] == len(kit["members"])
                and result["zip_exact"], f"Archive record {key}")
    life = read_json(ROOT / "equipment/honing-life/standalone/inputs.json")
    for r in sources.targets:
        require(receipt["life"][r + "-v6"] == life[r]["release_ips_sha256"], "Life receipt")
        require(receipt["qol"][r]["build"] == receipt["pilots"]["qol-" + r]["plugin"], "QoL pilot")
        for key, family in (("qol", "qol"), ("modern13", "modern13")):
            require(any(row[1] == receipt[family][r]["plugin"] and row[3]
                        for kit in book["kits"].values() if kit["family"] == key for row in kit["members"]),
                    f"Missing promoted plugin for {r}")
    require(receipt["life"]["jpn-v6.1-selector-candidate"] == life["jpn"]["selector_fix_ips_sha256"],
            "Life selector receipt")
    variants = read_json(ROOT / "integrations/valor-flattened-terrain/releases.json")["variants"]
    require(receipt["links"].keys() == variants.keys(), "Final link scope")
    for key, record in receipt["links"].items():
        require(all(variants[key][k] == v for k, v in record.items()), f"Stale final link {key}")
    for item in read_json(ROOT / "terrain/flattened-terrain/recipes/release-chain.json"):
        folder = ROOT / "terrain/flattened-terrain/recipes" / item["revision"]
        pins = (folder / "inventory.sha256").read_bytes()
        require(digest(pins) == item["original_inventory_sha256"], "Changed terrain inventory")
        notes = [line.split("  ", 1)[0] for line in pins.decode("utf-8").splitlines()
                 if line.partition("  ")[2] == "README.md"]
        require(len(notes) == 1 and HEX.fullmatch(notes[0]), "Missing or duplicate historical README digest")
        template = folder / "README.historical.md.in"
        if item["revision"] in {"0.12.7-terrace", "0.12.8-meadow"}:
            document = folder / "README.md"
            require(document.is_file() and not template.exists() and digest(document.read_bytes()) != notes[0],
                    "Expected public notes and a separate private README")
        else:
            document = template
            require(digest(template.read_bytes()) == notes[0], "Historical template checksum")
        records = origins.get(document.relative_to(ROOT).as_posix(), [])
        require(len(records) == 1 and records[0][3] == notes[0], "Historical README source checksum")


def audit(export=None):
    files = candidate(ROOT)
    paths = set(files)
    require(ALLOW in paths, "The reviewed allowlist is missing")
    allow_data = files[ALLOW].read_bytes()
    allow = json.loads(allow_data)
    pins = allow["files"]
    require(allow["format"] == 1 and ALLOW not in pins, "Malformed approval record")
    extra = sorted(paths - pins.keys() - {ALLOW})
    missing = sorted(pins.keys() - paths)
    require(not extra and not missing, f"Review unlisted {extra[:4]} or missing files {missing[:4]}")
    dirs = {p.as_posix() for key in paths for p in PurePosixPath(key).parents}
    total = 0
    for name in sorted(files):
        data = files[name].read_bytes()
        require(name == ALLOW or digest(data) == pins[name], f"Unreviewed edit to {name}")
        text = review(name, data)
        if name.endswith(".md"):
            total += links(name, text, paths, dirs)
    catalog(paths, dirs)
    print(f"Reviewed {len(paths)} text files and {total} relative Markdown links.")
    if export:
        target = outside(export)
        target.mkdir(parents=True)
        for name, checksum in sorted({**pins, ALLOW: digest(allow_data)}.items()):
            body = files[name].read_bytes()
            require(digest(body) == checksum, f"Changed during export: {name}")
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(body)
            require(digest(dest.read_bytes()) == checksum, f"Export mismatch: {name}")
        require(set(candidate(target)) == paths, "Unexpected export contents")
        print(f"Exported {len(paths)} verified files. The export has no Git history.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="Write only this candidate into a new external directory")
    args = parser.parse_args()
    try:
        audit(args.export)
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as error:
        sys.exit(f"check: {error}")
