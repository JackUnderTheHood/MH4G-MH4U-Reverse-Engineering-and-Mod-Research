"""Extend the Item Box layouts using native text and equipment sprite records."""

from collections import Counter
from hashlib import sha256
from struct import pack_into, unpack_from
from zlib import compress, crc32, decompressobj, error as ZlibError

LAYOUT_TYPE = 0x15302EF4
RECORD_SIZES = (0x6C, 0x38, 0x28, 0x7C, 0x30, 0x88)
LABELS = {"ja": "防具の重ね着", "zh": "幻化防具"}
WEAPON_LABELS = {"ja": "武器の重ね着", "zh": "幻化武器"}
EDIT_LABELS = {"ja": "ハンター再編集", "zh": "重新编辑角色"}
ROW_LAYOUT = r"lyt\lobby\ui406"
PAGE_LAYOUT = r"lyt\lobby\ui400"
ROW_NODES = {loc: ("ui406_transmog_left", "ui406_transmog_right", f"ui406_transmog_label_{loc}",
                   "ui406_style_left", "ui406_style_right", f"ui406_style_label_{loc}",
                   "ui406_restyle_left", "ui406_restyle_right", f"ui406_restyle_label_{loc}")
             for loc in LABELS}
FRAME_NODES = ("ui406_waku05_00", "ui406_waku05_01", "ui406_naka05")
PAGE_NODE = "ui400_transmog_title"
CATALOG_ROWS = 6
CATALOG_COLUMNS = 5
CATALOG_PANEL = "ui400_tm_panel"
# Shift only the left edge and the title decoration. The three wide fills
# extend to the unchanged right edge. All stock geometry is restored on Back.
CATALOG_FRAME = ("ui400_waku00_00", "ui400_waku00_01", "ui400_waku00_21",
                 "ui400_shita01_00", "ui400_shita01_01", "ui400_shita01_02")
CATALOG_FILLS = ("ui400_naka00", "ui400_waku00_20", "ui400_ita00")
PANEL_EXTENSION = 200
NAME_CAPACITY = 40
ARMOR_NAME_WIDTH = 228
WEAPON_NAME_WIDTH = 336
CATALOG_FAMILY = "ui400_tm_family"
CATALOG_CONFIRM = "ui400_tm_confirm"
CATALOG_RARITY = "ui400_tm_rarity"
CATALOG_TABS = tuple(f"ui400_tm_tab{i}" for i in range(4))
CATALOG_HEADERS = tuple(f"ui400_tm_col{i}" for i in range(CATALOG_COLUMNS))
CATALOG_NAMES = tuple(f"ui400_tm_name{i}" for i in range(CATALOG_ROWS))
CATALOG_CELLS = tuple(tuple(f"ui400_tm_slot{row}_{col}" for col in range(CATALOG_COLUMNS))
                      for row in range(CATALOG_ROWS))
CATALOG_ICONS = tuple(tuple(f"ui400_tm_icon{row}_{col}" for col in range(CATALOG_COLUMNS))
                      for row in range(CATALOG_ROWS))
CATALOG_CURSOR = ("ui400_tm_focus", "ui400_tm_outline")
CATALOG_EQUIPPED = tuple(f"ui400_tm_applied{i}" for i in range(CATALOG_COLUMNS))
GRID_DONORS = ("ui400_list00", "ui400_cursor00", "ui400_cursor01", "ui400_icon_s00", "ui400_E_iconG")
GRID_X = tuple(62.0 + 28.0 * i for i in range(CATALOG_COLUMNS))
GRID_Y = tuple(35.0 - 20.0 * i for i in range(CATALOG_ROWS))
CATALOG_STATUS = "ui400_tm_status"
CATALOG_GUIDE = {"ja": "ui400_tm_help_ja", "zh": "ui400_tm_help_zh"}
CATALOG_NODES = (CATALOG_PANEL, CATALOG_FAMILY, CATALOG_CONFIRM, CATALOG_RARITY, *CATALOG_TABS, *CATALOG_HEADERS, *CATALOG_NAMES,
                 *(cell for row in CATALOG_CELLS for cell in row), *(icon for row in CATALOG_ICONS for icon in row),
                 *CATALOG_CURSOR, *CATALOG_EQUIPPED, CATALOG_STATUS)


def digest(data):
    return sha256(data).hexdigest()


def word(data, at):
    return unpack_from("<I", data, at)[0]


def name_key(name):
    return crc32(name.encode("ascii")) ^ 0xFFFFFFFF


