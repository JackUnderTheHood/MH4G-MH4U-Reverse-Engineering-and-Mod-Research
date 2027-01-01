#!/usr/bin/env python3
"""Build final MH4U EUR v1.1 native Fast Morph v4 and merged Double Charge v1 packages."""

from __future__ import annotations

import build_mh4g_v4_native_fast_gp_phial_burst_rc3 as arm
import build_mh4u_eur_v11_native_double_charge_slash_gp_v1_candidate as eur_merged
import build_mh4u_usa_v11_native_gp_release_candidates as base


base.TITLE_ID = "0004000000126100"
base.GAME_VERSION = "MH4U EUR v1.1"
base.RUNTIME_REGION_ZH = "欧版 v1.1"
base.RUNTIME_REGION_EN = "EUR v1.1"
base.ROOT_SLOT = 0x081C8140
base.GP_HOOK, base.GP_ORIGINAL, base.GP_RETURN = 0x00B6D490, 0xE2800A0A, 0x00B6D494
base.CONTACT_HOOK, base.CONTACT_ORIGINAL, base.CONTACT_RETURN = 0x00B1C7A0, 0xE5C09371, 0x00B1C7A4
base.CHARGE_HOOK, base.CHARGE_ORIGINAL = 0x00B1C6F0, 0xE92D5FF0
base.BUILD_ROOT = base.PROJECT / "reports" / "build_mh4u_eur_v11_native_gp_releases"


def main() -> None:
    base.BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    merged_cave = eur_merged.base.make_image()
    fast_cave = base.make_fast_cave()
    fast_hooks = (
        (base.GP_HOOK, base.GP_ORIGINAL, arm.branch_word(base.GP_HOOK, base.FAST_BASE), "native fast GP-window dispatcher"),
        (base.CONTACT_HOOK, base.CONTACT_ORIGINAL, arm.branch_word(base.CONTACT_HOOK, base.FAST_CONTACT_ENTRY), "red-shield-gated successful-contact burst"),
    )
    merged_hooks = (
        (base.GP_HOOK, base.GP_ORIGINAL, arm.branch_word(base.GP_HOOK, base.MERGED_BASE), "shared native GP-window dispatcher"),
        (base.CONTACT_HOOK, base.CONTACT_ORIGINAL, arm.branch_word(base.CONTACT_HOOK, base.MERGED_BASE + 0x78), "fast-morph red-shield contact burst"),
        (base.CHARGE_HOOK, base.CHARGE_ORIGINAL, arm.branch_word(base.CHARGE_HOOK, base.MERGED_BASE + 0x118), "sword-charge recoil gate and direct burst"),
    )
    for address, _old, patched, _name in fast_hooks + merged_hooks:
        if (patched & 0x0E000000) != 0x0A000000:
            raise SystemExit(f"invalid hook at {address:08X}")

    merged_ips, merged_zip = base.build_package(
        release_name="MH4U_EUR_v1.1_CB_Double_Charge_Slash_GP_v1_Azahar",
        display_name="MH4U EUR v1.1 Charge Blade Double Charge Slash GP v1",
        architecture="three-hook merged native fast-morph and sword-charge GP",
        cave_base=base.MERGED_BASE,
        cave=merged_cave,
        hooks=merged_hooks,
        merged=True,
    )
    fast_ips, fast_zip = base.build_package(
        release_name="MH4U_EUR_v1.1_CB_Fast_Morph_GP_v4_Azahar",
        display_name="MH4U EUR v1.1 Charge Blade Fast Morph GP v4",
        architecture="two-hook native fast-morph GP and red-shield-gated phial burst",
        cave_base=base.FAST_BASE,
        cave=fast_cave,
        hooks=fast_hooks,
        merged=False,
    )
