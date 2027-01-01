"""Pure western catalog, native layout generation and text-fit checks."""
import csv
import json
from pathlib import Path
from struct import unpack_from
import unicodedata

import layout as lyt
import catalog

HERE = Path(__file__).resolve().parent
# Order of the game's resource table at 0x0105722C, starting at ID 1.
LANG = ("eng", "fre", "spa", "ger", "ita")
FIRST = ("Change Appearance", "Apparence", "Cambiar aspecto", "Aussehen ändern", "Cambia aspetto")
STYLES = ("blade", "gunner", "both")
LABELS = set(range(32)) - {7, 13}
DETAIL = {k for k in LABELS if k < 25}


def load(path):
    with Path(path).open(encoding="utf-8", newline="") as inp:
        rows = csv.DictReader(inp, delimiter="\t")
        assert set(rows.fieldnames) == {"key", *LANG}
        result = {loc: {} for loc in LANG}
        for row in rows:
            assert None not in row
            for loc in LANG:
                key, value = row["key"], row[loc]
                assert key not in result[loc] and value and value.strip() == value
                result[loc][key] = value
        return result


def expand(source, common, loc):
    result = source.copy()
    stream = member(common, f"{loc}\\msg\\common\\Common_{loc}")
    titles = catalog.names(stream, lyt.word(stream, 8))[43:57]
    for (name, *_), value in zip(catalog.WEAPONS, titles, strict=True):
        result[name + "Label"] = value
    for key in ("gRank", "highRank", "lowRank", "relicRank"):
        result[key + "Active"] = "[" + result[key] + "]"
    for key, fields in [("columns", ("head", "chest", "arms", "waist", "legs")),
                        ("style", STYLES)]:
        for name, value in zip(fields, result.pop(key).split("/"), strict=True):
            result[name + "Label"] = value
    assert set(catalog.MESSAGES) - {"columns"} <= result.keys()
    for rank, band in enumerate(catalog.BANDS):
        for n in band:
            result[f"band{rank}_{n}"] = result["rarity"] + " " + " ".join(
                f"[{v}]" if n == v else str(v) for v in band)
    return result


def member(arc, target):
    item, = (m for (name, _), m in lyt.archive_members(arc).items() if name == target)
    return lyt.read_member(arc, item)


def names(arc, loc, resource):
    stream = member(arc, f"{loc}\\msg\\{resource}Name_{loc}")
    return catalog.names(stream, lyt.word(stream, 8))


def font_metrics(arc):
    data = member(arc, r"loc\lyt\font\font_loc")
    if len(data) < 36:
        raise ValueError("Truncated western font header")
    start, end = unpack_from("<II", data, 28)
    if unpack_from("<4I", data) != (6579820, 3, 392, 1) or not 36 <= start <= end <= len(data) or end-start != 392*20:
        raise ValueError("Unexpected western font format")
    # The original table has two aliases. Its authoring tool used the final advance.
    advances = {}
    for i in range(start, end, 20):
        advances.setdefault(chr(lyt.word(data, i)), []).append(data[i + 12])
    duplicates = {k: v for k, v in advances.items() if len(v) > 1}
    if duplicates != {"*": [8, 7], "~": [8, 8]}:
        raise ValueError("Unexpected western font aliases")
    widths = {key: values[-1] for key, values in advances.items()}
    return widths, lyt.digest(data)


def pages(text, widths):
    # Conservative margins on the 220-wide, two-line variant of ui006.
    lines = []
    line = ""
    for token in text.split():
        attempt = (line + " " + token).strip()
        if sum(widths[c] for c in attempt) > 210 or len(attempt) > 29:
            assert line
            lines.append(line)
            line = token
        else:
            line = attempt
    lines.append(line)
    output = []
    while lines:
        page = lines.pop(0)
        if lines and len(page) + len(lines[0]) <= 46:
            page += "\n" + lines.pop(0)
        output.append(page)
    assert " ".join(output).replace("\n", " ") == text
    assert all(len(p) <= 47 and p.count("\n") <= 1 for p in output)
    assert all(sum(widths[c] for c in s) <= 210 for p in output for s in p.splitlines())
    return output


