"""Rebuild hardware-corrected standalone Life v6 without a release IPS input."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

import arm_program as arm


CODE_LOAD_BASE = 0x00100000
PROTECTED_BOUNDARY = 0x009009FC
PROFILES = Path(__file__).with_name("inputs.json")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked_input(path: Path, expected: str, label: str) -> bytes:
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"{label} does not match the required SHA-256")
    return data


def read_word(data: bytes, base: int, address: int) -> int:
    offset = address - base
    if offset < 0 or offset % 4 or offset + 4 > len(data):
        raise ValueError(f"Word outside image: {address:#010x}")
    return struct.unpack_from("<I", data, offset)[0]


def load_profile(region: str) -> dict:
    with PROFILES.open(encoding="utf-8") as source:
        profile = json.load(source)[region]
    for key, value in profile.items():
        if isinstance(value, str) and value.startswith("0x"):
            profile[key] = int(value, 16)
    profile["gp_hooks"] = {int(k, 16): int(v, 16) for k, v in profile["gp_hooks"].items()}
    return profile


def to_memory(records: list[tuple[int, bytes]]) -> dict[int, int]:
    memory = {}
    for address, payload in records:
        for i, byte in enumerate(payload):
            if address + i in memory:
                raise ValueError(f"Overlapping patch record at {address + i:#010x}")
            memory[address + i] = byte
    return memory


def make_ips(memory: dict[int, int]) -> bytes:
    """Canonical ascending, contiguous, non-RLE IPS records."""
    addresses = sorted(memory)
    if not addresses:
        raise ValueError("Empty patch")
    records = []
    start = previous = addresses[0]
    data = bytearray([memory[start]])
    for address in addresses[1:]:
        if address == previous + 1 and len(data) < 0xFFFF:
            data.append(memory[address])
        else:
            records.append((start, bytes(data)))
            start = address
            data = bytearray([memory[address]])
        previous = address
    records.append((start, bytes(data)))

    output = bytearray(b"PATCH")
    for runtime_address, payload in records:
        offset = runtime_address - CODE_LOAD_BASE
        if not 0 <= offset <= 0xFFFFFF or offset == int.from_bytes(b"EOF", "big"):
            raise ValueError(f"Invalid IPS offset: {offset:#x}")
        output += offset.to_bytes(3, "big")
        output += len(payload).to_bytes(2, "big")
        output += payload
    output += b"EOF"
    return bytes(output)


def parse_ips(data: bytes) -> dict[int, int]:
    if not data.startswith(b"PATCH"):
        raise ValueError("IPS header missing")
    cursor = 5
    records = []
    while data[cursor:cursor + 3] != b"EOF":
        if cursor + 5 > len(data):
            raise ValueError("Truncated IPS header")
        offset = int.from_bytes(data[cursor:cursor + 3], "big")
        size = int.from_bytes(data[cursor + 3:cursor + 5], "big")
        cursor += 5
        if size == 0 or cursor + size > len(data):
            raise ValueError("RLE or truncated IPS payload")
        records.append((CODE_LOAD_BASE + offset, data[cursor:cursor + size]))
        cursor += size
    if data[cursor:] != b"EOF":
        raise ValueError("Unexpected data after IPS EOF")
    return to_memory(records)


def build_payload(region: str, native_image: bytes, gp_base: bytes, selector_fix: bool = False) -> bytes:
    profile = load_profile(region)
    if selector_fix and region != "jpn":
        raise ValueError("Only the JPN v6.1 selector-fix candidate was authored and verified")
    image_hash = digest(native_image)
    targets = json.loads((PROFILES.parents[3] / "catalog/targets.json").read_text(encoding="utf-8"))
    if image_hash == targets[region]["code_sha256"]:
        native_base = CODE_LOAD_BASE
    elif image_hash == profile["native_image_sha256"]:
        native_base = profile["native_image_base"]
    else:
        raise ValueError("Native image SHA-256 mismatch")
    if digest(gp_base) != profile["gp_base_sha256"] or len(gp_base) != profile["gp_base_size"]:
        raise ValueError("GP-only cave identity mismatch")

    cave_base = profile["cave_base"]
    shift = cave_base - arm.CAVE_BASE
    if read_word(gp_base, cave_base, arm.ROOT_LITERAL + shift) != profile["gp_root"]:
        raise ValueError("GP root literal mismatch")
    preimages = {
        profile["native_update_hook"]: profile["native_update_word"],
        profile["life_entry"]: 0xE1100001,
        profile["life_apply_call"]: profile["life_apply_word"],
        profile["recovery_literal"]: 0x41A00000,
        profile["cooldown_literal"]: 0x44870000,
    }
    for address, expected in preimages.items():
        if read_word(native_image, native_base, address) != expected:
            raise ValueError(f"Native preimage mismatch at {address:#010x}")

    words = arm.life_words(profile["timer_storage"], selector_fix)
    if region != "jpn":
        # Regional calls and native branch islands have distinct update offsets.
        # Internal cave-relative branches and PC-relative literal loads survive.
        relocations = {
            0x00DCDDE8: profile["life_entry"] + 0x08,
            0x00DCDDF4: profile["life_rng"] + 0xAC,
            0x00DCDE94: profile["native_update_helper"],
            0x00DCDEC0: profile["native_update_helper"],
            0x00DCDF04: profile["body_appearance_helper"],
            0x00DCDFA4: profile["body_appearance_helper"],
            0x00DCDFE8: profile["life_rng"] + 0x14,
            0x00DCDFF0: profile["life_rng"] + 0x28,
            0x00DCDFF8: profile["life_entry"] + 0x08,
            0x00DCDFFC: profile["life_rng"] + 0xAC,
        }
        for address, target in relocations.items():
            original = words[address]
            words[address] = arm.branch(address + shift, target,
                                        link=bool(original & (1 << 24)), cond=original >> 28)
            if arm.branch_target(address + shift, words[address]) != target:
                raise ValueError("Relocated ARM branch failed round trip")
        words[arm.TYPE3_LITERAL] = profile["type3_vtable"]

    # Preserve the entire GP-only snapshot, including zero-filled unused gaps.
    cave = bytearray(gp_base)
    for old_address, word in words.items():
        address = old_address + shift
        if read_word(gp_base, cave_base, address) != 0:
            raise ValueError(f"Life would replace an occupied GP word: {address:#010x}")
        struct.pack_into("<I", cave, address - cave_base, word)

    patches = arm.native_patches(cave_base=cave_base,
        update_hook=profile["native_update_hook"], life_entry=profile["life_entry"],
        life_rng=profile["life_rng"], formula=profile["life_formula"],
        apply_call=profile["life_apply_call"], recovery_literal=profile["recovery_literal"],
        cooldown_literal=profile["cooldown_literal"])
    if set(patches) & set(profile["gp_hooks"]):
        raise ValueError("Overlapping Life and GP hook owners")
    patches.update(profile["gp_hooks"])
    records = [(cave_base, bytes(cave))]
    records.extend((address, struct.pack("<I", word)) for address, word in patches.items())
    memory = to_memory(records)

    timer = profile["timer_storage"]
    if not (timer % 4 == 0 and timer not in memory and timer >= cave_base + len(cave)):
        raise ValueError("Mutable timer must remain outside the executable cave")
    if PROTECTED_BOUNDARY in memory:
        raise ValueError("Protected monster-restraint boundary was patched")
    if read_word(cave, cave_base, arm.TIMER_POINTER + shift) != timer:
        raise ValueError("Timer pointer does not name the pinned RW storage")
    if read_word(cave, cave_base, arm.TIMER + shift) != 0:
        raise ValueError("Obsolete executable timer cell should remain zero")

    ips = make_ips(memory)
    if parse_ips(ips) != memory:
        raise ValueError("IPS round trip differs")
    expected = profile["selector_fix_ips_sha256" if selector_fix else "release_ips_sha256"]
    if digest(ips) != expected:
        raise ValueError(f"Recompiled IPS does not match accepted identity: {digest(ips)}")
    return ips


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", choices=("jpn", "usa", "eur"), required=True)
    parser.add_argument("--native-image", required=True, type=Path)
    parser.add_argument("--gp-base", required=True, type=Path)
    parser.add_argument("--selector-fix", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()

    profile = load_profile(args.region)
    native_image = args.native_image.read_bytes()
    gp_base = checked_input(args.gp_base, profile["gp_base_sha256"], "GP-only cave")
    ips = build_payload(args.region, native_image, gp_base, args.selector_fix)
    if args.output:
        if args.output.resolve() in (args.native_image.resolve(), args.gp_base.resolve()):
            raise ValueError("Output cannot overwrite a private input")
        if args.output.exists():
            if args.output.read_bytes() != ips:
                raise ValueError("Output exists with different content")
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("xb") as output:
                output.write(ips)
    print(f"Life {args.region.upper()} {'v6.1 selector candidate' if args.selector_fix else 'v6'}: {len(ips)} bytes, SHA-256 {digest(ips)}")


if __name__ == "__main__":
    main()
