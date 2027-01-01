#!/usr/bin/env python3
"""Build MH4U USA v1.1 native Fast Morph v4 and merged Double Charge v1 packages."""

from __future__ import annotations

import hashlib
import json
import struct
import zipfile
from pathlib import Path

from build_fast_morph_gp_burst_layeredfs_v3 import decode_ips, encode_ips
import build_mh4g_v4_native_fast_gp_phial_burst_rc3 as jp_fast
import build_mh4u_usa_v11_native_double_charge_slash_gp_v1_candidate as usa_merged


from gp_workspace import project_root

PROJECT = project_root()
TITLE_ID = "0004000000126300"
GAME_VERSION = "MH4U USA v1.1"
RUNTIME_REGION_ZH = "美版 v1.1"
RUNTIME_REGION_EN = "USA v1.1"
CODE_LOAD_BASE = 0x00100000
ROOT_SLOT = 0x081C7CD0
GP_HOOK, GP_ORIGINAL, GP_RETURN = 0x00B6D440, 0xE2800A0A, 0x00B6D444
CONTACT_HOOK, CONTACT_ORIGINAL, CONTACT_RETURN = 0x00B1C750, 0xE5C09371, 0x00B1C754
CHARGE_HOOK, CHARGE_ORIGINAL = 0x00B1C6A0, 0xE92D5FF0
FAST_BASE, FAST_END = 0x00DECEF8, 0x00DED000
FAST_CONTACT_ENTRY = FAST_BASE + 0x6C
MERGED_BASE, MERGED_END = 0x00DECCE8, 0x00DED000
BUILD_ROOT = PROJECT / "reports" / "build_mh4u_usa_v11_native_gp_releases"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def code_offset(address: int) -> int:
    offset = address - CODE_LOAD_BASE
    if not 0 <= offset <= 0xFFFFFF:
        raise ValueError(f"IPS offset out of range: {address:08X}")
    return offset


def get(data: bytes, base: int, address: int) -> int:
    return struct.unpack_from("<I", data, address - base)[0]


def put(data: bytearray, base: int, address: int, value: int) -> None:
    struct.pack_into("<I", data, address - base, value)


def make_fast_cave() -> bytes:
    old_base = jp_fast.BASE
    source = jp_fast.make_image()
    data = bytearray(source)
    put(data, FAST_BASE, FAST_BASE + 0xF0, ROOT_SLOT)
    put(data, FAST_BASE, FAST_BASE + 0x68, jp_fast.branch_word(FAST_BASE + 0x68, GP_RETURN))
    put(data, FAST_BASE, FAST_BASE + 0xEC, jp_fast.branch_word(FAST_BASE + 0xEC, CONTACT_RETURN))
    for offset in range(0, len(source), 4):
        word = struct.unpack_from("<I", source, offset)[0]
        if (word & 0x0E000000) != 0x0A000000:
            continue
        old_target = jp_fast.branch_target(old_base + offset, word)
        if old_base <= old_target < old_base + len(source):
            new_target = jp_fast.branch_target(FAST_BASE + offset, get(data, FAST_BASE, FAST_BASE + offset))
            if new_target != FAST_BASE + old_target - old_base:
                raise SystemExit(f"fast internal branch mismatch at +{offset:X}")
    if get(data, FAST_BASE, FAST_BASE + 0xF0) != ROOT_SLOT:
        raise SystemExit("fast root slot mismatch")
    if jp_fast.branch_target(FAST_BASE + 0x68, get(data, FAST_BASE, FAST_BASE + 0x68)) != GP_RETURN:
        raise SystemExit("fast GP return mismatch")
    if jp_fast.branch_target(FAST_BASE + 0xEC, get(data, FAST_BASE, FAST_BASE + 0xEC)) != CONTACT_RETURN:
        raise SystemExit("fast contact return mismatch")
    if any(data[0x100:]):
        raise SystemExit("fast reserved boundary is nonzero")
    return bytes(data)


def deterministic_zip(path: Path, files: list[tuple[Path, str]]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source, name in files:
            info = zipfile.ZipInfo(name, date_time=(2026, 8, 16, 0, 0, 0))
            info.create_system = 0
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes())


