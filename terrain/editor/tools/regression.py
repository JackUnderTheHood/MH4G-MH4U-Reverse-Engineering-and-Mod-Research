"""Run the rebuilt desktop regression host against isolated copies of pinned exports."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys

EDITOR = Path(__file__).resolve().parents[1]
ROOT = EDITOR.parents[1]
FIXTURES = EDITOR / "tests" / "exports.json"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def inventory():
    pins = json.loads(FIXTURES.read_text(encoding="utf-8"))
    need(len(pins) == len({p.casefold() for p in pins}) == 54, "Expected 54 unique fixtures")
    for name, digest in pins.items():
        path = PurePosixPath(name)
        need(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name
             and "\\" not in name and ":" not in name and path.suffix in {".zip", ".terrain", ".mhset"}
             and re.fullmatch("[a-f0-9]{64}", digest), f"Bad fixture pin for {name}")
    return pins


def stage(exports, work):
    exports = exports.resolve(strict=True)
    need(exports.is_dir() and not exports.is_relative_to(ROOT), "Supply a private exports folder")
    need(not work.exists() and not work.is_relative_to(ROOT) and not work.is_relative_to(exports),
         "Choose a new folder outside exports and the checkout")
    pins = inventory()
    sources = {}
    for name, digest in pins.items():
        path = (exports / name).resolve()
        need(path.is_relative_to(exports) and path.is_file() and sha(path) == digest,
             f"Missing or changed export {name}. Supply the matching archived exports")
        sources[name] = path
    work.mkdir(parents=True)
    for name, path in sources.items():
        target = work / "exports" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with path.open("rb") as src, target.open("xb") as out:
            shutil.copyfileobj(src, out)
        need(sha(target) == pins[name], f"Fixture copy mismatch for {name}")
    print(f"Verified and staged {len(pins)} private fixtures.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", type=Path, required=True, help="Newly compiled distribution with -CompileTests")
    parser.add_argument("--exports", type=Path, required=True, help="Original private exports directory")
    parser.add_argument("--config", type=Path, required=True, help="Private config with three code paths")
    parser.add_argument("--title-root", type=Path, required=True)
    parser.add_argument("--romfs-root", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True, help="Short, fresh private output path")
    args = parser.parse_args()
    work = args.work.resolve()
    exe = args.desktop.resolve() / "asset-tests" / "TerrainEditor.Tests.exe"
    need(exe.is_file(), "Build the desktop distribution with -CompileTests first")
    cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
    data = {"MH4T_TITLE_ROOT": args.title_root, "MH4T_ROMFS_ROOT": args.romfs_root}
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("MH4T_", "TERRAIN_"))}
    for name, root in data.items():
        folder = root.resolve(strict=True)
        need(folder.is_dir() and not work.is_relative_to(folder), f"Choose a work area outside {name}")
        env[name] = str(folder)
    for region in ("jpn", "usa", "eur"):
        code = Path(cfg["code"][region]).resolve(strict=True)
        need(code.is_file(), f"Supply {region} code in the private config")
        env[f"MH4T_{region.upper()}_CODE"] = str(code)
    stage(args.exports, work)
    output = work / "output"
    output.mkdir()
    env.update(MH4T_TEST_OUTPUT=str(output), MH4T_AZAHAR_MODS=str(work / "unused-overlays"),
               TEMP=str(output), TMP=str(output), TMPDIR=str(output))
    with (output / "result.txt").open("xb") as log:
        result = subprocess.run([str(exe)], cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT)
    lines = (output / "result.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    for line in lines[-6:]:
        print(line)
    need(result.returncode == 0 and lines and re.fullmatch(r"PASS\s+\d+ assertions", lines[-1]),
         "The full regression did not pass. Inspect output/result.txt in the private work area")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError) as error:
        sys.exit(f"regression: {error}")
