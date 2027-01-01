"""Checks shared by the final Modernized and Valor packaging steps."""
from __future__ import annotations

from pathlib import Path
import os
import struct
import json

from stage import Sources, digest, read_json, relative, require


def checked(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, f"Digest mismatch for {path.name}")
    return data


def work_area(out):
    out.mkdir(parents=True, exist_ok=False)
    scratch = out / "scratch"
    scratch.mkdir()
    for key in ("TMPDIR", "TMP", "TEMP"):
        os.environ[key] = str(scratch)


class VerifiedStages:
    """Bind the link to actual pilot artifacts and the original ordered object list."""

    def __init__(self, config, folder, profile, regions):
        self.catalog = Sources()
        self.folder = folder.resolve()
        self.profile = profile
        require(config.is_file(), "Use --config with a private copy of config.example.json")
        settings = read_json(config)
        self.sdk = Path(settings.get("sdk", ""))
        self.arm = Path(settings.get("arm_bin", ""))
        require(self.sdk.is_absolute() and self.arm.is_absolute(), "Set absolute sdk and arm_bin paths")
        self.stock = {}
        self.artifacts = {}
        for region in regions:
            label = f"{profile}-{region}"
            stage = self.catalog.index["stages"][label]
            report = self.output(region) / "build.json"
            require(report.is_file(), f"First run tools/stage.py --build for {label}")
            artifacts = read_json(report)["artifacts"]
            require(artifacts == stage["artifacts"], f"Unexpected pilot receipt: {label}")
            for name, key in artifacts.items():
                checked(relative(self.output(region), name), key)
            self.artifacts[region] = artifacts
            self.stock[region] = checked(Path(settings["code"][region]),
                                         self.catalog.targets[region]["code_sha256"])
            private = read_json(self.folder / label / "build_config.json")
            for k in ["sdk", "arm_bin"]:
                require(Path(private[k]).resolve() == Path(settings[k]).resolve(), f"Pilot {k} mismatch")
            driver = self.folder / label / "build.py"
            checked(driver, stage["sources"]["build.py"])
        lock = self.catalog.public(self.catalog.index["common"]["dependencies.lock.json"])
        for pin in json.loads(lock)["build_inputs"]:
            checked(relative(self.sdk, pin["path"]), pin["sha256"])
        self.packer = self.sdk / "vendor/3gxtool/opt/devkitpro/tools/bin/3gxtool.exe"
        checked(self.packer, "1c6949ad3536397e071b657507366a6015f4f88f104f5195bbd207355095d8c8")

    def directory(self, region):
        return self.folder / (self.profile + "-" + region)

    def output(self, region):
        return self.directory(region) / "outputs/preview"


def runtime_image(plugin, title):
    require(plugin.startswith(b"3GX$0002"), "Unexpected plugin format")
    count, offset = struct.unpack_from("<II", plugin, 0x80)
    require(count == 1 and struct.unpack_from("<I", plugin, offset)[0] == int(title[-8:], 16),
            "Wrong title ID")
    text = struct.unpack_from("<I", plugin, 0x58)[0]
    require(0x94 <= text < len(plugin), "Invalid payload offset")
    return plugin[0x64:0x74] + plugin[text:]
