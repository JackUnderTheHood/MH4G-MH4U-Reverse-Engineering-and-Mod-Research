#!/usr/bin/env python3
"""Build the merged MH4G v1.2 Fast Morph + Sword Charge GP release."""

from __future__ import annotations

import hashlib
import json
import struct
import zipfile
from pathlib import Path

from build_fast_morph_gp_burst_layeredfs_v3 import decode_ips, encode_ips
import build_mh4g_v4_native_fast_gp_phial_burst_rc3 as arm


from gp_workspace import project_root, GUIDE_EXAMPLE

PROJECT = project_root()
TITLE_ID = "000400000011D700"
GAME_VERSION = "MH4G Japanese/localized v1.2"
CODE_LOAD_BASE = 0x00100000

CAVE_BASE, CAVE_END = 0x00DCDCE8, 0x00DCE000
CAVE_SIZE = CAVE_END - CAVE_BASE
GP_ENTRY = 0x00DCDCE8
FAST_CONTACT_ENTRY = 0x00DCDD60
CHARGE_RESULT_ENTRY = 0x00DCDE00
ROOT_LITERAL = 0x00DCDFB0
FAST_NEUTRAL_LITERAL = 0x00DCDFB4
FAST_DIRECTION_LITERAL = 0x00DCDFB8
CHARGE_HOLD_LITERAL = 0x00DCDFBC
MASK_LITERAL = 0x00DCDFC0
SIGNATURE_ADDR = 0x00DCDFC4

GP_HOOK, GP_ORIGINAL, GP_RETURN = 0x00B56160, 0xE2800A0A, 0x00B56164
FAST_CONTACT_HOOK = 0x00B05538
FAST_CONTACT_ORIGINAL, FAST_CONTACT_RETURN = 0xE5C09371, 0x00B0553C
CHARGE_RESULT_HOOK = 0x00B05488
CHARGE_RESULT_ORIGINAL, CHARGE_RESULT_RETURN = 0xE92D5FF0, 0x00B0548C
PHIAL_SUBMITTER = 0x00CA92A8

FAST_NEUTRAL = 0x000B0400
FAST_DIRECTION = 0x001C0400
CHARGE_HOLD = 0x00340400
GP_MASK = 0x00002012
SIGNATURE = 0x31474344  # "DCG1"

RELEASE_NAME = "MH4G_JPN_v1.2_CB_Double_Charge_Slash_GP_v1_Azahar"
RELEASE_ROOT = PROJECT / "release" / RELEASE_NAME
MOD_RELATIVE = Path(f"load/mods/{TITLE_ID}/exefs/code.ips")
IPS_PATH = RELEASE_ROOT / MOD_RELATIVE
README_ZH = RELEASE_ROOT / "README_zh-CN.md"
README_TXT = RELEASE_ROOT / "README_zh-CN.txt"
README_EN = RELEASE_ROOT / "README_en.md"
MANIFEST = RELEASE_ROOT / "manifest.json"
SUMS = RELEASE_ROOT / "SHA256SUMS.txt"
ZIP_PATH = PROJECT / "release" / f"{RELEASE_NAME}.zip"
BUILD_ROOT = PROJECT / "reports" / "build_mh4g_v4_double_charge_slash_gp_v1"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def code_offset(address: int) -> int:
    offset = address - CODE_LOAD_BASE
    if not 0 <= offset <= 0xFFFFFF:
        raise ValueError(f"IPS offset out of range: 0x{address:08X}")
    return offset


def put(image: bytearray, address: int, word: int) -> None:
    struct.pack_into("<I", image, address - CAVE_BASE, word)


def get(image: bytes, address: int) -> int:
    return struct.unpack_from("<I", image, address - CAVE_BASE)[0]


def bl_word(address: int, target: int) -> int:
    return arm.branch_word(address, target) | 0x01000000