def check_widgets(common, loc):
    for ui, keys in (("ui006", [0xf733d562, 0x8034e5f4]), ("ui030", [
            0x98295cb2, 0x7c54af15, 0x295699d5, 0x5e51a943, 0xe7105b47,
            0x09991da3, 0x7e9e2d35, 0xe7977c8f, 0x90904c19, 0x0ef4d9ba, 0x79f3e92c, 0xe0fab896, 0x97fd8800,
            0x10822ce2, 0x67851c74, 0xfe8c4dce, 0x898b7d58, 0x17efe8fb, 0x60e8d86d, 0xf9e189d7, 0x8ee6b941])):
        archive = lyt.archive_members(common)
        data = lyt.read_member(common, archive[f"{loc}\\lyt\\common\\{ui}", lyt.LAYOUT_TYPE])
        offsets = {lyt.word(data, at+8): at for _, _, at in lyt.layout_rows(data)[0]}
        assert set(keys) <= offsets.keys(), (loc, ui, set(keys) - offsets.keys())
        for i, key in enumerate(keys):
            if ui == "ui030" and i < 5:
                continue
            width, height = unpack_from("<2f", data, offsets[key]+0x3c)
            assert width >= (220 if ui == "ui006" else 150 if i < 13 else 52)
            if ui == "ui006":
                assert height >= 26


def lobby(arc, loc, text):
    msg = member(arc, f"{loc}\\msg\\lobby\\ItemBox_{loc}")
    assert catalog.names(msg, lyt.word(msg, 8))[6] == FIRST[LANG.index(loc)]
    members = lyt.archive_members(arc)
    row, page = [(loc + "\\" + path, lyt.LAYOUT_TYPE) for path in (lyt.ROW_LAYOUT, lyt.PAGE_LAYOUT)]
    nodes = tuple(n.replace("_ja", "_west") for n in lyt.ROW_NODES["ja"])
    captions = {nodes[2]: text["pageTitle"], nodes[5]: text["weaponTitle"], nodes[8]: text["editTitle"]}
    guide = "ui400_tm_help_west"
    additions = []
    for name, *params in lyt.catalog_additions("ja"):
        if name == lyt.CATALOG_GUIDE["ja"]:
            name = guide
        if params[0] == "ui400_m_title00":
            filler, x, y, width, size, color = params[-1]
            capacity = 48
            if name in lyt.CATALOG_TABS:
                capacity, size = 16, 10
            if name in lyt.CATALOG_HEADERS:
                capacity, width, size = 6, 27, 8
                x = -lyt.GRID_X[lyt.CATALOG_HEADERS.index(name)] + 13
            if name in (guide, lyt.CATALOG_CONFIRM):
                size = 9
            params[-1] = (" " * capacity, x, y, width, size, color)
        additions.append((name, *params))
    result, info = lyt.build_lobby(arc, members, row, page, loc, nodes, text["pageTitle"],
                                     additions, guide, row_text=captions)
    after = lyt.archive_members(result)
    assert after.keys() == members.keys()
    for key, (_, pos, length, _) in members.items():
        if key not in (row, page):
            _, start, size, _ = after[key]
            assert result[start:start+size] == arc[pos:pos+length]
    for key in (row, page):
        data = lyt.read_member(result, after[key])
        controls = {s: at for s, _, at in lyt.layout_rows(data)[0]}
        for name in (nodes if key == row else (*lyt.CATALOG_NODES, lyt.PAGE_NODE, guide)):
            at = controls[name]
            assert lyt.word(data, at + 8) == lyt.name_key(name)
            if name in captions:
                pos, length = unpack_from("<II", data, at + 0x14)
                assert data[pos:pos+length*2].decode("utf-16le") == captions[name]
    return result, info


def catalog_rows(code, games, commons, widths):
    # Resolve each regional definition directly. English, French, Spanish,
    # German and Italian IDs agree after removing the native placeholders.
    report, records = {}, {}
    for index, (res, prefix, *_) in enumerate(catalog.PARTS + catalog.WEAPONS):
        armorpiece = index < 5
        table = [names(commons[k], k, res) for k in LANG]
        count = len(table[0])
        if armorpiece:
            assert count == catalog.PARTS[index][3]
            address = (0xf835ac, 0xf8cfe4, 0xf967c4, 0xf9fd24, 0xfa9284)[index]
            stride, rarity, flag = 40, 5, 6
        else:
            ranged = index + 2 in (11, 12, 16)
            base, stride, rarity, flag = (0xf588a0, 40, 4, 28) if ranged else (0xf58868, 24, 19, 22)
            address, = {lyt.word(c, base + 4 * (index-5) - 0x100000) for c in code.values()}
        start = address - 0x100000
        block, = {c[start:start + count * stride] for c in code.values()}
        assert len(block) == stride * count
        rows = []
        for i, labels in enumerate(zip(*table, strict=True)):
            skip = {not s or s.casefold().startswith("dummy") or s == "Invalid Message" for s in labels}
            assert len(skip) == 1, (res, i, labels)
            if not i or True in skip:
                continue
            offset = i * stride
            grade = block[offset + rarity] + 1
            assert 1 <= grade <= 10
            assert all(len(s) <= 47 and set(s) <= widths.keys() for s in labels), (res, i, labels)
            if armorpiece:
                male, female, style = unpack_from("<HHB", block, offset)
                assert block[offset + flag] in (0, 64, 128)
                models = {f"pl_{sex}_{prefix}": v for sex, v in zip("mf", (male, female))}
                relic = block[offset + flag] != 0
            else:
                model, = unpack_from("<H", block, offset)
                assert model
                models = {"pl_" + prefix: model}
                relic, style = bool(block[offset + flag] & 128), None
            for stem, value in models.items():
                if value:
                    path = f"data/{stem}{value:03}.arc"
                    assert all(path in g.models for g in games.values()), (path, i)
            rows.append(dict(id=i, names=labels, models=list(models.values()), rarity=grade, flags=style, relic=relic))
        regular = {r["models"][0] for r in rows if not r["relic"]}
        for r in rows:
            r["show"] = armorpiece or not r["relic"] or r["models"][0] not in regular
        records[res] = rows
        report[res] = dict(table=hex(address), sha256=lyt.digest(block), entries=len(rows),
                           selectable=sum(r["show"] for r in rows), placeholders=count-1-len(rows),
                           relic=sum(r["show"] and r["relic"] for r in rows))
    return records, report


