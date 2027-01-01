#!/usr/bin/env python3
"""Relocate the verified native-mechanism merged cave to MH4U EUR v1.1."""

from __future__ import annotations

from pathlib import Path

import build_mh4g_v4_native_fast_gp_phial_burst_rc3 as arm
import build_mh4u_usa_v11_native_double_charge_slash_gp_v1_candidate as base



base.GP_HOOK, base.GP_ORIGINAL, base.GP_RETURN = 0x00B6D490, 0xE2800A0A, 0x00B6D494
base.FAST_HOOK, base.FAST_ORIGINAL, base.FAST_RETURN = 0x00B1C7A0, 0xE5C09371, 0x00B1C7A4
base.CHARGE_HOOK, base.CHARGE_ORIGINAL, base.CHARGE_RETURN = 0x00B1C6F0, 0xE92D5FF0, 0x00B1C6F4
base.PHIAL_SUBMITTER = 0x00CC43A0
base.PLAYER_ROOT_SLOT = 0x081C8140
base.SIGNATURE = 0x31474345  # "ECG1"
