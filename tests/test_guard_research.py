"""Offline checks for the historical GP opening and later source classifier.

The small ARM interpreter covers only the straight-line checks and branches
between the saved-context prologue and epilogue of the GP opening hook.
Synthetic registers and memory verify the predicate of the generated IPS.
These tests do not emulate native guard resolution, rendering or a real game.
"""

import itertools
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

from tools import gp, stage


ROOT = Path(__file__).resolve().parents[1]
FAST_ACTIONS = {0x000B0400, 0x001C0400}
CHARGE_ACTIONS = {0x00340400, 0x000A0400, 0x00350400, 0x00380400}
RELEASE_ACTIONS = {0x00220400, 0x00330400, 0x00360400}
NATIVE_ACTIONS = {
    0x00060400, 0x001B0400, 0x000D0400, 0x00120400, 0x00250400,
    0x00390400, 0x003A0400, 0x003D0400, 0x00400400, 0x004C0400,
}
ROOT_SLOTS = {"jpn": 0x0106C3F4, "usa": 0x081C7CD0, "eur": 0x081C8140}
PHIAL_SUBMITTERS = {"jpn": 0x00CA92A8, "usa": 0x00CC4350, "eur": 0x00CC43A0}


def arm_target(address, instruction):
    displacement = instruction & 0x00FFFFFF
    if displacement & 0x00800000:
        displacement -= 0x01000000
    return address + 8 + 4 * displacement


def immediate(instruction):
    value = instruction & 0xFF
    rotation = 2 * ((instruction >> 8) & 0xF)
    return ((value >> rotation) | (value << (32 - rotation))) & 0xFFFFFFFF


def replay_opening(reference, rows, local, action, requested, flags):
    """Run the original generated opening body on a minimal synthetic player.

    Unsupported instructions or references raise errors. The body uses r0
    for the actor and r1 for the requested mask. Its last instruction can
    conditionally replace r1. The interval excludes save/restore instructions.
    """
    cave = int(reference["cave"], 16)
    combined = reference["variant"] == "combined"
    first_hook = int(reference["hooks"][0]["address"], 16)
    branch = struct.unpack("<I", rows[first_hook])[0]
    entry = arm_target(first_hook, branch)
    if entry != cave:
        raise ValueError("Opening hook must enter its own cave at the beginning")

    player, state = 0x08010000, 0x08020000
    memory = {
        ROOT_SLOTS[reference["region"]]: player,
        player + 0x11A8: action,
        player + 0xA29C: state,
        state + 0xF0: flags,
    }

    def load(address):
        if cave <= address < cave + len(rows[cave]):
            return struct.unpack_from("<I", rows[cave], address - cave)[0]
        return memory[address]

    registers = [0] * 16
    registers[0] = player if local else player + 0x1000
    registers[1] = requested
    pc = entry + 0x0C
    end = entry + (0x64 if combined else 0x58)
    equal = None
    for _ in range(32):
        if pc == end:
            return registers[1]
        if not entry + 0x0C <= pc < end or pc % 4:
            raise ValueError(f"Opening body escaped its bounded interval: {pc:#x}")
        instruction = load(pc)
        condition = instruction >> 28
        registers[15] = pc + 8
        previous_pc, pc = pc, pc + 4
        if condition not in (0, 1, 14):
            raise ValueError(f"Unexpected ARM condition {condition}")
        if condition != 14:
            if equal is None:
                raise ValueError("Conditional path without a comparison")
            if equal != (condition == 0):
                continue
        source = (instruction >> 16) & 0xF
        dest = (instruction >> 12) & 0xF
        kind = instruction & 0x0FF00000
        if instruction & 0x0F000000 == 0x0A000000:
            pc = arm_target(previous_pc, instruction)
        elif kind == 0x05900000:  # LDR immediate, positive offset
            registers[dest] = load(registers[source] + (instruction & 0xFFF))
        elif kind == 0x02800000:  # ADD immediate
            registers[dest] = registers[source] + immediate(instruction)
        elif kind == 0x03500000:  # CMP immediate
            equal = registers[source] == immediate(instruction)
        elif kind == 0x01500000 and not instruction & 0xFF0:  # CMP register, unshifted
            equal = registers[source] == registers[instruction & 0xF]
        else:
            raise ValueError(f"Unhandled opening word {instruction:#010x} at {previous_pc:#x}")
    raise ValueError("Opening body exceeded step bound")


class HistoricalGuardResearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="gp-research-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.output = Path(cls.temp.name) / "archives"
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools/gp.py"), "--out", str(cls.output)],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        )
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        cls.references = json.loads(
            (ROOT / "weapons/charge-blade/shared/ips/references.json").read_text(encoding="utf-8")
        )
        cls.packages = []
        for reference in cls.references:
            with zipfile.ZipFile(cls.output / reference["filename"]) as archive:
                ips = archive.read(f"load/mods/{reference['title']}/exefs/code.ips")
            rows = gp.verify_ips(ips, reference)
            cls.packages.append((reference, rows))

    def test_opening_predicate_all_six_archives(self):
        cases = itertools.product(
            (True, False),
            sorted(FAST_ACTIONS | CHARGE_ACTIONS | RELEASE_ACTIONS | NATIVE_ACTIONS
                   | {0, 0x00030500, 0x00040500, 0x00050500, 0x00040600}),
            (0, 1, 2, 0x10, 0x2000, 0x2012),
            (0, 1, 3, 0x2013, 0x20000001),
        )
        cases = list(cases)
        self.assertEqual(len(self.packages), 6)
        for reference, rows in self.packages:
            admitted = FAST_ACTIONS | (
                {0x00340400} if reference["variant"] == "combined" else set()
            )
            for local, action, requested, flags in cases:
                expected = 0x2012 if (
                    local and action in admitted and requested == 2 and flags == 1
                ) else requested
                with self.subTest(region=reference["region"], variant=reference["variant"],
                                  local=local, action=hex(action), requested=requested, flags=flags):
                    self.assertEqual(
                        replay_opening(reference, rows, local, action, requested, flags), expected
                    )

    def test_separate_result_routes_and_regional_submitter(self):
        for reference, rows in self.packages:
            cave = int(reference["cave"], 16)
            combined = reference["variant"] == "combined"
            targets = []
            for hook in reference["hooks"]:
                address = int(hook["address"], 16)
                targets.append(arm_target(address, struct.unpack("<I", rows[address])[0]))
            expected = [cave, cave + (0x78 if combined else 0x6C)]
            if combined:
                expected.append(cave + 0x118)
            self.assertEqual(targets, expected)

            # Fast contact owns the conditional request-bit write. Charge
            # preserves its hold with a separate linked native burst call.
            offset = 0xDC if combined else 0xD0
            self.assertEqual(struct.unpack_from("<III", rows[cave], offset),
                             (0x15D12489, 0x13822002, 0x15C12489))
            if combined:
                call = struct.unpack_from("<I", rows[cave], 0x170)[0]
                self.assertEqual(call >> 24, 0xEB)
                self.assertEqual(arm_target(cave + 0x170, call),
                                 PHIAL_SUBMITTERS[reference["region"]])


class IntegratedGuardResearch(unittest.TestCase):
    def test_staged_family_includes_recovered_combos(self):
        sources = stage.Sources()
        expected = {host + "-" + region for host in ("qol", "modernized", "p7", "meadow", "feedback7", "r2v128")
                    for region in ("jpn", "usa", "eur")}
        self.assertEqual(set(sources.index["stages"]), expected)
        for label, profile in sources.index["stages"].items():
            key = profile["sources"]["source/gp_circular_policy.hpp"]
            text = sources.public(key).decode("utf-8")
            function = re.search(r"FamilyFor\(uint32_t action\) \{(.*?)\}", text, re.S)
            self.assertIsNotNone(function, label)
            body = re.sub(r"//[^\n]*", "", function.group(1))
            # Parse the exact three conditional groups of this pinned classifier,
            # without interpreting other C++ functions or presentation helpers.
            groups = re.findall(r"([\w\s|=]+)\?\s*(Fast|Charge|Enabled)\s*:", body)
            families = {
                family: {int(value, 16) for value in re.findall(r"action\s*==\s*(0x[0-9a-fA-F]+)", clause)}
                for clause, family in groups
            }
            with self.subTest(profile=label):
                self.assertEqual(families, {"Fast": FAST_ACTIONS,
                                            "Charge": CHARGE_ACTIONS,
                                            "Enabled": NATIVE_ACTIONS})
                self.assertTrue(RELEASE_ACTIONS.isdisjoint(families["Charge"]))
                self.assertEqual(families["Charge"] - {0x00340400},
                                 {0x000A0400, 0x00350400, 0x00380400})


if __name__ == "__main__":
    unittest.main()
