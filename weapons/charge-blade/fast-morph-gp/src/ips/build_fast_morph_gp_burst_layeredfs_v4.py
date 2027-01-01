#!/usr/bin/env python3
"""Build the final native-timing MH4G v1.2 Fast Morph GP v4 release."""

from __future__ import annotations

import json
import struct
import zipfile
from pathlib import Path

from build_fast_morph_gp_burst_layeredfs_v3 import decode_ips, encode_ips, sha256


from gp_workspace import project_root, GUIDE_EXAMPLE

PROJECT = project_root()
TITLE_ID = "000400000011D700"
GAME_VERSION = "MH4G Japanese/localized v1.2"
CODE_LOAD_BASE = 0x00100000
CAVE_ADDRESS = 0x00DCDEF8
CAVE_SIZE = 264
CAVE_SHA256 = "AAA7112B2CD0ACF9573B812C99EEA51515F679CD96C09C3ED32991D294BB204D"
from build_mh4g_v4_native_fast_gp_phial_burst_rc3 import make_image
HOOKS = (
    (0x00B56160, 0xE2800A0A, 0xEA09DF64, "native GP-window mask augmentation"),
    (0x00B05538, 0xE5C09371, 0xEA0B2289, "red-shield-gated successful-contact phial burst"),
)

RELEASE_ROOT = PROJECT / "release" / "MH4G_CB_Fast_Morph_GP_v4"
MOD_RELATIVE = Path("load/mods/000400000011D700/exefs/code.ips")
IPS_PATH = RELEASE_ROOT / MOD_RELATIVE
README_ZH = RELEASE_ROOT / "README_zh-CN.md"
README_TXT = RELEASE_ROOT / "README_zh-CN.txt"
README_EN = RELEASE_ROOT / "README_en.md"
MANIFEST = RELEASE_ROOT / "manifest.json"
SUMS = RELEASE_ROOT / "SHA256SUMS.txt"
ZIP_PATH = PROJECT / "release" / "MH4G_JPN_v1.2_CB_Fast_Morph_GP_v4_Azahar.zip"


def code_offset(address: int) -> int:
    offset = address - CODE_LOAD_BASE
    if not 0 <= offset <= 0xFFFFFF:
        raise ValueError(f"IPS offset out of range: 0x{address:08X}")
    return offset


def branch_target(address: int, word: int) -> int:
    immediate = word & 0xFFFFFF
    if immediate & 0x800000:
        immediate -= 1 << 24
    return address + 8 + immediate * 4


def readme_zh(ips_hash: str) -> str:
    return f"""# MH4G 盾斧快速变形 GP v4 — 原生时序最终版

适用版本：{GAME_VERSION}  
Title ID：`{TITLE_ID}`  
`code.ips` SHA-256：`{ips_hash}`

## V4 最终实现

本版是完成实机验收的双 hook 原生时序实现，不再沿用 V3 的五 hook 动作身份覆盖架构：

- 保留原生快速变形动作身份与动画；
- 在 `B56160` 的原生 mask `2` 建立时刻，只对当前玩家的中性／方向快速变形补入 GP 位 `0x10/0x2000`；
- 在 `B05538` 的成功快速 GP 接触路径上，只有 `state+0x60` 红盾计时非零时才设置 `state+0x489 bit 2`；
- 无红盾快速 GP 不产生瓶爆，有红盾快速 GP 正常产生瓶爆；
- 不包含 logger、计数器、动作 ID 替换或逐帧常驻写入。

## 实机验收

- 中性与推动左摇杆两个快速变形分支动画正常；
- 两个分支均可成功 GP；
- 无红盾时两个分支均无瓶爆；
- 红盾时两个分支均有瓶爆；
- 两个分支 GP 后均可继续派生大解；
- 普通长按 R 防御、原生普通变形 GP、瓶爆与大解派生保持正常。

## 安装

1. 完全关闭 Azahar。
2. 把压缩包中的 `load` 文件夹合并到 Azahar 用户目录：`{GUIDE_EXAMPLE}`
3. 最终文件应位于：`load/mods/{TITLE_ID}/exefs/code.ips`
4. 重新启动游戏；不要读取跨越模组启用状态的即时存档。

如果已有其他 `code.ips`，必须先备份并合并，不能直接同时放置。不要同时启用旧版 code.ips、GDB 测试补丁或旧实验金手指。

## 恢复原版

完全关闭 Azahar，移走或重命名 `code.ips`，再重新启动游戏。
"""


