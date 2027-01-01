"""Build the isolated MH4G 3GX migration preview."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import subprocess


ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "build_config.json").read_text(encoding="utf-8"))
LOCK = ROOT / "dependencies.lock.json"
SDK = Path(CONFIG["sdk"])
BASE = Path(CONFIG["r3_reference"])
CLEAN = Path(CONFIG["stock"])
ARM = Path(CONFIG["arm_bin"])



def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected.lower():
        raise ValueError(f"Unexpected SHA-256: {path}")
    return data


def elf_symbols(path):
    output = subprocess.check_output([ARM / "arm-none-eabi-nm.exe", "-n", path], text=True)
    return {
        parts[2]: int(parts[0], 16)
        for line in output.splitlines() if len(parts := line.split()) == 3
    }


def patch_hook_entry(elf):
    """Redirect only the checked TLS helper in the private linked ELF."""
    symbols = elf_symbols(elf)
    original = symbols["_ZL19SetHookContextInTLSPN18CTRPluginFramework11HookContextE"]
    checker = symbols["__hook__CheckTlsValue"]
    replacement = symbols["SharedAdapterSetHookContext"]
    data = bytearray(elf.read_bytes())
    table = struct.unpack_from("<I", data, 28)[0]
    stride, count = struct.unpack_from("<HH", data, 42)
    offsets = []
    for i in range(count):
        kind, offset, address, _, size, _, flags, _ = struct.unpack_from("<8I", data, table + i * stride)
        if kind == 1 and flags & 1 and address <= original <= address + size - 32:
            offsets.append(offset + original - address)
    if len(offsets) != 1:
        raise ValueError("TLS helper must belong to one executable ELF segment")

    def branch(site, target, opcode):
        delta = target - site - 8
        if delta & 3 or not -(1 << 25) <= delta < (1 << 25):
            raise ValueError("Unencodable linked ARM branch")
        return opcode | ((delta >> 2) & 0xffffff)

    offset = offsets[0]
    expected = (0xe92d4030, 0xe1a04000, 0xee1d5f70, 0xe285503c, 0xe5950000,
                branch(original + 20, checker, 0xeb000000), 0xe5854000, 0xe8bd8030)
    if struct.unpack_from("<8I", data, offset) != expected:
        raise ValueError("CTRPF TLS helper preimage changed")
    struct.pack_into("<I", data, offset, branch(original, replacement, 0xea000000))
    elf.write_bytes(data)
    return {"original": hex(original), "replacement": hex(replacement), "checker": hex(checker)}


def inventory(manifest, code, clean):
    rows = [*manifest["hooks"],
        {"site": 0x006871fc, "native": 0xe2844001, "group": "q9"},
        {"site": 0x00687230, "native": 0xe320f000, "group": "q9"},
        {"site": 0x00b3f784, "native": 0xed800a0e, "group": "q9"},
        {"site": 0x00b3f798, "native": 0xebfec1b2, "group": "q9"},
        {"site": 0x00b3f490, "native": 0x1a0001d1, "group": "q9"},
        {"site": 0x00b3fdf0, "native": 0x0a00003b, "group": "q9"},
        {"site": 0x0059f9d8, "native": 0xe5d4002e, "group": "q9"},
        {"site": 0x00af9904, "native": 0xe59f2158, "group": "q9"},
        {"site": 0x00b3f464, "native": 0xebfec27f, "group": "q9"},
    ]
    rows = [{**row, "group": "resident"} if row["site"] == 0x00b05488 else row
            for row in rows]
    groups = {"resident": "Resident", "observer": "Observer", "q9": "Q9"}
    if Counter(row["group"] for row in rows) != {"resident": 17, "observer": 3, "q9": 39}:
        raise ValueError("Hook-group counts changed")
    if len({row["site"] for row in rows}) != len(rows):
        raise ValueError("Duplicate hook site")
    lines = []
    for row in rows:
        site = row["site"]
        offset = site - 0x100000
        if offset % 4 or not 0 <= offset <= len(code) - 4:
            raise ValueError(f"Invalid hook site {site:#010x}")
        if struct.unpack_from("<I", code, offset)[0] != row["native"]:
            raise ValueError(f"Native preimage mismatch at {site:#010x}")
        original = struct.unpack_from("<I", clean, offset)[0]
        if original != row["native"] and (site, row["native"], original) != (
            0x00b05488, 0xea0b2248, 0xe92d5ff0
        ):
            raise ValueError(f"Unexplained clean-image mismatch at {site:#010x}")
        lines.append(f'    {{0x{site:08x}, 0x{original:08x}, Group::{groups[row["group"]]}}},')
    return "\n".join([
        "#pragma once", "#include <stdint.h>", "namespace SharedAdapter {",
        "enum class Group { Resident, Observer, Q9 };",
        "struct HookSite { uint32_t site, native; Group group; };",
        "constexpr HookSite inventory[] = {", *lines, "};", "}", "",
    ])


MACROS = ('HUD_R3_ROOM_CHECK', 'HUD_TEXT_GROUP_476', 'HUD_PRIVATE_B_354', 'HUD_ZERO_283', 'HUD_CONTROL_ROW1_481', 'HUD_TILT_POSITION_484', 'HUD_X_SIGN_502', 'HUD_RED_CROSS_500', 'HUD_REVERSE_Y_498', 'HUD_GOLD_496', 'HUD_VISITS_600', 'HUD_TOP_POSITION_496', 'HUD_ROUTE_276', 'HUD_SOURCE_268', 'HUD_RAW_267', 'HUD_SHARED_265', 'HUD_SHADER_HOLD_254', 'HUD_GROUP_MATERIAL_71111', 'HUD_FIXED_GROUPS_251', 'HUD_OWNED_STARTUP', 'HUD_MANUAL_517', 'NATIVE123_SHARED', 'HUD_WIDE_FRAME')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", choices=["preview", "rebuild"], default="preview", nargs="?")
    args = parser.parse_args()
    out = ROOT / "outputs" / args.out
    out.mkdir(parents=True, exist_ok=True)

    clean = checked(CLEAN, "eb2b6b9c4bc10d2c9ea5b00d05e87a6a5bbad4768298b17c6d24e8f50f6283d5")
    for address, expected in ((0xb53f7c, 0xe92d41f0), (0xce782c, 0xe1a00000),
                              (0xca78f8, 0xeafaba18), (0xb56160, 0xe2800a0a), (0xb05538, 0xe5c09371),
                              (0xb05488, 0xe92d5ff0), (0xca92a8, 0xe92d41f0),
                              (0xbd1af0, 0xe1100001), (0xbd1bb0, 0xe59f0294),
                              (0xbd1be4, 0xed9d0a09), (0xbd1c18, 0xebfd6fce),
                              (0xbd1c20, 0xed9f0a8b), (0xb0134c, 0xeaffbac5),
                              (0xbd1e4c, 0x00f976b8), (0xbd1e54, 0x44870000),
                              (0xaefe68, 0xed9f0a0d), (0xb2eca4, 0xe92d4ff7),
                              (0xb2db58, 0xe92d4070), (0xb5418c, 0xe92d4ff0),
                              (0xafd8bc, 0xedd10ae7), (0xb3f700, 0xedc09a0e),
                              (0xaf6538, 0xe92d4ff1), (0xaf953c, 0xe5f40016),
                              (0xaf9550, 0xe28dd098), (0xaf9570, 0xe28dd098),
                              (0x5a0bfc, 0xe28dd020), (0x5a0c00, 0xe8bd8ff0),
                              (0xaf8c70, 0xe15a000b), (0xb110d4, 0x1a0002f9),
                              (0xb110e8, 0xe19210ba), (0xb11108, 0xe19010ba),
                              (0xaf8d00, 0xe19210b1), (0xaf67a0, 0xeb005bf9)):
        if struct.unpack_from("<I", clean, address - 0x100000)[0] != expected:
            raise ValueError(f"Native callee preimage differs at {address:#010x}")
    header = out / "hook_inventory.hpp"
    # The archived R3 path is an optional independent cross-check.
    regional = checked(ROOT / "regional_hook_inventory.hpp",
                       "7ed2d867700f36e53f3dbcbf33d20d4b92d380688b917be3b1c461255db698c1")
    if CONFIG.get("r3_reference"):
        manifest = json.loads(checked(BASE / "manifest.json",
            "4bf2eef7c4309bd692312a42ee8977f8c3f81869a4994312f58cf6ebe7a03da0"))
        code = checked(BASE / "exefs/code.bin", manifest["files"]["exefs/code.bin"]["sha256"])
        generated = inventory(manifest, code, clean).replace("\n", "\r\n").encode("ascii")
        if generated != regional:
            raise ValueError("R3 comparison does not match the regional inventory")
    header.write_bytes(regional)

    lock = json.loads(checked(LOCK, "08f8fa37c8909b601557b4692f42b59bbe4c2a5ce4d7ea832116db47cfe3b59a"))
    headers = json.loads((SDK / "evidence/upstream/header_files.json").read_bytes())
    if digest(json.dumps(headers, separators=(",", ":")).encode()) != lock["header_tree_sha256"]:
        raise ValueError("SDK header inventory mismatch")
    for pin in lock["build_inputs"] + [{"path": p, "sha256": h} for p, h in headers]:
        path = (SDK / pin["path"]).resolve()
        if not path.is_relative_to((SDK / "vendor").resolve()):
            raise ValueError(f"SDK pin outside the vendor directory: {path}")
        checked(path, pin["sha256"])

    devkit = SDK / "vendor/devkit-libs/opt/devkitpro"
    arm = devkit / "devkitARM"
    cxx = arm / "arm-none-eabi/include/c++/15.1.0"
    runtime = arm / "arm-none-eabi/lib/armv6k/fpu"
    gcc = arm / "lib/gcc/arm-none-eabi/15.1.0/armv6k/fpu"
    flags = ["-march=armv6k", "-mtune=mpcore", "-mfpu=vfp", "-mfloat-abi=hard", "-marm", "-mtp=soft"]
    includes = ["-I", str(out)]
    for path in (SDK / "vendor/ctrpf-sdk/include", SDK / "vendor/ctrpf/Library/include",
                 cxx, cxx / "arm-none-eabi/armv6k/fpu", cxx / "backward",
                 arm / "arm-none-eabi/include", devkit / "libctru/include"):
        includes += ["-isystem", str(path)]

    elf, plugin = (out / f"MH4GMods.{ext}" for ext in ("elf", "3gx"))
    sources = [ROOT / "source" / name for name in (
        "main.cpp", "gp_circular_effect.cpp", "shared_gp_window.cpp", "qol.cpp", "map_info.cpp", "climate.cpp", "charge_blade_gp.cpp",
        "life_honing.cpp", "shared_action_setter.cpp", "gathering_timing.cpp", "gathering_input.cpp", "transmog_unified.cpp", "locale_routes.cpp", "menu.cpp", "valor_ed.cpp")]
    objects = [out / (source.stem + ".o") for source in sources]
    compiler = ARM / "arm-none-eabi-g++.exe"
    packer = SDK / "vendor/3gxtool/opt/devkitpro/tools/bin/3gxtool.exe"
    for source, obj in zip(sources, objects):
        gp_flags = ["-I", str(LOCK.parent / "include"), "-fno-strict-aliasing",
                    "-Wno-unused-function", "-Wno-unused-variable"] if source.stem == "gp_circular_effect" else []
        if source.stem == "menu":
            gp_flags = ["-fno-strict-aliasing", "-DTRANSMOG_UNIFIED"]
        elif source.stem == "main":
            gp_flags = ["-fno-strict-aliasing"]
        elif source.stem == "transmog_unified":
            gp_flags = ["-DTRANSMOG_UNIFIED"]
        subprocess.run([compiler, *flags, *includes, "-nostdinc++", "-D__3DS__", "-std=gnu++11",
                        "-Os", "-Wall", "-Wextra", "-Werror", "-fno-rtti", "-fno-exceptions",
                        "-ffunction-sections", "-fdata-sections", "-mword-relocations",
                        *gp_flags, "-c", source, "-o", obj], check=True)
    hook_flags = out / "hook_flags.o"
    subprocess.run([compiler, *flags, "-c", ROOT / "source/hook_flags.S", "-o", hook_flags], check=True)
    objects.append(hook_flags)
    hooks = out / "hooks.o"
    subprocess.run([compiler, *flags, "-DTRANSMOG_UNIFIED", "-c", ROOT / "source/hooks.S", "-o", hooks], check=True)
    objects.append(hooks)
    native = ROOT / "source/native123"
    for source, name in ((native / "main.cpp", "native123_main"),
                         (ROOT / "source/native123_adapter.cpp", "native123_adapter"),
                         (ROOT / "source/damage_adapter.cpp", "damage_adapter")):
        obj = out / (name + ".o")
        subprocess.run([compiler, *flags, *includes, "-I", ROOT / "source",
                        "-DNATIVE123_SHARED", "-DNATIVE123_DIGIT_ATLAS", "-DNATIVE123_DENSE_ATLAS", "-DNATIVE123_MHGU_FONT", "-DNATIVE123_LIVE_DAMAGE", "-DNATIVE123_RETAINED_REUSE", "-DNATIVE123_WIDE_FRAME", "-DGX_EARLY_SAVED_DENIAL", "-DGX_VERIFIED_REPLAY", "-DGX_WITHDRAWN_SOURCES", "-DGX_ALL_BACKING_SOURCES", "-DGX_PAIRED_MATERIAL_SOURCES", "-DGX_OBSERVED_EMPTY_ADMISSION", "-nostdinc++", "-D__3DS__", "-std=gnu++11",
                        "-Os", "-Wall", "-Wextra", "-Werror", "-fno-rtti", "-fno-exceptions",
                        "-ffunction-sections", "-fdata-sections", "-mword-relocations",
                        "-c", source, "-o", obj], check=True)
        objects.append(obj)
    for source in (native/"entry.S", native/"upper_match.S", native/"upper_pass.S", native/"assets.S", native/"legacy/hud_numeric_native_bindings.S"):
        obj = out / (source.stem + ".o")
        options = [v for macro in MACROS for v in ("--defsym", macro + "=1")]
        subprocess.run([ARM / "arm-none-eabi-as.exe", "-march=armv6k", "-mfpu=vfp",
                        *options, "-o", obj, source], check=True)
        objects.append(obj)
    provenance = json.loads((native / "legacy/provenance.json").read_text())
    targets = sorted({b["target"] for b in provenance["native_branches"] if not b["internal"]})
    defs = [f"-Wl,--defsym,game_{target:08x}=0x{target:08x}" for target in targets]

    subprocess.run([compiler, *flags, "-nostdlib", "-T", SDK / "vendor/ctrpf/TestPlugin/3gx.ld",
                    f"-Wl,-Map={out / 'MH4GMods.map'}",
                    "-Wl,--wrap=_ZN18CTRPluginFramework11Preferences12LoadSettingsEv",
                    "-Wl,-z,noexecstack,--gc-sections,-u,SharedAdapterSetHookContext,-u,GatheringRateReplay,-u,GatheringDelayReplay,"
                    "-u,GatheringInputBegin,-u,GatheringInputSkip,-u,GatheringInputEarly,-u,GatheringInputClear,"
                    "-u,GatheringInputAfterClear,-u,GatheringInputSample,-u,GatheringInputNormal,"
                    "-u,GatheringCycleStart,-u,GatheringCycleEnd,-u,GatheringCycleInterrupted,"
                    "-u,GatheringBeforeActionReplace,-u,GatheringMineStart,-u,GatheringCatchStart,"
                    "-u,GatheringToolConsume,-u,GatheringPoolReset,-u,GatheringPoolRemove,"
                    "-u,GatheringManagerReset,-u,GatheringManagerReplace,-u,GatheringManagerDetach,-u,GatheringPrompt,"
                    "-u,GatheringRuleEntry,-u,GatheringRuleNext,-u,GatheringRuleFalse,-u,GatheringRuleTrue,"
                    "-u,GatheringToolQuery,-u,GatheringToolCompare,-u,GatheringToolBranch,"
                    "-u,GatheringToolLoadInventory,-u,GatheringToolLoadOther,-u,GatheringToolLoadFinal",
                    *defs, gcc / "crti.o", gcc / "crtbegin.o", *objects,
                    "-Wl,--start-group", SDK / "vendor/ctrpf-sdk/lib/libctrpf.a",
                    devkit / "libctru/lib/libctru.a",
                    *(runtime / name for name in ("libstdc++.a", "libsupc++.a", "libm.a", "libc.a", "libsysbase.a")),
                    gcc / "libgcc.a", "-Wl,--end-group", gcc / "crtend.o", gcc / "crtn.o", "-o", elf], check=True)
    flags_patch = patch_hook_entry(elf)
    subprocess.run([packer, "-s", elf, ROOT / "MH4GMods.plgInfo", plugin], check=True)
    report = {
        "status": "COMBINED_LINK_ONLY",
        "hook_groups": {"resident": 17, "observer": 3, "q9": 39},
        "shared_adapter_tls_redirect": flags_patch,
        "sources": {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in (
            ROOT / "build.py", ROOT / "MH4GMods.plgInfo", *sorted(p for p in (ROOT / "source").rglob("*") if p.is_file()))},
        "artifacts": {p.name: digest(p.read_bytes()) for p in (header, *objects, elf, plugin)},
    }
    (out / "build.json").write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
