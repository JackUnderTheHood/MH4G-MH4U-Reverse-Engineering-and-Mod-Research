"""Recover P7 mesh and crop inputs from one earlier private digit atlas."""
from __future__ import annotations

import argparse
from pathlib import Path
from struct import pack
import sys
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))
from stage import digest, outside, read_json, require

MASK_BYTES = 1024 * 1024 // 2
TOTAL = MASK_BYTES + 4 * 64 * 64
CELL_WIDTH, CELL_HEIGHT = 72, 128
COLUMNS = 14
P7 = "outputs/mh4g_jpn_p7_release/guest/source/native123/atlas.bin"


def pins():
    rows = read_json(ROOT / "catalog/local-inputs.json")
    return {Path(v["name"]).name: k for k, v in rows.items() if v["owner"] == "damage-display"}


def tile_origin(tile):
    require(0 <= tile < 100, "Unknown digit tile")
    return tile % COLUMNS * CELL_WIDTH, tile // COLUMNS * CELL_HEIGHT


def alpha(data, x, y):
    """Read one A4 pixel in 8 by 8 tiles with interleaved low x and y bits."""
    require(0 <= x < 1024 and 0 <= y < 1024, "Outside the digit plane")
    cell = (y // 8 * 128 + x // 8) * 64
    i = cell + (x & 1) + 2 * (y & 1) + 2 * (x & 2) + 4 * (y & 2) + 4 * (x & 4) + 8 * (y & 4)
    return (data[i // 2] >> (4 * (i & 1))) & 15


def rectangle(points, width, height):
    """One transparent pixel of padding on each edge, clipped at cell bounds."""
    require(points, "Empty digit outline")
    x, y = zip(*points)
    return max(min(x) - 1, 0), max(min(y) - 1, 0), min(max(x) + 2, width), min(max(y) + 2, height)


def measure(data, index):
    x, y = tile_origin(index * 2)
    ink, compact = [], []
    for top in range(0, CELL_HEIGHT, 2):
        for left in range(0, CELL_WIDTH, 2):
            total = 0
            for dy in (0, 1):
                for dx in (0, 1):
                    a = alpha(data, x + left + dx, y + top + dy)
                    if a:
                        ink.append((left + dx, top + dy))
                        total += a
            # This threshold reproduces all 50 compact records in the private
            # release. It is an empirical recipe for these masks only.
            if total >= 3:
                compact.append((left // 2, top // 2))
    return (rectangle(ink, CELL_WIDTH, CELL_HEIGHT),
            rectangle(compact, CELL_WIDTH // 2, CELL_HEIGHT // 2))


def mesh(rects):
    require(len(rects) == 50, "Expected five weights of ten digits")
    result = bytearray()
    for tile in range(101):
        if tile == 100:
            rect = 0, 0, 1024, 1024
        else:
            x, y = tile_origin(tile)
            a, b, c, d = rects[tile // 2]
            require(0 <= a < c <= CELL_WIDTH and 0 <= b < d <= CELL_HEIGHT, "Bad crop")
            rect = x + a, y + b, x + c, y + d
        for vertical in range(2):
            for horizontal in range(2):
                u = rect[horizontal * 2] / 1024
                v = 1 - rect[vertical * 2 + 1] / 1024
                result.extend(pack("<4f", vertical, horizontal, u, v))
    return bytes(result)


def header(sets):
    banks = []
    for rects in sets:
        rows = []
        for i in range(0, 50, 10):
            words = (int.from_bytes(bytes(r), "little") for r in rects[i:i + 10])
            rows.append("{" + ",".join(f"0x{v:08x}u" for v in words) + "}")
        banks.append("{" + ",\n".join(rows) + "}")
    return ("static constexpr uint32_t DigitCrop[2][5][10] = {\n" + ",\n".join(banks) + "\n};\n").encode()


def generate(atlas):
    expected = pins()
    require(len(atlas) == TOTAL and digest(atlas) == expected["atlas.bin"],
            "Wrong revision of the private P7 atlas")
    full, compact = zip(*(measure(atlas, i) for i in range(50)))
    outputs = {"atlas.bin": atlas, "mesh.bin": mesh(full), "glyph_bounds.inc": header((full, compact))}
    require({k: digest(v) for k, v in outputs.items()} == expected,
            "Generated bounds or vertices do not match the private release")
    return {expected[name]: value for name, value in outputs.items()}


def recover(archive):
    """Read the atlas only. Do not read the old mesh, crop data or any executable."""
    with ZipFile(archive) as z:
        info, = [i for i in z.infolist() if i.filename == P7]
        require(info.file_size == TOTAL, "Unexpected P7 atlas size")
        return z.read(info)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    how = parser.add_mutually_exclusive_group(required=True)
    how.add_argument("--atlas", type=Path)
    how.add_argument("--p7-zip", type=Path, help="Private P7 merge source ZIP")
    parser.add_argument("--out", type=Path, help="Optional new private input folder")
    args = parser.parse_args()
    items = generate(recover(args.p7_zip) if args.p7_zip else args.atlas.read_bytes())
    if args.out:
        path = outside(args.out)
        path.mkdir(parents=True)
        for key, body in items.items():
            with (path / key).open("xb") as file:
                file.write(body)
    print("Verified the private atlas, rebuilt 100 crop records and 101 quads.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, BadZipFile) as exc:
        sys.exit(f"glyph_inputs: {exc}")