def archive_members(data):
    if len(data) < 12 or data[:6] != b"ARC\0\x13\0":
        raise ValueError("Expected a version 19 ARC")
    count, = unpack_from("<H", data, 6)
    end = 12 + count * 80
    if end > len(data):
        raise ValueError("Truncated ARC directory")
    members = {}
    for at in range(12, end, 80):
        name_raw, kind, packed, raw, start = unpack_from("<64sIIII", data, at)
        key = (name_raw.split(b"\0", 1)[0].decode("ascii"), kind)
        if not key[0] or key in members or start < end or packed == 0 or start + packed > len(data):
            raise ValueError(f"Invalid ARC member {key}")
        members[key] = (at, start, packed, raw)
        end = start + packed
    return members


def read_member(data, member):
    _, start, packed, raw = member
    expected = raw & 0xFFFFFF
    if start < 0 or packed <= 0 or start + packed > len(data):
        raise ValueError("ARC member is outside the archive")
    inflater = decompressobj()
    try:
        result = inflater.decompress(data[start:start + packed], expected + 1)
    except ZlibError as exc:
        raise ValueError("Invalid ARC compression stream") from exc
    # Keep support for stock streams whose packed size includes alignment
    # bytes after the zlib end marker.
    if len(result) != expected or not inflater.eof or inflater.unconsumed_tail:
        raise ValueError("ARC expanded size differs from its directory")
    return result


def layout_rows(data):
    if len(data) < 0x30 or data[:4] != b"lyt\0" or word(data, 4) != 0x70C:
        raise ValueError("Expected a JPN v7.12 LYT")
    at = word(data, 0x28)
    if not 0x30 <= at < len(data):
        raise ValueError("Invalid LYT record table")
    rows = []
    while True:
        if at + 4 > len(data):
            raise ValueError("Truncated LYT record table")
        kind = word(data, at)
        if kind == 0xFF:
            break
        if kind >= len(RECORD_SIZES):
            raise ValueError(f"Unsupported LYT record kind {kind}")
        if at + RECORD_SIZES[kind] > len(data):
            raise ValueError("Truncated LYT record")
        pointer = word(data, at + 0xC)
        if pointer and pointer >= len(data):
            raise ValueError("Invalid LYT name pointer")
        name = data[pointer:data.index(0, pointer)].decode("ascii") if pointer else ""
        if name and word(data, at + 8) != name_key(name):
            raise ValueError(f"Incorrect LYT name key for {name}")
        rows.append((name, kind, at))
        at += RECORD_SIZES[kind]
    return rows, at