def regional_text(messages, switches, commons, region):
    """Reapply UI test.6, the two test.8 revisions and the final English gather change."""
    overrides = json.loads((HERE / "menu-revisions.json").read_text(encoding="utf-8"))
    path = HERE.parents[2] / "qol/settings/western-revisions.json"
    revisions = json.loads(path.read_text(encoding="utf-8"))
    if region not in ("usa", "eur"):
        raise ValueError("Choose a western title")
    for loc in LANG:
        messages[loc].update(overrides[loc])
        row = switches[loc]
        row.update(revisions["test6"][loc])
        skills = names(commons[loc], loc, "skill")
        row["6"] = skills[189] + " + " + skills[191]
        if loc == "eng":
            row.update(revisions["english"])
            row.update(revisions["gather"])
        elif region == "eur":
            row.update(revisions["europe"][loc])


def generate(messages, switches, widths, output, *, widened=False):
    keys = list(messages["eng"])
    labels, descriptions = [], []
    for loc in LANG:
        terms, mod = messages[loc], switches[loc]
        assert list(terms) == keys
        assert set(mod) == {str(k) for k in LABELS} | {f"h{k}" for k in DETAIL}
        labels.append([mod.get(str(i)) for i in range(32)])
        descriptions.append([pages(mod[f"h{i}"], widths) if i in DETAIL else [] for i in range(25)])
        for key, text in terms.items():
            bound, size = 364, 10
            if key.endswith("Title"):
                bound, size = 110, 11
            elif key.replace("Active", "").endswith("Rank") and key != "guideRank":
                bound, size = 82, 10
                assert len(text) <= 16
            elif key in ("headLabel", "chestLabel", "armsLabel", "waistLabel", "legsLabel"):
                bound, size = 27, 8
                assert len(text) <= 6
            elif key.endswith("Label"):
                bound = 228
            assert len(text) <= 47 and sum(widths[c] for c in text) * size <= bound * 14, (loc, key, text)
        for i in LABELS:
            v = mod[str(i)]
            limit = 52 if i >= 30 else (192 if widened else 150)
            scale = 9.3 if widened and i < 30 else 11
            assert len(v) <= 47 and sum(widths[c] for c in v) * scale <= limit * 14, (loc, i, v)
    page_count = max(len(item) for group in descriptions for item in group)

    def array(row):
        return "{" + ", ".join("u" + json.dumps(s) if s else "nullptr" for s in row) + "}"

    def fold(c):
        text = unicodedata.normalize("NFD", chr(c).lower())
        return str(ord(text[0]))

    lines = [
        "namespace Western {",
        f"constexpr unsigned languages = {len(LANG)}, messageCount = {len(keys)};",
        "enum class Message : unsigned {" + ", ".join(keys) + "};",
        "constexpr unsigned short latinFold[] = {" + ",".join(fold(i) for i in range(256)) + "};",
        "constexpr const char16_t* messages[][messageCount] = {",
        *(array(messages[loc].values()) + "," for loc in LANG), "};",
        "constexpr const char16_t* labels[][32] = {",
        *(array(row) + "," for row in labels), "};",
        "struct Help { unsigned count; const char16_t* pages[" + str(page_count) + "]; };",
        "constexpr Help descriptions[][25] = {",
    ]
    for group in descriptions:
        lines.append("{" + ",".join("{" + str(len(item)) + "," + array(item) + "}" for item in group) + "},")
    lines += ["};", "}"]
    (output / "western.inc").write_text("\n".join(lines) + "\n", encoding="ascii", newline="\r\n")
    return labels, descriptions