def make_cave() -> bytes:
    image = bytearray(CAVE_SIZE)
    words: dict[int, int] = {
        # Shared native B56160 mask-2 GP window for both fast-morph Actions
        # and the visible sword-charge hold Action.
        0x00DCDCE8: 0xE92D500D,
        0x00DCDCEC: 0xE10F3000,
        0x00DCDCF0: 0xE52D3004,
        0x00DCDCF4: arm.ldr_literal(2, 0x00DCDCF4, ROOT_LITERAL),
        0x00DCDCF8: 0xE5922000,
        0x00DCDCFC: 0xE1500002,
        0x00DCDD00: arm.branch_word(0x00DCDD00, 0x00DCDD4C, 0x1),
        0x00DCDD04: 0xE3510002,
        0x00DCDD08: arm.branch_word(0x00DCDD08, 0x00DCDD4C, 0x1),
        0x00DCDD0C: 0xE2822C11,
        0x00DCDD10: 0xE59220A8,
        0x00DCDD14: arm.ldr_literal(12, 0x00DCDD14, FAST_NEUTRAL_LITERAL),
        0x00DCDD18: 0xE152000C,
        0x00DCDD1C: arm.branch_word(0x00DCDD1C, 0x00DCDD34, 0x0),
        0x00DCDD20: arm.ldr_literal(12, 0x00DCDD20, FAST_DIRECTION_LITERAL),
        0x00DCDD24: 0xE152000C,
        0x00DCDD28: arm.branch_word(0x00DCDD28, 0x00DCDD34, 0x0),
        0x00DCDD2C: arm.ldr_literal(12, 0x00DCDD2C, CHARGE_HOLD_LITERAL),
        0x00DCDD30: 0xE152000C,
        0x00DCDD34: arm.branch_word(0x00DCDD34, 0x00DCDD4C, 0x1),
        0x00DCDD38: 0xE2803A0A,
        0x00DCDD3C: 0xE593329C,
        0x00DCDD40: 0xE593C0F0,
        0x00DCDD44: 0xE35C0001,
        0x00DCDD48: arm.ldr_literal(1, 0x00DCDD48, MASK_LITERAL, 0x0),
        0x00DCDD4C: 0xE49D3004,
        0x00DCDD50: 0xE128F003,
        0x00DCDD54: 0xE8BD500D,
        0x00DCDD58: GP_ORIGINAL,
        0x00DCDD5C: arm.branch_word(0x00DCDD5C, GP_RETURN),

        # Original v4 fast-morph successful-contact path. Red shield gates
        # state+489 bit 2, which the native result Action consumes normally.
        0x00DCDD60: 0xE92D500F,
        0x00DCDD64: 0xE10F3000,
        0x00DCDD68: 0xE52D3004,
        0x00DCDD6C: 0xE5901370,
        0x00DCDD70: arm.ldr_literal(2, 0x00DCDD70, FAST_NEUTRAL_LITERAL),
        0x00DCDD74: 0xE1510002,
        0x00DCDD78: arm.branch_word(0x00DCDD78, 0x00DCDD88, 0x0),
        0x00DCDD7C: arm.ldr_literal(2, 0x00DCDD7C, FAST_DIRECTION_LITERAL),
        0x00DCDD80: 0xE1510002,
        0x00DCDD84: arm.branch_word(0x00DCDD84, 0x00DCDDD0, 0x1),
        0x00DCDD88: 0xE3590005,
        0x00DCDD8C: arm.branch_word(0x00DCDD8C, 0x00DCDDD0, 0x1),
        0x00DCDD90: 0xE24A2003,
        0x00DCDD94: 0xE3520002,
        0x00DCDD98: arm.branch_word(0x00DCDD98, 0x00DCDDD0, 0x8),
        0x00DCDD9C: arm.ldr_literal(1, 0x00DCDD9C, ROOT_LITERAL),
        0x00DCDDA0: 0xE5911000,
        0x00DCDDA4: 0xE2812C0E,
        0x00DCDDA8: 0xE2822038,
        0x00DCDDAC: 0xE1500002,
        0x00DCDDB0: arm.branch_word(0x00DCDDB0, 0x00DCDDD0, 0x1),
        0x00DCDDB4: 0xE2811A0A,
        0x00DCDDB8: 0xE591129C,
        0x00DCDDBC: 0xE5913060,
        0x00DCDDC0: 0xE3530000,
        0x00DCDDC4: 0x15D12489,
        0x00DCDDC8: 0x13822002,
        0x00DCDDCC: 0x15C12489,
        0x00DCDDD0: FAST_CONTACT_ORIGINAL,
        0x00DCDDD4: 0xE49D3004,
        0x00DCDDD8: 0xE128F003,
        0x00DCDDDC: 0xE8BD500F,
        0x00DCDDE0: arm.branch_word(0x00DCDDE0, FAST_CONTACT_RETURN),

        # Sword-charge result gate from dynamically validated RC6. Directly
        # call the complete native phial-burst submitter under red shield;
        # small/medium recoil preserve hold, large recoil passes natively.
        0x00DCDE00: 0xE92D501F,
        0x00DCDE04: 0xE10F3000,
        0x00DCDE08: 0xE52D3004,
        0x00DCDE0C: arm.ldr_literal(3, 0x00DCDE0C, ROOT_LITERAL),
        0x00DCDE10: 0xE5933000,
        0x00DCDE14: 0xE1500003,
        0x00DCDE18: arm.branch_word(0x00DCDE18, 0x00DCDE78, 0x1),
        0x00DCDE1C: 0xE2833C11,
        0x00DCDE20: 0xE59330A8,
        0x00DCDE24: arm.ldr_literal(12, 0x00DCDE24, CHARGE_HOLD_LITERAL),
        0x00DCDE28: 0xE153000C,
        0x00DCDE2C: arm.branch_word(0x00DCDE2C, 0x00DCDE78, 0x1),
        0x00DCDE30: 0xE3510005,
        0x00DCDE34: arm.branch_word(0x00DCDE34, 0x00DCDE78, 0x1),
        0x00DCDE38: 0xE242C003,
        0x00DCDE3C: 0xE35C0002,
        0x00DCDE40: arm.branch_word(0x00DCDE40, 0x00DCDE78, 0x8),
        0x00DCDE44: 0xE2804A0A,
        0x00DCDE48: 0xE594429C,
        0x00DCDE4C: 0xE594C060,
        0x00DCDE50: 0xE35C0000,
        0x00DCDE54: arm.branch_word(0x00DCDE54, 0x00DCDE60, 0x0),
        0x00DCDE58: bl_word(0x00DCDE58, PHIAL_SUBMITTER),
        0x00DCDE5C: 0xE59D200C,
        0x00DCDE60: 0xE3520005,
        0x00DCDE64: arm.branch_word(0x00DCDE64, 0x00DCDE78, 0x0),
        0x00DCDE68: 0xE58D4004,
        0x00DCDE6C: 0xE49D3004,
        0x00DCDE70: 0xE128F003,
        0x00DCDE74: 0xE8BD901F,
        0x00DCDE78: 0xE49D3004,
        0x00DCDE7C: 0xE128F003,
        0x00DCDE80: 0xE8BD501F,
        0x00DCDE84: CHARGE_RESULT_ORIGINAL,
        0x00DCDE88: arm.branch_word(0x00DCDE88, CHARGE_RESULT_RETURN),

        ROOT_LITERAL: 0x0106C3F4,
        FAST_NEUTRAL_LITERAL: FAST_NEUTRAL,
        FAST_DIRECTION_LITERAL: FAST_DIRECTION,
        CHARGE_HOLD_LITERAL: CHARGE_HOLD,
        MASK_LITERAL: GP_MASK,
        SIGNATURE_ADDR: SIGNATURE,
    }
    for address, word in words.items():
        put(image, address, word)

    literal_checks = {
        0x00DCDCF4: ROOT_LITERAL,
        0x00DCDD14: FAST_NEUTRAL_LITERAL,
        0x00DCDD20: FAST_DIRECTION_LITERAL,
        0x00DCDD2C: CHARGE_HOLD_LITERAL,
        0x00DCDD48: MASK_LITERAL,
        0x00DCDD70: FAST_NEUTRAL_LITERAL,
        0x00DCDD7C: FAST_DIRECTION_LITERAL,
        0x00DCDD9C: ROOT_LITERAL,
        0x00DCDE0C: ROOT_LITERAL,
        0x00DCDE24: CHARGE_HOLD_LITERAL,
    }
    for address, expected in literal_checks.items():
        if arm.literal_target(address, get(image, address)) != expected:
            raise SystemExit(f"literal mismatch at {address:08X}")

    branch_checks = {
        0x00DCDD00: 0x00DCDD4C,
        0x00DCDD08: 0x00DCDD4C,
        0x00DCDD1C: 0x00DCDD34,
        0x00DCDD28: 0x00DCDD34,
        0x00DCDD34: 0x00DCDD4C,
        0x00DCDD5C: GP_RETURN,
        0x00DCDD78: 0x00DCDD88,
        0x00DCDD84: 0x00DCDDD0,
        0x00DCDD8C: 0x00DCDDD0,
        0x00DCDD98: 0x00DCDDD0,
        0x00DCDDB0: 0x00DCDDD0,
        0x00DCDDE0: FAST_CONTACT_RETURN,
        0x00DCDE18: 0x00DCDE78,
        0x00DCDE2C: 0x00DCDE78,
        0x00DCDE34: 0x00DCDE78,
        0x00DCDE40: 0x00DCDE78,
        0x00DCDE54: 0x00DCDE60,
        0x00DCDE58: PHIAL_SUBMITTER,
        0x00DCDE64: 0x00DCDE78,
        0x00DCDE88: CHARGE_RESULT_RETURN,
    }
    for address, expected in branch_checks.items():
        if arm.branch_target(address, get(image, address)) != expected:
            raise SystemExit(f"branch mismatch at {address:08X}")
    if not get(image, 0x00DCDE58) & 0x01000000:
        raise SystemExit("CA92A8 call lost link bit")
    if any(image[0x00DCDFC8 - CAVE_BASE :]):
        raise SystemExit("reserved DFC8..DFFF boundary is not zero")
    return bytes(image)


