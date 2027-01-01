"""ARC v19 helpers extracted from the previous project for offline research."""
from struct import pack_into, unpack_from
from zlib import compress, decompress


def archive_members(data):
    if data[:6] != b"ARC\0\x13\0":
        raise ValueError("Expected a version 19 ARC")
    count, = unpack_from("<H", data, 6)
    end = 12 + count * 80
    members = {}
    for at in range(12, end, 80):
        name_raw, kind, packed, raw, start = unpack_from("<64sIIII", data, at)
        key = (name_raw.split(b"\0", 1)[0].decode("ascii"), kind)
        if key in members or start < end or packed == 0 or start + packed > len(data):
            raise ValueError(f"Invalid ARC member {key}")
        members[key] = (at, start, packed, raw)
        end = start + packed
    return members


def read_member(data, member):
    _, start, packed, raw = member
    result = decompress(data[start:start + packed])
    if len(result) != raw & 0xFFFFFF:
        raise ValueError("ARC expanded size differs from its directory")
    return result


def replace_members(data, updated):
    members = archive_members(data)
    assert updated.keys() <= members.keys()
    cursor = 12 + len(members) * 80
    result = bytearray(data[:cursor])
    for key, (at, start, packed, raw) in members.items():
        result.extend(data[cursor:start])
        cursor = start + packed
        pack_into("<I", result, at + 76, len(result))
        if key in updated:
            replacement = updated[key]
            replacement_stream = compress(replacement, 9)
            pack_into("<II", result, at + 68, len(replacement_stream), len(replacement) | (raw & 0xFF000000))
            result.extend(replacement_stream)
        else:
            result.extend(data[start:cursor])
    result.extend(data[cursor:])

    new_members = archive_members(result)
    assert tuple(new_members) == tuple(members)
    previous_end = new_previous_end = 12 + len(members) * 80
    for key, (_, start, packed, raw) in members.items():
        _, new_start, new_packed, new_raw = new_members[key]
        assert data[previous_end:start] == result[new_previous_end:new_start]
        previous_end, new_previous_end = start + packed, new_start + new_packed
        assert raw & 0xFF000000 == new_raw & 0xFF000000
        if key in updated:
            assert read_member(result, new_members[key]) == updated[key]
        else:
            assert new_raw == raw and new_packed == packed
            assert result[new_start:new_start + new_packed] == data[start:start + packed]

    assert data[previous_end:] == result[new_previous_end:]
    return bytes(result)