def clone_layout(data, additions, label, *, row_text=None):
    rows, end = layout_rows(data)
    rows_by_name = {name: (kind, at) for name, kind, at in rows}
    groups = [at for _, kind, at in rows if kind == 2]
    inserted = {}
    counts = Counter()
    result = bytearray(data)

    for name, donor, after, group_name, delta_y, *configure in additions:
        if name in rows_by_name:
            raise ValueError(f"Layout already contains {name}")
        kind, donor_at = rows_by_name[donor]
        group_kind, group_at = rows_by_name[group_name]
        group_end = next((at for at in groups if at > group_at), end)
        anchor_at = rows_by_name[after][1]
        if group_kind != 2 or not group_at < anchor_at < group_end:
            raise ValueError(f"{donor} and {after} must be inside {group_name}")
        grid = donor in GRID_DONORS
        if grid:
            # The stock cell and icon arrays have unnamed children. Copy the
            # first sprite of the identified transform within this same LYT.
            assert group_name == "ui400_boxwaku00" and kind == 1
            tint = word(data, donor_at + 0x28)
            donor_at += RECORD_SIZES[1]
            kind = word(data, donor_at)
            assert kind == 0 and word(data, donor_at + 4) == 2
        elif not group_at < donor_at <= anchor_at:
            raise ValueError(f"Invalid layout donor {donor}")

        size = RECORD_SIZES[kind]
        clone = bytearray(data[donor_at:donor_at + size])
        pack_into("<II", clone, 8, name_key(name), len(result))
        result.extend(name.encode("ascii") + b"\0")
        if kind == 3:
            text = label if not configure else configure[0][0]
            if row_text and name in row_text:
                text = row_text[name]
            elif name in {v[5] for v in ROW_NODES.values()}:
                text = WEAPON_LABELS[next(loc for loc, v in ROW_NODES.items() if v[5] == name)]
            elif name in {v[8] for v in ROW_NODES.values()}:
                text = EDIT_LABELS[next(loc for loc, v in ROW_NODES.items() if v[8] == name)]
            result.extend(bytes(-len(result) % 2))
            pack_into("<III", clone, 0x14, len(result), len(text), len(text))
            result.extend((text + "\0").encode("utf-16le"))
            y, = unpack_from("<f", clone, 0x34)
            pack_into("<f", clone, 0x34, y + delta_y)
            pack_into("<I", clone, 0x78, word(clone, 0x78) & ~0x10000000)
            if configure:
                _, x, y, width, size, color = configure[0]
                pack_into("<2f", clone, 0x20, size, size)
                pack_into("<2f", clone, 0x30, x, y)
                pack_into("<2f", clone, 0x3C, width, size + 2)
                pack_into("<I", clone, 0x4C, color)
        elif kind == 0:
            y, = unpack_from("<f", clone, 0x18)
            pack_into("<f", clone, 0x18, y + delta_y)
            pack_into("<I", clone, 0x68, word(clone, 0x68) & ~1)
            if grid:
                x, y = configure[0]
                pack_into("<I", clone, 4, word(data, anchor_at + 4))
                pack_into("<2f", clone, 0x14, x, y)
                # These two cursor layers normally inherit their colors.
                if tint != 0xFFFFFFFF:
                    assert donor in ("ui400_cursor00", "ui400_cursor01")
                    assert clone[0x40:0x50] == b"\xff" * 16
                    pack_into("<4I", clone, 0x40, *([tint] * 4))
            elif configure:
                x, width, height = configure[0]
                # A text record owns an implicit transform. A deeper sibling
                # here would be recycled by the title's glyph cleanup.
                pack_into("<I", clone, 4, word(data, anchor_at + 4))
                pack_into("<f", clone, 0x14, x)
                pack_into("<2f", clone, 0x20, width, height)
        else:
            raise ValueError(f"Unsupported donor {donor}")
        inserted.setdefault(anchor_at, []).append(clone)
        counts[kind] += 1

    result.extend(bytes(-len(result) % 4))
    new_table = len(result)
    for _, kind, at in rows:
        result.extend(data[at:at + RECORD_SIZES[kind]])
        for clone in inserted.get(at, ()):
            result.extend(clone)
    result.extend(data[end:end + 4])
    new_groups = len(result)
    result.extend(bytes(len(groups) * 4))
    pack_into("<II", result, 0x28, new_table, new_groups)
    # Each text record also consumes a transform from the shared pool at 0x10.
    for kind, field in ((3, 0x10), (0, 0x14), (3, 0x1C)):
        pack_into("<I", result, field, word(data, field) + counts[kind])

    new_rows, new_end = layout_rows(result)
    recovered = []
    new_names = {name for name, *_ in additions}
    kept = (row for row in new_rows if row[0] not in new_names)
    for (name, kind, original_at), (new_name, new_kind, at) in zip(rows, kept, strict=True):
        assert (name, kind) == (new_name, new_kind)
        recovered.append(result[at:at + RECORD_SIZES[kind]])
    assert b"".join(recovered) == data[word(data, 0x28):end]
    assert new_end + 4 == new_groups
    return bytes(result)


