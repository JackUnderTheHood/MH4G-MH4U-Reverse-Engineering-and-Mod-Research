"""Regroup the shared Art HUD and repair the Slide start effect in private quest ARCs."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "equipment/layered-equipment/tools"))
from layout import archive_members, layout_rows, read_member, word

START = (r"effect\efl\qe\valor_slide_start_dust", 0x6D5AE854)
DONOR = (r"effect\efl\qe\qe007\qe007_003", 0x6D5AE854)
BEFORE = "23df31c9deea79a3f2e1003d6bf5324ac8d37a4c6a18daffcc5f699f62388c42"
AFTER = "35075ec3f1984dec54d90fef211be3d499211c93731b2d71fbac681dfe679528"
PIN = "a81088c4d3613c7b715a5073567104c9e6a3fbe8573b324a42070d7afd77deed"
NODES = ("art_panel", "art_frame", "art_evasion", "art_readiness", "art_fill", "art_other",
         "art_second", "art_direction", "saw_plate", "saw_name", "saw_key", "saw_fill")


def need(value, error):
    if not value:
        raise ValueError(error)


def reorder(data):
    """Move the 12 authored children from the Charge Blade group to the health group."""
    rows, _ = layout_rows(data)
    groups = {name: at for name, kind, at in rows if kind == 2}
    health, axe = groups["ui202_tairyoku"], groups["ui202_guard_axe"]
    after = health + word(data, health + 16)
    end = axe + word(data, axe + 16)
    size = len(NODES) * 108
    begin = end - size
    need(health < after <= axe < begin < end < len(data)
         and word(data, after) == word(data, end) == 2, "Unexpected HUD group extents")
    matched = [(name, kind, pos) for name, kind, pos in rows if begin <= pos < end]
    need(matched == [("ui202_" + name, 0, begin + 108 * i) for i, name in enumerate(NODES)],
         "Unexpected common Art nodes")
    result = bytearray(data)
    pack_into("<I", result, health + 16, after - health + size)
    pack_into("<I", result, axe + 16, begin - axe)
    result[after:end] = result[begin:end] + result[after:begin]
    new, _ = layout_rows(result)
    need(len(new) == len(rows) and result[after:after + size] == data[begin:end]
         and result[end:] == data[end:], "HUD reorder failed")
    return bytes(result)


def repair(data, donor):
    """The old Slide copy retained one root and three group references to the donor offsets."""
    need(sha256(data).hexdigest() == BEFORE, "Unexpected Slide effect revision")
    rows, groups = unpack_from("<HH", data, 16)
    old, count = unpack_from("<HH", donor, 16)
    need((rows, groups, old, count) == (7, 3, 5, 3), "Unexpected effect counts")
    bias = 16 * rows + 4 * groups
    need(data[48 + bias:128 + bias] == donor[48:128], "Wrong embedded donor")
    result = bytearray(data)
    refs = [(44, 44, 16)] + [(48 + rows * 16 + 4 * i, 48 + old * 16 + 4 * i, 112)
                            for i in range(groups)]
    for to, original, extent in refs:
        local = word(donor, original)
        start = 48 + local
        need(local == word(data, to) and local % 4 == 0 and start + extent <= len(donor)
             and data[start + bias:start + bias + extent] == donor[start:start + extent],
             "Wrong relative target in Slide effect")
        pack_into("<I", result, to, local + bias)
    need(sha256(result).hexdigest() == AFTER, "Different repaired effect")
    return bytes(result)


def deflate(raw, program, work):
    """Recover the original size-matched stream using an external 7-Zip executable."""
    need(sha256(raw).hexdigest() == AFTER, "Check the repaired effect first")
    with TemporaryDirectory(prefix="dust-", dir=work) as folder:
        temp = Path(folder)
        (temp / "effect.efl").write_bytes(raw)
        cmd = [str(program.resolve(strict=True)), "a", "-tzip", "-mm=Deflate", "-mx=9",
               "-mfb=258", "-mpass=1", "stream.zip", "effect.efl"]
        subprocess.run(cmd, check=True, cwd=temp, stdout=subprocess.PIPE)
        path = temp / "stream.zip"
        with ZipFile(path) as archive:
            info, = archive.infolist()
            need(info.compress_type == ZIP_DEFLATED and archive.read(info) == raw, "Wrong 7-Zip method")
        blob = path.read_bytes()
        offset = info.header_offset + 30 + sum(unpack_from("<HH", blob, info.header_offset + 26))
        stream = blob[offset:offset + info.compress_size]
    return checked_stream(raw, b"\x78\xda" + stream + pack(">I", zlib.adler32(raw)))


def checked_stream(raw, stream):
    need(sha256(stream).hexdigest() == PIN and len(stream) == 1054 and zlib.decompress(stream) == raw,
         "Different Slide stream. Check the 7-Zip build and compression settings")
    return stream


def revised(archive):
    members = archive_members(archive)
    return repair(read_member(archive, members[START]), read_member(archive, members[DONOR]))


def build(archive, stream):
    entries = archive_members(archive)
    effect = revised(archive)
    checked_stream(effect, stream)
    hud, = [k for k in entries if k[1] == 0x15302EF4 and k[0].endswith(r"lyt\quest\ui202")]
    layout = reorder(read_member(archive, entries[hud]))
    table = bytearray(archive[:12 + len(entries) * 80])
    body = bytearray()
    for key, (row, pos, size, flags) in entries.items():
        need(flags >> 24 == 32, "Unexpected ARC flags")
        value = archive[pos:pos + size]
        if key == hud:
            value = zlib.compress(layout, 9)
            need(flags & 0xFFFFFF == len(layout), "Changed HUD length")
            pack_into("<I", table, row + 68, len(value))
        if key == START:
            need(size == len(stream), "Changed dust stream length")
            value = stream
        pack_into("<I", table, row + 76, len(table) + len(body))
        body.extend(value)
    result = bytes(table + body)
    after = archive_members(result)
    need(list(after) == list(entries), "Changed quest directory order")
    need(read_member(result, after[hud]) == layout and read_member(result, after[START]) == effect,
         "Unexpected edits after repacking")
    return result