def build_package(*, release_name: str, display_name: str, architecture: str, cave_base: int,
                  cave: bytes, hooks: tuple[tuple[int, int, int, str], ...], merged: bool) -> tuple[str, str]:
    root = PROJECT / "release" / release_name
    mod_relative = Path(f"load/mods/{TITLE_ID}/exefs/code.ips")
    ips_path = root / mod_relative
    records = [(code_offset(a), struct.pack("<I", patched)) for a, _old, patched, _name in hooks]
    records.append((code_offset(cave_base), cave))
    records.sort(key=lambda item: item[0])
    ips = encode_ips(records)
    if decode_ips(ips) != records:
        raise SystemExit(f"{release_name}: IPS round trip mismatch")
    ips_path.parent.mkdir(parents=True, exist_ok=True)
    ips_path.write_bytes(ips)
    ips_hash = sha256(ips)

    if merged:
        zh_body = f"""本模组已经完整包含快速变形斩 GP v4，不需要也不能同时安装独立的快速变形斩 GP v4 模组。\n\n本补丁合并快速变形斩 GP v4 与剑模式蓄力斩 GP。快速变形斩中性／方向分支均获得原生 GP；无红盾无瓶爆，红盾下正常瓶爆，GP 后可派生大解或斧下砸。剑模式架盾蓄力期间获得 GP；小／中后退继续蓄力，大后退正常打断；只有红盾下成功 GP 才产生瓶爆。\n\n{RUNTIME_REGION_ZH} 已完成联合实机验证：所有目标动画只播放一次，主动／自动释放正常，普通防御与普通变形斩未受污染。多段怪物攻击尚未专项验证。"""
        en_body = f"""This mod already includes the complete Fast Morph GP v4 feature. Do not install the standalone Fast Morph GP v4 mod at the same time.\n\nThis package combines native-timing Fast Morph GP v4 with a sword-mode charged-slash GP. Small and medium recoil preserve the charge, while large recoil interrupts it normally. A successful GP produces a phial burst only with red shield. {RUNTIME_REGION_EN} joint runtime validation passed; multi-hit monster attacks have not received dedicated validation."""
        status = "PASS"
    else:
        # The USA guide predates the space added by the EUR port.
        spacer = "" if TITLE_ID == "0004000000126300" else " "
        zh_body = f"""本补丁只包含快速变形斩 GP v4。中性／方向两个分支均获得原生 GP；无红盾无瓶爆，红盾下正常瓶爆，GP 后可派生大解或斧下砸。不修改动作身份，不包含蓄力斩 GP。\n\n本两-hook 精简构建已在{spacer}{RUNTIME_REGION_ZH} 独立完成实机验收：两个分支动画均只播放一次，每次瓶爆只出现一次，普通按住防御保持正常。"""
        en_body = f"""This standalone package contains only native-timing Fast Morph GP v4 for both neutral and Circle Pad branches. It does not replace motion identity and does not include the sword-charge GP. This slim two-hook build passed independent {RUNTIME_REGION_EN} runtime validation: both animations play once, each phial burst occurs once, GP follow-ups work, and normal defence remains unaffected."""
        status = "PASS"

    install_zh = f"""\n\n## 安装\n\n完全关闭 Azahar，把压缩包中的 `load` 文件夹合并到 Azahar 用户目录。最终文件必须位于 `load/mods/{TITLE_ID}/exefs/code.ips`。不要同时启用其他 `code.ips`、旧补丁或 GDB 测试补丁。\n\n## 恢复原版\n\n完全关闭 Azahar，移走或重命名 `code.ips`，再重新启动游戏。\n"""
    install_en = f"""\n\n## Installation\n\nClose Azahar completely and merge the package's `load` folder into the Azahar user directory. The final path must be `load/mods/{TITLE_ID}/exefs/code.ips`. Do not enable another `code.ips`, an older patch, or a GDB test patch at the same time.\n\n## Uninstallation\n\nClose Azahar, remove or rename `code.ips`, and restart the game.\n"""
    readme_zh = root / "README_zh-CN.md"
    readme_txt = root / "README_zh-CN.txt"
    readme_en = root / "README_en.md"
    readme_zh.write_text(f"# {display_name}\n\n适用版本：{GAME_VERSION}  \nTitle ID：`{TITLE_ID}`  \n`code.ips` SHA-256：`{ips_hash}`\n\n{zh_body}{install_zh}", encoding="utf-8", newline="\r\n")
    readme_txt.write_text(f"{display_name}\n\n适用版本：{GAME_VERSION}\nTitle ID：{TITLE_ID}\ncode.ips SHA-256：{ips_hash}\n\n{zh_body.replace('`', '')}\n\n安装：完全关闭 Azahar，把 load 文件夹合并到 Azahar 用户目录。最终文件为 load/mods/{TITLE_ID}/exefs/code.ips。不要同时启用其他补丁。\n\n恢复原版：完全关闭 Azahar，移走或重命名 code.ips，再重新启动游戏。\n", encoding="utf-8", newline="\r\n")
    readme_en.write_text(f"# {display_name}\n\nCompatible version: {GAME_VERSION}  \nTitle ID: `{TITLE_ID}`  \n`code.ips` SHA-256: `{ips_hash}`\n\n{en_body}{install_en}", encoding="utf-8", newline="\r\n")

    manifest_path = root / "manifest.json"
    manifest = {
        "name": display_name, "package": release_name, "format": "Azahar ExeFS IPS",
        "title_id": TITLE_ID, "game_version": GAME_VERSION, "code_load_base": f"0x{CODE_LOAD_BASE:08X}",
        "architecture": architecture, "cave_address": f"0x{cave_base:08X}", "cave_size": len(cave),
        "cave_sha256": sha256(cave), "ips_sha256": ips_hash,
        "hooks": [{"name": n, "address": f"0x{a:08X}", "original": f"0x{o:08X}", "patched": f"0x{p:08X}"} for a, o, p, n in hooks],
        "records": [{"runtime_address": f"0x{off + CODE_LOAD_BASE:08X}", "size": len(data), "sha256": sha256(data)} for off, data in records],
        "excluded": ["motion identity replacement", "runtime logger", "experimental cheat", "v4 GP core mechanism documents"],
        "runtime_validation": {"status": status, "date": "2026-08-16"},
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")
    files = [(readme_zh, "README_zh-CN.md"), (readme_txt, "README_zh-CN.txt"), (readme_en, "README_en.md"), (manifest_path, "manifest.json"), (ips_path, mod_relative.as_posix())]
    sums = root / "SHA256SUMS.txt"
    sums.write_text("\n".join(f"{sha256(path.read_bytes())}  {name}" for path, name in files) + "\n", encoding="ascii", newline="\r\n")
    files.insert(-1, (sums, "SHA256SUMS.txt"))
    zip_path = PROJECT / "release" / f"{release_name}.zip"
    deterministic_zip(zip_path, files)

    names = [name for _path, name in files]
    if any("MECHANISM" in name.upper() for name in names) or len(names) != 6:
        raise SystemExit(f"{release_name}: unexpected ZIP contents")
    with zipfile.ZipFile(zip_path, "r") as archive:
        if archive.namelist() != names:
            raise SystemExit(f"{release_name}: ZIP entry order/content mismatch")
        sums_map = {}
        for line in archive.read("SHA256SUMS.txt").decode("ascii").splitlines():
            digest, name = line.split("  ", 1)
            sums_map[name] = digest
        for name in names:
            if name == "SHA256SUMS.txt":
                continue
            if sha256(archive.read(name)) != sums_map.get(name):
                raise SystemExit(f"{release_name}: internal checksum mismatch for {name}")
    if readme_txt.read_bytes().decode("utf-8").startswith("#") or "```" in readme_txt.read_text(encoding="utf-8"):
        raise SystemExit(f"{release_name}: TXT contains Markdown residue")
    return ips_hash, sha256(zip_path.read_bytes())


def main() -> None:
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    merged_cave = usa_merged.make_image()
    fast_cave = make_fast_cave()
    fast_hooks = (
        (GP_HOOK, GP_ORIGINAL, jp_fast.branch_word(GP_HOOK, FAST_BASE), "native fast GP-window dispatcher"),
        (CONTACT_HOOK, CONTACT_ORIGINAL, jp_fast.branch_word(CONTACT_HOOK, FAST_CONTACT_ENTRY), "red-shield-gated successful-contact burst"),
    )
    merged_hooks = (
        (GP_HOOK, GP_ORIGINAL, jp_fast.branch_word(GP_HOOK, MERGED_BASE), "shared native GP-window dispatcher"),
        (CONTACT_HOOK, CONTACT_ORIGINAL, jp_fast.branch_word(CONTACT_HOOK, MERGED_BASE + 0x78), "fast-morph red-shield contact burst"),
        (CHARGE_HOOK, CHARGE_ORIGINAL, jp_fast.branch_word(CHARGE_HOOK, MERGED_BASE + 0x118), "sword-charge recoil gate and direct burst"),
    )
    for address, _old, patched, _name in fast_hooks + merged_hooks:
        if (patched & 0x0E000000) != 0x0A000000:
            raise SystemExit(f"invalid hook at {address:08X}")

    merged_ips, merged_zip = build_package(
        release_name="MH4U_USA_v1.1_CB_Double_Charge_Slash_GP_v1_Azahar",
        display_name="MH4U USA v1.1 Charge Blade Double Charge Slash GP v1",
        architecture="three-hook merged native fast-morph and sword-charge GP",
        cave_base=MERGED_BASE, cave=merged_cave, hooks=merged_hooks, merged=True,
    )
    fast_ips, fast_zip = build_package(
        release_name="MH4U_USA_v1.1_CB_Fast_Morph_GP_v4_Azahar",
        display_name="MH4U USA v1.1 Charge Blade Fast Morph GP v4",
        architecture="two-hook native fast-morph GP and red-shield-gated phial burst",
        cave_base=FAST_BASE, cave=fast_cave, hooks=fast_hooks, merged=False,
    )
