"""Read-only reference for the QoL feature-switch record and upgrade rules."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import struct


MAGIC = 0x314C4F51
WORD_MASK = 0xFFFFFFFF
SLOT = struct.Struct("<5I")
NEW_DAMAGE = 1 << 22
OLD_P7_DAMAGE = 1 << 18
LEGACY_DAMAGE = 1 << 15
SHARED_BITS = LEGACY_DAMAGE - 1
TARGET_CYCLE = 1 << 23
ALIASES = ((1 << 4) | (1 << 13), (1 << 6) | (1 << 7))


def checksum(data: bytes) -> int:
    result = 2166136261
    for byte in data:
        result = ((result ^ byte) * 16777619) & WORD_MASK
    return result


@dataclass(frozen=True)
class Record:
    revision: int
    known: int
    enabled: int

    def encode(self) -> bytes:
        """Serialize a synthetic/reference record for offline tests."""
        if self.enabled & ~self.known:
            raise ValueError("Enabled mask must be a subset of the known mask")
        prefix = struct.pack("<4I", MAGIC, self.revision, self.known, self.enabled)
        return prefix + struct.pack("<I", checksum(prefix))


def decode(data: bytes) -> Record | None:
    if len(data) != SLOT.size:
        return None
    magic, revision, known, enabled, check = SLOT.unpack(data)
    if magic != MAGIC or enabled & ~known or checksum(data[:16]) != check:
        return None
    return Record(revision, known, enabled)


def is_newer(candidate: int, previous: int) -> bool:
    # The game uses a signed 32-bit difference to compare wrapping revisions.
    return 0 < ((candidate - previous) & WORD_MASK) < 0x80000000


def latest(data: bytes) -> tuple[int, Record] | None:
    selected = None
    for index in range(2):
        record = decode(data[index * SLOT.size:(index + 1) * SLOT.size])
        if record is not None and (selected is None or is_newer(record.revision, selected[1].revision)):
            selected = index, record
    return selected


def profile(name: str) -> dict:
    table = json.loads(Path(__file__).with_name("switches.json").read_text(encoding="utf-8"))
    if name not in table["profiles"]:
        host, _, region = name.rpartition("-")
        name = table["stage_profiles"].get(host, {}).get(region)
        if not name:
            raise ValueError("Choose a version or a regional stage listed in switches.json")
    return table["profiles"][name]


def migrate(record: Record | None, profile_name: str, legacy: Record | None = None) -> Record:
    """Apply the known-version settings migration to a copy of the record.

    A caller selecting a Modernized/Valor profile accepts the recorded P7
    mask heuristic. Identical masks from unrelated versions are ambiguous.
    """
    rule = profile(profile_name)
    count = rule["known_count"]
    default_bits = (1 << count) - 1
    current = record or Record(0, 0, 0)
    known, on = current.known, current.enabled

    if rule.get("p7_migration"):
        if known == (1 << 19) - 1:
            damage_on = bool(on & OLD_P7_DAMAGE)
            on = (on & ~OLD_P7_DAMAGE) | (NEW_DAMAGE if damage_on else 0)
            known = (known & ~OLD_P7_DAMAGE) | NEW_DAMAGE

    if legacy is not None and (rule.get("p7_migration") or "legacy_damage_bit" in rule):
        damage = NEW_DAMAGE if rule.get("p7_migration") else 1 << rule["legacy_damage_bit"]
        missing = (SHARED_BITS | damage) & ~known
        available = (legacy.known & SHARED_BITS) | (damage if legacy.known & LEGACY_DAMAGE else 0)
        legacy_on = (legacy.enabled & SHARED_BITS) | (damage if legacy.enabled & LEGACY_DAMAGE else 0)
        imported = missing & available
        known |= imported
        on |= legacy_on & imported

    if rule.get("target_cycle_pair_migration") and known & 0x3FFFFFFF == 0x00FFFFFF:
        known &= ~TARGET_CYCLE

    on |= default_bits & ~known
    known |= default_bits
    for pair in ALIASES:
        if on & pair != pair:
            on &= ~pair
    return Record(current.revision, known, on)


def preview_style(record: Record, name: str) -> str | None:
    """Interpret the v1.2.8 style separately from the migrated switch masks."""
    pair = profile(name).get("style_bits")
    if not pair:
        return None
    valor, hybrid = (1 << bit for bit in pair)
    both = valor | hybrid
    if record.known & both != both:
        return "ordinary"
    return {valor: "valor", hybrid: "hybrid"}.get(record.enabled & both, "ordinary")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="An explicit offline copy of the switch file")
    parser.add_argument("--profile", help="Optionally preview an upgrade without writing it")
    parser.add_argument("--legacy", type=Path, help="Optional offline legacy v1.1.4 record")
    args = parser.parse_args()
    selected = latest(args.record.read_bytes())
    if selected is None:
        print("No complete valid switch record")
        return
    slot, record = selected
    result = {"slot": slot, "revision": record.revision, "known": hex(record.known), "enabled": hex(record.enabled)}
    if args.profile:
        legacy_selected = latest(args.legacy.read_bytes()) if args.legacy else None
        try:
            preview = migrate(record, args.profile, legacy_selected[1] if legacy_selected else None)
        except ValueError as error:
            parser.error(str(error))
        result["migration_preview"] = {"profile": args.profile, "known": hex(preview.known), "enabled": hex(preview.enabled)}
        style = preview_style(record, args.profile)
        if style is not None:
            result["migration_preview"]["style"] = style
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