def readme_txt(ips_hash: str) -> str:
    return f"""MH4G 盾斧快速变形 GP v4 — 原生时序最终版

适用版本：{GAME_VERSION}
Title ID：{TITLE_ID}
code.ips SHA-256：{ips_hash}

V4 使用两个原生时序 hook，不修改动作身份。中性与方向快速变形均具有 GP；无红盾时不产生瓶爆，红盾时正常产生瓶爆；动画和 GP 后大解派生均已通过实机测试。

安装：完全关闭 Azahar，把 load 文件夹合并到 Azahar 用户目录。最终文件位置为 load/mods/{TITLE_ID}/exefs/code.ips。不要读取跨越模组启用状态的即时存档，也不要同时启用旧版补丁、GDB 测试补丁或旧实验金手指。

恢复原版：完全关闭 Azahar，移走或重命名 code.ips，再重新启动游戏。
"""


def readme_en(ips_hash: str) -> str:
    return f"""# MH4G Charge Blade Fast Morph GP v4 — Native-Timing Final

Compatible version: {GAME_VERSION}  
Title ID: `{TITLE_ID}`  
`code.ips` SHA-256: `{ips_hash}`

This final v4 uses two native-timing hooks and does not replace the motion identity. `B56160` augments the native fast-morph GP window for both neutral and Circle Pad branches. The successful-contact hook enables `state+0x489 bit 2` only while the red-shield timer at `state+0x60` is nonzero.

Runtime verification passed for both branches: normal animation, successful GP, no phial burst without red shield, phial burst with red shield, and AED follow-up after GP. Normal defence and the original non-fast morph GP remain unaffected.

## Installation

Close Azahar completely, merge the package's `load` folder into the Azahar user directory, and verify the final file is `load/mods/{TITLE_ID}/exefs/code.ips`. Do not load a save state created under a different mod state. Back up and merge any existing `code.ips`; do not enable an old release or GDB test patch at the same time.

## Uninstallation

Close Azahar completely, remove or rename `code.ips`, and restart the game.
"""


def deterministic_zip(files: list[tuple[Path, str]]) -> None:
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source, archive_name in files:
            info = zipfile.ZipInfo(archive_name, date_time=(2026, 8, 16, 0, 0, 0))
            info.create_system = 0
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes())


def main() -> None:
    cave = make_image()
    if len(cave) != CAVE_SIZE or sha256(cave) != CAVE_SHA256:
        raise SystemExit("RC3 cave size/hash mismatch")
    if any(cave[0x100:]):
        raise SystemExit("RC3 DFF8/DFFC boundary is not zero")
    if struct.unpack_from("<I", cave, 0xC8)[0] != 0xE5913060:
        raise SystemExit("red-shield timer load missing")
    if struct.unpack_from("<I", cave, 0xCC)[0] != 0xE3530000:
        raise SystemExit("red-shield timer compare missing")

    for address, _original, patched, _name in HOOKS:
        expected = CAVE_ADDRESS if address == 0x00B56160 else 0x00DCDF64
        if branch_target(address, patched) != expected:
            raise SystemExit(f"hook target mismatch at 0x{address:08X}")

    records = [(code_offset(a), struct.pack("<I", p)) for a, _o, p, _n in HOOKS]
    records.append((code_offset(CAVE_ADDRESS), cave))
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
        "name": "MH4G CB Fast Morph GP v4 - Native-Timing Final",
        "format": "Azahar ExeFS IPS", "title_id": TITLE_ID, "game_version": GAME_VERSION,
        "code_load_base": f"0x{CODE_LOAD_BASE:08X}",
        "architecture": "two-hook native fast-action GP and red-shield-gated phial burst",
        "cave_address": f"0x{CAVE_ADDRESS:08X}", "cave_size": CAVE_SIZE,
        "cave_sha256": CAVE_SHA256, "ips_sha256": ips_hash,
        "hooks": [{"name": n, "address": f"0x{a:08X}", "original": f"0x{o:08X}", "patched": f"0x{p:08X}"} for a, o, p, n in HOOKS],
        "records": [{"code_offset": f"0x{off:06X}", "runtime_address": f"0x{off + CODE_LOAD_BASE:08X}", "size": len(data), "sha256": sha256(data)} for off, data in records],
        "excluded": ["v3 five-hook identity overlay", "motion identity replacement", "runtime logger", "experimental cheat"],
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")

    # Keep the detailed mechanism documents in the local research tree only.
    # Public Azahar packages contain user-facing installation material, the
    # manifest, checksums, and code.ips, but not the reverse-engineering notes.
    files = [(README_ZH, "README_zh-CN.md"), (README_TXT, "README_zh-CN.txt"), (README_EN, "README_en.md"), (MANIFEST, "manifest.json"), (IPS_PATH, MOD_RELATIVE.as_posix())]
    SUMS.write_text("\n".join(f"{sha256(p.read_bytes())}  {n}" for p, n in files) + "\n", encoding="ascii", newline="\r\n")
    files.insert(-1, (SUMS, "SHA256SUMS.txt"))
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    deterministic_zip(files)