def deterministic_zip(files: list[tuple[Path, str]]) -> None:
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source, archive_name in files:
            info = zipfile.ZipInfo(archive_name, date_time=(2026, 8, 16, 0, 0, 0))
            info.create_system = 0
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes())


def readme_zh(ips_hash: str) -> str:
    return f"""# MH4G 盾斧双蓄力斩 GP v1

适用版本：{GAME_VERSION}  
Title ID：`{TITLE_ID}`  
`code.ips` SHA-256：`{ips_hash}`

本补丁合并以下两项原生时序功能：

- 快速变形斩 GP v4：中性与推动左摇杆两个分支均获得 GP；无红盾时无瓶爆，红盾时正常瓶爆，GP 后可派生大解。
- 剑模式蓄力斩 GP：在可见架盾蓄力阶段获得 GP；小后退和中后退不会打断蓄力，大后退仍按原生规则打断；红盾下成功 GP 会产生瓶爆，无红盾时不产生瓶爆。

本模组已经完整包含快速变形斩 GP v4，不需要也不能同时安装独立的快速变形斩 GP v4 模组。

实现使用共享的原生 GP 开窗 hook，并分别处理快速变形成功接触和蓄力斩防御结果。不替换动作身份，不包含 logger、计数器、逐帧常驻写入或研究文档。

## 已验证行为

- 快速变形斩中性／方向分支动画、GP、红盾瓶爆与大解派生正常；
- 蓄力斩无接触蓄力、主动释放与自动释放正常；
- 蓄力 GP 小／中后退继续蓄力，大后退正常打断；
- 无红盾三档均无瓶爆；红盾小／中／大后退均有瓶爆；
- 中后退和大后退样本均确认每次只有一次瓶爆；
- 普通防御和原生普通变形 GP 不在补丁过滤范围内。

多段怪物攻击尚未进行专项验证。

## 安装

1. 完全关闭 Azahar。
2. 把压缩包中的 `load` 文件夹合并到 Azahar 用户目录：`{GUIDE_EXAMPLE}`
3. 最终文件应位于：`load/mods/{TITLE_ID}/exefs/code.ips`
4. 重新启动游戏；不要读取跨越模组启用状态的即时存档。

如果已有其他 `code.ips`，必须先备份并合并，不能直接同时放置。不要同时启用快速变形 GP v4 单独版、旧版补丁、GDB 测试补丁或实验金手指。

## 恢复原版

完全关闭 Azahar，移走或重命名 `code.ips`，再重新启动游戏。
"""


