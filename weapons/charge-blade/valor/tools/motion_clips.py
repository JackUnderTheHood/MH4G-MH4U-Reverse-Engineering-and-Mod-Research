"""Original ED III LMT clip relocation, adapted to local byte inputs only.

Caller supplies private source and target animation banks. The routines validate and
copy reachable data, including quaternion basis addresses for codecs 11 and 12.
"""
import struct
from hashlib import sha256

PLAYER_LMT = r"player\mot\w14\w14"


def u32(blob, offset):
    return struct.unpack_from("<I", blob, offset)[0]


def digest(data):
    return sha256(data).hexdigest()


SLOTS = {0xc0: 0xc0, 0xbe: 0xbe, 0x87: 0xdf, 0xbd: 0xbd}
LMT_KEY = (PLAYER_LMT, "76820D81")


def clip_info(blob, slot):
    assert blob[:6] == b"LMT\0\x43\0"
    count, = struct.unpack_from("<H", blob, 6)
    if slot >= count:
        return None
    header = u32(blob, 8 + slot * 4)
    if not header:
        return None
    track, tracks, positions = struct.unpack_from("<III", blob, header)
    root = u32(blob, header + 0x34)
    return header, track, tracks, positions, root


def clip_layout(blob, slot, *, track_count=21):
    header, track, tracks, positions, root = clip_info(blob, slot)
    assert u32(blob, header + 0x30) == 0x00800000 and tracks == track_count
    # The last descriptor of a compact part bank can end after 56 bytes plus four bytes of padding.
    assert header + 0x38 <= track < track + tracks * 0x24 <= root
    assert root + 4 * 0x48 <= len(blob)
    pointers = []
    for i in range(tracks):
        row = track + i * 0x24
        kind, size = blob[row], u32(blob, row + 8)
        assert kind in (1, 2, 3, 4, 5, 6, 7, 11, 12)
        for field, extent in [(row + 12, size), (row + 32, 32)]:
            address = u32(blob, field)
            if field == row + 32 and kind not in (4, 5, 7, 11, 12):
                assert address == 0
                continue
            if address:
                assert track + tracks * 0x24 <= address <= root - extent
                pointers.append(field)
            elif field == row + 12:
                assert size == 0
    groups = []
    end = root + 4 * 0x48
    for i in range(4):
        group = root + i * 0x48
        count, events = struct.unpack_from("<II", blob, group + 0x40)
        assert events == end and 0 < count and events + count * 8 <= len(blob)
        end = events + count * 8
        pointers.append(group + 0x44)
        groups.append({"nonzero_ids": [v for v in struct.unpack_from("<32H", blob, group) if v],
                       "mask_ticks": list(struct.iter_unpack("<II", blob[events:end]))})
        assert sum(ticks for _, ticks in groups[-1]["mask_ticks"]) == positions
    return header, track, root, end, pointers, groups


def copy_clips(source, original, slots=SLOTS, *, track_count=21):
    patched = bytearray(original)
    count, = struct.unpack_from("<H", original, 6)
    first = min(x for x in struct.unpack_from(f"<{count}I", original, 8) if x)
    new_count = max(count, max(slots.values()) + 1)
    assert len(set(slots.values())) == len(slots) and new_count <= 256
    assert 8 + new_count * 4 <= first and not any(original[8 + count * 4:8 + new_count * 4])
    struct.pack_into("<H", patched, 6, new_count)
    copied = []
    for src, dst in slots.items():
        assert clip_info(original, dst) is None
        head, start, root, end, fields, groups = clip_layout(source, src, track_count=track_count)
        patched.extend(bytes(-len(patched) % 16))
        dest_head = len(patched)
        header_copy = source[head:min(head + 0x40, start)].ljust(0x40, b"\0")
        patched.extend(header_copy)
        patched.extend(bytes((start - len(patched)) % 16))
        offset = len(patched) - start
        patched.extend(source[start:end])
        struct.pack_into("<I", patched, 8 + dst * 4, dest_head)
        struct.pack_into("<I", patched, dest_head, start + offset)
        struct.pack_into("<I", patched, dest_head + 0x34, root + offset)
        for field in fields:
            struct.pack_into("<I", patched, field + offset, u32(source, field) + offset)

        # Compare all reachable bytes after normalizing the file-relative addresses.
        result_head, lo, _, hi, result_fields, result_groups = clip_layout(patched, dst, track_count=track_count)
        normalized = bytearray(patched[lo:hi])
        for field in result_fields:
            struct.pack_into("<I", normalized, field - lo, u32(patched, field) - offset)
        normalized_head = bytearray(patched[result_head:result_head + 0x40])
        struct.pack_into("<I", normalized_head, 0, start)
        struct.pack_into("<I", normalized_head, 0x34, root)
        assert normalized == source[start:end] and normalized_head == header_copy
        assert groups == result_groups
        copied.append({"source_motion": hex(0x500 + src), "target_motion": hex(0x500 + dst),
                       "tracks": track_count, "positions": u32(source, head + 8), "event_groups": groups,
                       "normalized_sha256": digest(normalized_head + normalized)})
    stock = bytearray(patched[:len(original)])
    stock[6:8] = original[6:8]
    for dst in slots.values():
        stock[8 + 4 * dst:12 + 4 * dst] = original[8 + 4 * dst:12 + 4 * dst]
    assert stock == original
    return bytes(patched), copied


