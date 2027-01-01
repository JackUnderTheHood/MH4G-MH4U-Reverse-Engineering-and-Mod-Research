"""Stage and run the ordinary Flattened Terrain author compilers in private work."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
RECIPES = HERE / "recipes"
REPOSITORY = HERE.parents[1]
CHAIN = {row["revision"]: row for row in json.loads((RECIPES / "release-chain.json").read_text(encoding="utf8"))}
MARKER = ".mh4t-author-workspace"
RUNS = {
    "0.12.3-dunes": ("tests/dune_crests.py", "--root", ("0.12.2-web-restoration",),
                    ("exports/Areas-v0.12.2/Dunes", "exports/Areas-v0.12.3/Dunes")),
    "0.12.4-ford": ("tests/ford_handoff.py", "--root", ("0.12.3-dunes",),
                   ("exports/Steppe-Fields-v0.8.2", "exports/Steppe-Fields-v0.8.3")),
    "0.12.5-pond": ("tests/pool_handoff.py", "--root", ("0.12.4-ford",), ()),
    "0.12.6-vista": ("reports/vista-0126/lab/issue_v.py", "--output", ("0.12.5-pond",), ()),
    "0.12.7-terrace": ("reports/terrace-0127/lab/issue_t.py", "--output", ("0.12.5-pond", "0.12.6-vista"), ()),
    "0.12.8-meadow": ("reports/meadow-0128/lab/issue_m.py", "--output", ("0.12.7-terrace",), ()),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def private_work(path, existing=True):
    folder = path.resolve()
    require(not folder.is_relative_to(REPOSITORY), "Select a private directory outside this source repository.")
    if existing:
        require((folder / MARKER).is_file(), "Run the stage command to prepare this private workspace.")
    else:
        require(not folder.exists() or folder.is_dir() and not any(folder.iterdir()), "Choose a fresh, empty work directory.")
    return folder


def inside(folder, path):
    require(path.resolve().is_relative_to(folder), "Workspace path escapes private directory: " + str(path))
    return path


def stage(args):
    work = private_work(args.work, False)
    shutil.copytree(HERE / "authoring", work, dirs_exist_ok=True)
    shutil.copytree(HERE.parent / "editor/src", work / "src")
    shutil.copytree(HERE / "plans", work / "plans")
    (work / "exports").mkdir()
    (work / "temp").mkdir()
    (work / MARKER).write_text("MH4T normal-transition author workspace\n", encoding="ascii")
    print("Prepared private author source, plans, regional reader and replay fixtures at", work)


def inventory(path, expected):
    require(path.is_file() and digest(path) == expected, "Missing or unrecognized predecessor inventory: " + str(path))
    result = {}
    for line in path.read_text(encoding="utf8").splitlines():
        pin, relative = line.split("  ", 1)
        normalized = PurePosixPath(relative)
        require(len(pin) == 64 and relative == normalized.as_posix() and not normalized.is_absolute()
                and ".." not in normalized.parts and "\\" not in relative and ":" not in relative,
                "Unsafe inventory entry: " + relative)
        require(relative not in result, "Duplicate inventory entry")
        result[relative] = pin
    return result


def attach(args):
    work = private_work(args.work)
    record = CHAIN[args.revision]
    source = args.input.resolve()
    expected = record["original_inventory_sha256"]
    pins = inventory(source / "SHA256SUMS.txt", expected)
    target = inside(work, work / "exports" / record["historical_folder"])
    require(not target.exists(), "Predecessor already staged; preserve the existing workspace.")
    wanted = [n for n in pins if n == "mapping.json" or (n.startswith("Azahar/") and "-Complete" in n and n.endswith(".zip"))]
    require("mapping.json" in wanted and len(wanted) == 4, "Historical transfer is missing a complete region.")
    if args.full:
        wanted = list(pins)
    for relative in wanted:
        p = source / relative
        require(p.is_file() and digest(p) == pins[relative], "Missing or mismatched private handoff member: " + relative)
    for relative in wanted:
        destination = inside(work, target / relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, destination)
    shutil.copy2(source / "SHA256SUMS.txt", target / "SHA256SUMS.txt")
    print(f"Attached {len(wanted)} verified private predecessor files for {args.revision}")


def seal(args):
    """Qualify a byte-identical replay as input to the next historical compiler."""
    work = private_work(args.work)
    record = CHAIN[args.revision]
    recipe = RECIPES / args.revision
    target = inside(work, work / "exports" / record["historical_folder"])
    pinfile = recipe / "inventory.sha256"
    pins = inventory(pinfile, record["original_inventory_sha256"])
    template = recipe / "README.historical.md.in"
    if args.readme is not None:
        template = args.readme.resolve()
        require(template.is_file() and digest(template) == pins["README.md"],
                "The supplied README does not match the original inventory for " + args.revision)
    elif not (target / "README.md").is_file() and not template.is_file():
        raise ValueError("Use --readme with the original README.md for " + args.revision)
    ancillary = {"README.md": template, "verify.py": recipe / "verify.py"}
    for relative, pin in pins.items():
        destination = inside(work, target / relative)
        source = destination if destination.exists() else ancillary.get(relative)
        require(source is not None and source.is_file() and digest(source) == pin,
                "Replay is not byte-identical to the historical input set: " + relative)
    for relative, source in ancillary.items():
        destination = inside(work, target / relative)
        if relative in pins and not destination.exists():
            shutil.copy2(source, destination)
    destination = inside(work, target / "SHA256SUMS.txt")
    require(not destination.exists() or digest(destination) == record["original_inventory_sha256"], "Conflicting inventory")
    if not destination.exists():
        shutil.copy2(pinfile, destination)
    print("PASS: exact historical replay inventory", args.revision)


def run(args):
    work = private_work(args.work)
    entry, switch, predecessors, other = RUNS[args.revision]
    for revision in predecessors:
        rec = CHAIN[revision]
        path = inside(work, work / "exports" / rec["historical_folder"] / "SHA256SUMS.txt")
        inventory(path, rec["original_inventory_sha256"])
    for path in other:
        require(inside(work, work / path).is_dir(), "Missing required private desktop export: " + path)
    target = inside(work, work / "exports" / CHAIN[args.revision]["historical_folder"])
    require(target.is_dir() if args.check else not target.exists(),
            "Use --check with an existing complete copy, or a fresh work directory for generation.")
    code_metadata = json.loads((RECIPES / "0.12.5-pond/regional-hashes.json").read_text(encoding="utf8"))
    env = dict(os.environ)
    # Meadow consumes the previous regional visual archive and preserves its geometry;
    # earlier compilers also replay native ARM queries on matching private originals.
    if args.revision != "0.12.8-meadow":
        require(args.title_root is not None and args.title_root.is_dir(), "Supply --title-root with the original regional title tree.")
        env["MH4T_TITLE_ROOT"] = str(args.title_root.resolve())
        for region, path in (("JPN", args.jpn_code), ("USA", args.usa_code), ("EUR", args.eur_code)):
            require(path is not None and path.is_file() and digest(path) == code_metadata[region]["program"],
                    "Supply the matching decompressed update code using --" + region.lower() + "-code.")
            env[f"MH4T_{region}_CODE"] = str(path.resolve())
    local = [work / "tests", work / "reports/room-geometry/lab", work / "reports/vista-0126/lab",
             work / "reports/terrace-0127/lab", work / "reports/meadow-0128/lab"]
    for dependency in args.dependency_path:
        require(dependency.is_dir(), "Missing analysis dependency directory: " + str(dependency))
    env["PYTHONPATH"] = os.pathsep.join(str(p.resolve()) for p in [*local, *args.dependency_path])
    for variable in ("TEMP", "TMP", "TMPDIR"):
        env[variable] = str(inside(work, work / "temp"))
    command = [sys.executable, "-B", str(work / entry), switch, str(target)]
    if args.revision == "0.12.5-pond":
        require(args.host is not None and args.host.is_file(), "Build the private optional BuildPool.exe first (editor/build.ps1 -Pond).")
        command.extend(("--host", str(args.host.resolve())))
    if args.check:
        command.append("--check")
    subprocess.run(command, cwd=work, env=env, check=True)


def synthetic(args):
    work = private_work(args.work)
    paths = [work / "tests", work / "reports/room-geometry/lab", work / "reports/vista-0126/lab",
             work / "reports/terrace-0127/lab", work / "reports/meadow-0128/lab", *args.dependency_path]
    require(all(path.is_dir() for path in paths), "Supply the installed analysis dependency directories.")
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(str(p.resolve()) for p in paths)
    for variable in ("TEMP", "TMP", "TMPDIR"):
        env[variable] = str(inside(work, work / "temp"))
    subprocess.run([sys.executable, "-B", str(work / "tests/synthetic_author.py")], cwd=work, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stage_parser = commands.add_parser("stage")
    stage_parser.add_argument("--work", type=Path, required=True)
    stage_parser.set_defaults(action=stage)
    synthetic_parser = commands.add_parser("synthetic")
    synthetic_parser.add_argument("--work", type=Path, required=True)
    synthetic_parser.add_argument("--dependency-path", type=Path, action="append", default=[])
    synthetic_parser.set_defaults(action=synthetic)
    for keyword, action in (("attach", attach), ("seal", seal), ("run", run)):
        command = commands.add_parser(keyword)
        command.add_argument("--work", type=Path, required=True)
        command.add_argument("--revision", choices=RUNS if keyword == "run" else CHAIN, required=True)
        command.set_defaults(action=action)
    commands.choices["seal"].add_argument(
        "--readme", type=Path, help="Exact README.md from the private release, required for a new Terrace or Meadow export")
    attach_parser = commands.choices["attach"]
    attach_parser.add_argument("--input", type=Path, required=True)
    attach_parser.add_argument("--full", action="store_true", help="Copy all verified historical artifacts into private work")
    run_parser = commands.choices["run"]
    for flag in ("title-root", "jpn-code", "usa-code", "eur-code", "host"):
        run_parser.add_argument("--" + flag, type=Path)
    run_parser.add_argument("--dependency-path", type=Path, action="append", default=[])
    run_parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        args.action(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, str(error) + "\nKeep inputs private and provide the required matching originals and prior artifacts.\n")


if __name__ == "__main__":
    main()
