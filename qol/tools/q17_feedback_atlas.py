"""Generate the original JPN Q17 feedback sprite cells in a local ETC1A4 atlas.

Input must be the pre-feedback 512x512 quest atlas and ten referenced LYT
members extracted by the developer. Output is a separate raw texture member;
this helper does not distribute or repack the underlying game archive.
"""

from __future__ import annotations

import argparse
import hashlib
from math import exp, hypot, isfinite
from pathlib import Path
from struct import pack_into, unpack_from
from zlib import crc32


SIZE = 512
HEADER = 20
FORMAT = 0x0C  # ETC1A4
FRAME_ATLAS = b"lyt\\quest\\texture\\qst00_ID"
HUD_SIZES = (0x6C, 0x38, 0x28, 0x7C, 0x30, 0x88)
FRAME_NAMES = ("frame_grip", "frame_blade_slim", "frame_tip")
ORIGINAL_NAMES = (*(f"ui202_q17_{name}" for name in FRAME_NAMES),
                  *(f"ui202_q17_color_{i}" for i in range(7)),
                  "ui202_q17_mask", "ui202_q17_sheen")
FEEDBACK_NAMES = tuple(f"ui202_q17_fx_{suffix}" for suffix in ("rim", "fill", "ring", "star"))
ORIGINAL_KEYS = tuple(crc32(name.encode("ascii")) ^ 0xFFFFFFFF for name in ORIGINAL_NAMES)
KEYS = tuple(crc32(name.encode("ascii")) ^ 0xFFFFFFFF for name in FEEDBACK_NAMES)
CELLS = ((272, 400, 84, 16), (364, 400, 8, 8), (384, 400, 32, 32), (424, 400, 32, 32))


def word(data: bytes, offset: int) -> int:
    if not 0 <= offset <= len(data) - 4:
        raise ValueError("LYT word outside file")
    return unpack_from("<I", data, offset)[0]


def atlas_alpha(atlas: bytes, x: int, y: int) -> int:
    if not 0 <= x < SIZE or not 0 <= y < SIZE:
        raise ValueError("Atlas coordinate outside 512x512")
    tile = y // 8 * (SIZE // 8) + x // 8
    block = (y & 4) // 2 + (x & 4) // 4
    alpha, = unpack_from("<Q", atlas, HEADER + 64 * tile + 16 * block)
    return ((alpha >> (4 * ((x & 3) * 4 + (y & 3)))) & 15) * 17


def validate_layout(layout: bytes) -> None:
    if not layout.startswith(b"lyt\0"):
        raise ValueError("Unrecognized LYT header")
    directory = word(layout, 0x24)
    count = word(layout, 0x0C)
    if count == 0 or count > len(layout) // 8:
        raise ValueError("Invalid LYT texture-directory count")
    slots = [i for i in range(count)
             if layout.startswith(FRAME_ATLAS + b"\0", word(layout, directory + 8 * i + 4))]
    if len(slots) != 1:
        raise ValueError("Expected exactly one Q17 atlas binding in each LYT")
    slot = slots[0]
    cursor = word(layout, 0x28)
    while (kind := word(layout, cursor)) != 255:
        if kind >= len(HUD_SIZES) or cursor + HUD_SIZES[kind] > len(layout):
            raise ValueError("Unrecognized or truncated LYT node")
        if word(layout, cursor + 8) in KEYS:
            raise ValueError("Feedback node is already present")
        if kind == 0 and word(layout, cursor + 0x60) == slot:
            u, v, du, dv = (t * SIZE for t in unpack_from("<4f", layout, cursor + 0x30))
            if not all(isfinite(t) for t in (u, v, du, dv)) or du < 0 or dv < 0:
                raise ValueError("Invalid LYT sprite rectangle")
            for x, y, width, height in CELLS:
                if not (u + du <= x - 1 or u >= x + width + 1 or v + dv <= y - 1 or v >= y + height + 1):
                    raise ValueError("Native LYT sprite overlaps a reserved feedback cell")
        cursor += HUD_SIZES[kind]


def paint(atlas: bytes, layouts: list[bytes]) -> bytes:
    """Reproduce the authored four-cell generator, including one-pixel gutters."""
    if len(atlas) < HEADER + SIZE * SIZE or atlas[13] != FORMAT:
        raise ValueError("Expected a complete 512x512 ETC1A4 atlas")
    dimensions = word(atlas, 8)
    if ((dimensions >> 6) & 8191, dimensions >> 19) != (SIZE, SIZE):
        raise ValueError("Unexpected atlas dimensions")
    if len(set(KEYS + ORIGINAL_KEYS)) != 16 or len(layouts) != 10:
        raise ValueError("Expected 16 unique sprite keys and ten original atlas layouts")
    for layout in layouts:
        validate_layout(layout)

    def opacity(index, x, y):
        if index == 0:
            # Project the existing three blade sprites into one silhouette.
            sx = x if x < 16 else x - 36 if x >= 68 else 16 + int((x - 15.5) * 16 / 52)
            alpha = atlas_alpha(atlas, 400 + sx, 448 + y)
            return round(alpha / 17 * (0.18 if 16 <= x < 71 and 5 <= y < 10 else 0.86))
        if index == 1:
            return 15
        u, v = abs(x - 15.5), abs(y - 15.5)
        radius = hypot(u, v)
        if index == 2:
            return round(15 * exp(-((radius - 12) / 1.85) ** 2))
        rays = exp(-(min(u, v) / 1.5) ** 2) * max(0, 1 - radius / 16) ** 0.6
        return round(15 * min(1, rays + exp(-(radius / 4.4) ** 2)))

    result = bytearray(atlas)
    for index, (x, y, width, height) in enumerate(CELLS):
        if any(atlas_alpha(atlas, a, b) for a in range(x - 1, x + width + 1)
               for b in range(y - 1, y + height + 1)):
            raise ValueError("Feedback cell or transparent gutter is occupied")
        for top in range(0, height, 4):
            for left in range(0, width, 4):
                alpha = sum(opacity(index, left + dx, top + dy) << (4 * (dx * 4 + dy))
                            for dx in range(4) for dy in range(4))
                px, py = x + left, y + top
                block = (py & 4) // 2 + (px & 4) // 4
                offset = HEADER + 64 * (py // 8 * 64 + px // 8) + 16 * block
                pack_into("<QQ", result, offset, alpha, 0xFFFFFF0000000000)
        if not all(atlas_alpha(result, x + a, y + b) == 17 * opacity(index, a, b)
                   for a in range(width) for b in range(height)):
            raise ValueError("Generated cell alpha failed exact readback")
    return bytes(result)


def feedback_keys() -> str:
    return "constexpr u32 feedbackKeys[] = {" + ", ".join(f"0x{k:08x}" for k in KEYS) + "};\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", type=Path, required=True)
    parser.add_argument("--layout", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, help="New raw atlas path. Omit to verify only.")
    args = parser.parse_args()
    if len({path.resolve() for path in args.layout}) != 10:
        raise ValueError("Supply ten distinct original atlas LYT members")
    result = paint(args.atlas.read_bytes(), [path.read_bytes() for path in args.layout])
    if args.output:
        if args.output.resolve() in {args.atlas.resolve(), *(path.resolve() for path in args.layout)}:
            raise ValueError("Output cannot overwrite an input")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as output:
            output.write(result)
    print(hashlib.sha256(result).hexdigest())
    print(feedback_keys(), end="")


if __name__ == "__main__":
    main()