def readme_txt(ips_hash: str) -> str:
    return f"""MH4G 盾斧双蓄力斩 GP v1

适用版本：{GAME_VERSION}
Title ID：{TITLE_ID}
code.ips SHA-256：{ips_hash}

本补丁合并快速变形斩 GP v4 与剑模式蓄力斩 GP。快速变形斩中性／方向分支均获得 GP，并按红盾状态产生瓶爆。剑模式蓄力过程中获得 GP；小／中后退继续蓄力，大后退正常打断；只有红盾下成功 GP 才产生瓶爆。

本模组已经完整包含快速变形斩 GP v4，不需要也不能同时安装独立的快速变形斩 GP v4 模组。

不替换动作身份，不包含 logger、计数器、逐帧常驻写入或研究文档。多段怪物攻击尚未专项验证。

安装：完全关闭 Azahar，把 load 文件夹合并到 Azahar 用户目录。最终文件位置为 load/mods/{TITLE_ID}/exefs/code.ips。不要同时启用单独版、旧版补丁、GDB 测试补丁或实验金手指。

恢复原版：完全关闭 Azahar，移走或重命名 code.ips，再重新启动游戏。
"""


def readme_en(ips_hash: str) -> str:
    return f"""# MH4G Charge Blade Double Charge Slash GP v1

Compatible version: {GAME_VERSION}  
Title ID: `{TITLE_ID}`  
`code.ips` SHA-256: `{ips_hash}`

This package combines Fast Morph GP v4 with a sword-mode charged-slash GP. Both neutral and Circle Pad fast-morph branches receive the native GP window. During the visible sword-charge hold, small and medium recoil preserve the charge while large recoil interrupts it normally. Successful GP contact produces a phial burst only while red shield is active.

This mod already includes the complete Fast Morph GP v4 feature. Do not install the standalone Fast Morph GP v4 mod at the same time.

The merged implementation shares one native GP-window hook and keeps separate successful-contact/result paths. It does not replace motion identity and contains no logger, counter, persistent per-frame writer, or research mechanism document.

Verified behavior includes normal fast-morph animation and AED follow-up, normal charged-slash hold/manual release/automatic release, continued charge after small or medium recoil, interruption after large recoil, no phial burst without red shield, and phial burst under red shield. Multi-hit monster attacks have not received dedicated validation.

## Installation

Close Azahar completely, merge the package's `load` folder into the Azahar user directory, and verify the final file is `load/mods/{TITLE_ID}/exefs/code.ips`. Do not load a save state created under a different mod state. Back up and merge any existing `code.ips`; do not enable the standalone v4 package, an older release, or a GDB test patch at the same time.

## Uninstallation

Close Azahar completely, remove or rename `code.ips`, and restart the game.
"""