def catalog_additions(locale):
    group = "ui400_boxwaku00"
    anchor = "ui400_m_title00"
    yield CATALOG_PANEL, "ui400_naka00", anchor, group, -18.0, (193.0, 386.0, 182.0)

    def sprite(name, donor, x, y):
        return name, donor, anchor, group, 0.0, (-x, y)

    # Stock slots and icons are centered. The two cursor layers use upper-left origins.
    for i, y in enumerate(GRID_Y):
        for j, x in enumerate(GRID_X):
            yield sprite(CATALOG_CELLS[i][j], "ui400_list00", x, y)
    yield sprite(CATALOG_CURSOR[0], "ui400_cursor00", GRID_X[0] - 9, GRID_Y[0] + 9)
    yield sprite(CATALOG_CURSOR[1], "ui400_cursor01", GRID_X[0] - 10, GRID_Y[0] + 10)
    for i, y in enumerate(GRID_Y):
        for j, x in enumerate(GRID_X):
            yield sprite(CATALOG_ICONS[i][j], "ui400_icon_s00", x, y)
    for j, x in enumerate(GRID_X):
        yield sprite(CATALOG_EQUIPPED[j], "ui400_E_iconG", x, GRID_Y[0])

    def text(name, x, y, width, capacity, size=9.0, color=0xFFE6E6E6):
        return name, "ui400_m_title00", anchor, group, 0.0, (" " * capacity, x, y, width, size, color)

    # ui400 uses the middle of the 400-unit screen as X=0, with rightward -X.
    for i, node in enumerate(CATALOG_TABS):
        yield text(node, 182.0 - 94.0 * i, 84.0, 82.0, 5, size=11.0, color=0xFF00D7FF)
    yield text(CATALOG_RARITY, 182.0, 70.0, 364.0, 19, size=10.0, color=0xFF95DEFF)
    yield text(CATALOG_FAMILY, 182.0, 57.0, ARMOR_NAME_WIDTH, 9)
    for i, node in enumerate(CATALOG_HEADERS):
        wide = locale == "zh" and i == 1
        yield text(node, -GRID_X[i] + (9.0 if wide else 4.5), 57.0, 19.0 if wide else 11.0, 2)
    for i, y in enumerate(GRID_Y):
        yield text(CATALOG_NAMES[i], 182.0, y + 6, ARMOR_NAME_WIDTH, NAME_CAPACITY, size=10.0)
    yield text(CATALOG_STATUS, 182.0, -77.0, 364.0, NAME_CAPACITY, size=10.0)
    yield text(CATALOG_GUIDE[locale], 182.0, -90.0, 364.0, 19, size=10.0, color=0xFF00D7FF)
    yield text(CATALOG_CONFIRM, 182.0, -103.0, 364.0, 19, size=10.0)


def patch_lobby(data, *, catalog=False):
    members = archive_members(data)
    row = (ROW_LAYOUT, LAYOUT_TYPE)
    page = (PAGE_LAYOUT, LAYOUT_TYPE)
    message, = (key for key in members if key[0] == r"msg\lobby\ItemBox_jpn")
    message_bytes = read_member(data, members[message])
    locales = [locale for locale, label in (("ja", "身だしなみを整える"), ("zh", "整理仪表"))
               if label.encode("utf-16le") in message_bytes]
    if len(locales) != 1:
        raise ValueError("Expected one supported Item Box localization")
    locale = locales[0]
    nodes = ROW_NODES[locale]
    return build_lobby(data, members, row, page, locale, nodes, LABELS[locale],
                       list(catalog_additions(locale)) if catalog else [], CATALOG_GUIDE[locale])


def build_lobby(data, members, row, page, locale, nodes, title, additions, guide, *, row_text=None):
    originals = {key: read_member(data, members[key]) for key in (row, page)}
    updated = {
        row: clone_layout(originals[row], (
            (nodes[0], "ui406_list04_00", "ui406_list04_09", "ui406_subwaku03", 54.0),
            (nodes[1], "ui406_list04_01", "ui406_list04_09", "ui406_subwaku03", 54.0),
            (nodes[2], "ui406_m_04_00", "ui406_m_04_04", "ui406_subwaku03", 54.0),
            (nodes[3], "ui406_list04_00", "ui406_list04_09", "ui406_subwaku03", 36.0),
            (nodes[4], "ui406_list04_01", "ui406_list04_09", "ui406_subwaku03", 36.0),
            (nodes[5], "ui406_m_04_00", "ui406_m_04_04", "ui406_subwaku03", 36.0),
            (nodes[6], "ui406_list04_00", "ui406_list04_09", "ui406_subwaku03", 18.0),
            (nodes[7], "ui406_list04_01", "ui406_list04_09", "ui406_subwaku03", 18.0),
            (nodes[8], "ui406_m_04_00", "ui406_m_04_04", "ui406_subwaku03", 18.0),
        ), title, row_text=row_text),
        page: clone_layout(originals[page], (
            (PAGE_NODE, "ui400_m_title00", "ui400_m_title00", "ui400_boxwaku00", 0.0),
            *additions,
        ), title),
    }

    result = replace_members(data, updated)
    return result, {
        "locale": locale,
        "input_sha256": digest(data),
        "arc_sha256": digest(result),
        "member_count": len(members),
        "unchanged_compressed_streams": len(members) - len(updated),
        "layouts": {key[0]: {"input_sha256": digest(originals[key]), "output_sha256": digest(value)}
                    for key, value in updated.items()},
        "added_node_keys": {name: f"{name_key(name):08X}" for name in
                            (*nodes, PAGE_NODE, *((*CATALOG_NODES, guide) if additions else ()))},
    }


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
