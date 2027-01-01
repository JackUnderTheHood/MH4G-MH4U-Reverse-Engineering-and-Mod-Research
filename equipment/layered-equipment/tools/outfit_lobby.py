"""Add the v1.2.8 appearance row and two backgrounds to a private R2 lobby."""
from __future__ import annotations

import struct

import layout


def require(ok, message):
    if not ok:
        raise ValueError(message)


def extend_row(original):
    """Clone fields, move the old label and replace the nine-entry table once."""
    start, table = struct.unpack_from("<II", original, 40)
    require(48 <= start <= table and table + 36 == len(original), "Unexpected ui406 trailer")
    additions = [
        ("ui406_looks", "ui406_m_00_06", "ui406_art_label", "ui406_mozi00", 0.0),
        ("ui406_more0", "ui406_list00_20", "ui406_art_bg1", "ui406_mozi_shita00", -36.0),
        ("ui406_more1", "ui406_list00_21", "ui406_art_bg1", "ui406_mozi_shita00", -36.0),
    ]
    output = bytearray(layout.clone_layout(original, additions, " " * 20))
    rows, _ = layout.layout_rows(output)
    by_name = {name: offset for name, _, offset in rows if name}
    y = by_name["ui406_art_label"] + 0x34
    require(struct.unpack_from("<f", output, y)[0] == -20, "Unexpected donor row position")
    struct.pack_into("<f", output, y, -38)
    for name, *_ in additions:
        require(layout.word(output, by_name[name]+8) == layout.name_key(name), "Bad added label")
    # clone_layout appends a replacement table. Only the appended strings and the
    # new table move when the original trailer is removed.
    pointers = [40, 44]
    for _, kind, offset in rows:
        pointers.append(offset + 12)
        if kind == 3:
            pointers.append(offset + 20)
    for p in pointers:
        value = layout.word(output, p)
        require(value < start or value >= len(original), "Pointer into the retired trailer")
        if value >= len(original):
            struct.pack_into("<I", output, p, value - (len(original)-start))
    del output[start:len(original)]
    require(len(output) < 65536 and struct.unpack_from("<7I", output, 8) == (9, 1, 77, 122, 0, 41, 0),
            "Wrong ui406 shape")
    checked, _ = layout.layout_rows(output)
    require([r[:2] for r in checked] == [r[:2] for r in rows], "The row order changed")
    return bytes(output)


ART_TITLES = {
    "ja": "\u72e9\u6280", "zh": "\u72e9\u730e\u6280\u80fd",
    "eng": "Hunter Arts", "fre": "Arts de chasse", "ger": "Jagdkünste",
    "ita": "Arti di caccia", "spa": "Artes de caza",
}


def add_arts(original, language):
    """Rebuild the R2 donor lobbies from the earlier Modernized files."""
    require(language in ART_TITLES, "Unrecognized language")
    require(struct.unpack_from("<7I", original, 8) == (9, 1, 67, 118, 0, 31, 0),
            "Expected the Modernized appearance menu")
    east = language in ("ja", "zh")
    anchor = "ui406_restyle_label_" + (language if east else "west")
    donor = "ui406_list00_21"
    additions = [
        ("ui406_art_label", "ui406_m_00_06", "ui406_m_00_06", "ui406_mozi00", 0.0),
        ("ui406_art_bg0", "ui406_list00_20", donor, "ui406_mozi_shita00", -18.0),
        ("ui406_art_bg1", donor, donor, "ui406_mozi_shita00", -18.0),
    ]
    for line in range(8):
        text = " " * (20 if east else 32)
        box = (text, 51.0, 52.0 - 18.0 * line, 112.0, 11.0, 0xFFFFFFFF)
        additions.append((f"ui406_art_line{line}", "ui406_m_04_00",
                          anchor, "ui406_subwaku03", 0.0, box))
    result = layout.clone_layout(original, additions, ART_TITLES[language])
    require(len(result) < 65536 and struct.unpack_from("<7I", result, 8)
            == (9, 1, 76, 120, 0, 40, 0), "Unexpected Hunter Arts menu")
    return result


def arts(archive, language):
    return rewrite(archive, lambda data: add_arts(data, language))


def upgrade(archive):
    return rewrite(archive, extend_row)


def rewrite(archive, transform):
    before = layout.archive_members(archive)
    matches = [k for k in before if k[0].endswith(layout.ROW_LAYOUT) and k[1] == layout.LAYOUT_TYPE]
    require(len(matches) == 1, "Expected one ui406 layout")
    chosen, = matches
    row = transform(layout.read_member(archive, before[chosen]))
    result = layout.replace_members(archive, {chosen: row})
    after = layout.archive_members(result)
    require(list(before) == list(after), "Lobby member directory changed")
    for k in before:
        expected = row if k == chosen else layout.read_member(archive, before[k])
        require(layout.read_member(result, after[k]) == expected, "Unexpected lobby edit")
    return result