def main() -> None:
    cave = make_cave()
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    cave_hash = sha256(cave)

    hooks = (
        (GP_HOOK, GP_ORIGINAL, arm.branch_word(GP_HOOK, GP_ENTRY), "shared native GP-window dispatcher"),
        (FAST_CONTACT_HOOK, FAST_CONTACT_ORIGINAL, arm.branch_word(FAST_CONTACT_HOOK, FAST_CONTACT_ENTRY), "fast-morph red-shield contact burst"),
        (CHARGE_RESULT_HOOK, CHARGE_RESULT_ORIGINAL, arm.branch_word(CHARGE_RESULT_HOOK, CHARGE_RESULT_ENTRY), "sword-charge recoil gate and direct burst"),
    )
    for address, _original, patched, _name in hooks:
        expected = {GP_HOOK: GP_ENTRY, FAST_CONTACT_HOOK: FAST_CONTACT_ENTRY, CHARGE_RESULT_HOOK: CHARGE_RESULT_ENTRY}[address]
        if arm.branch_target(address, patched) != expected:
            raise SystemExit(f"hook target mismatch at {address:08X}")

    records = [(code_offset(a), struct.pack("<I", p)) for a, _o, p, _n in hooks]
    records.append((code_offset(CAVE_BASE), cave))
    records.sort(key=lambda item: item[0])
    ips = encode_ips(records)
    if decode_ips(ips) != records:
        raise SystemExit("IPS round-trip mismatch")

    IPS_PATH.parent.mkdir(parents=True, exist_ok=True)
    IPS_PATH.write_bytes(ips)
    ips_hash = sha256(ips)
    README_ZH.write_text(readme_zh(ips_hash), encoding="utf-8", newline="\r\n")
    README_TXT.write_text(readme_txt(ips_hash), encoding="utf-8", newline="\r\n")
    README_EN.write_text(readme_en(ips_hash), encoding="utf-8", newline="\r\n")

    manifest = {
        "name": "MH4G JPN v1.2 CB Double Charge Slash GP v1",
        "package": RELEASE_NAME,
        "format": "Azahar ExeFS IPS",
        "title_id": TITLE_ID,
        "game_version": GAME_VERSION,
        "code_load_base": f"0x{CODE_LOAD_BASE:08X}",
        "architecture": "three-hook merged native fast-morph and sword-charge GP",
        "cave_address": f"0x{CAVE_BASE:08X}",
        "cave_size": CAVE_SIZE,
        "cave_sha256": cave_hash,
        "ips_sha256": ips_hash,
        "hooks": [{"name": n, "address": f"0x{a:08X}", "original": f"0x{o:08X}", "patched": f"0x{p:08X}"} for a, o, p, n in hooks],
        "records": [{"code_offset": f"0x{off:06X}", "runtime_address": f"0x{off + CODE_LOAD_BASE:08X}", "size": len(data), "sha256": sha256(data)} for off, data in records],
        "included_features": ["fast morph GP v4", "sword charge hold GP", "red-shield-gated phial burst", "small/medium recoil charge preservation", "native large recoil interruption"],
        "excluded": ["motion identity replacement", "runtime logger", "experimental cheat", "v4 GP core mechanism documents"],
        "known_limitations": ["multi-hit monster attacks not dedicatedly validated"],
        "runtime_validation": {
            "status": "PASS",
            "date": "2026-08-16",
            "coverage": [
                "neutral and directional fast morph without contact",
                "neutral and directional fast-morph GP with and without red shield",
                "fast-morph GP follow-ups to axe slam and AED",
                "sword-charge hold and release without contact",
                "sword-charge GP at small, medium, and large recoil with and without red shield",
                "small and medium recoil preserve charge",
                "large recoil interrupts charge",
                "phial burst occurs only with red shield",
            ],
        },
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")

    files = [
        (README_ZH, "README_zh-CN.md"),
        (README_TXT, "README_zh-CN.txt"),
        (README_EN, "README_en.md"),
        (MANIFEST, "manifest.json"),
        (IPS_PATH, MOD_RELATIVE.as_posix()),
    ]
    SUMS.write_text("\n".join(f"{sha256(path.read_bytes())}  {name}" for path, name in files) + "\n", encoding="ascii", newline="\r\n")
    files.insert(-1, (SUMS, "SHA256SUMS.txt"))
    deterministic_zip(files)
