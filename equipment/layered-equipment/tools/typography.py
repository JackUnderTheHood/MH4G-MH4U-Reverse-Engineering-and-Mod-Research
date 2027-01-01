"""Compute western text-fit checks and compact labels from private font advances."""
import math
import json
import catalog
from western import LANG, font_metrics, pages, expand

SHORT_STYLES = {"eng": ("B. Master", "Gnr."), "fre": ("Ép.", "Art."),
                "spa": ("Esp.", "Art."), "ger": ("Klm.", "Sch."), "ita": ("Spad.", "Art.")}


def shorten(name, loc, styles):
    stem, sep, style = name.rpartition(" (")
    assert sep and style.endswith(")") and style[:-1] in styles
    short = dict(zip(styles[:2], SHORT_STYLES[loc], strict=True))
    return stem + sep + short.get(style[:-1], style[:-1]) + ")"

# Include spacing and two pixels of spare room at the right edge of labels.
def advance(text, widths):
    return max(sum(widths[c] for c in line) for line in text.split("\n"))


def extent(text, widths, size):
    return advance(text, widths) * size * 1.08 / 14 + 2


def budget(commons, armor, equipment, script, start, output, *, widened=False):
    widths, sha = font_metrics(commons["eng"])
    assert all(font_metrics(a) == (widths, sha) for a in commons.values())
    report = {}
    columns = []
    cases = []
    english_styles = []
    hints = []
    for i, loc in enumerate(LANG):
        names = [row["names"][i] for row in armor]
        weapons = [r["names"][i] for k, *_ in catalog.WEAPONS for r in equipment[k] if r["show"]]
        messages = expand(script[loc], commons[loc], loc)
        # The filter can run offline, but no keyboard scene is attached yet.
        back = messages["guideBack"].split("   Y ", 1)[0]
        preview = messages["guidePreview"].split("   ", 1)[1]
        assert back.startswith("B ") and "Y " not in back+preview and "A " in preview
        hints.append("{" + ",".join("u"+json.dumps(s) for s in (back,preview)) + "}")
        weapon_headers = [messages[k+"Label"] for k, *_ in catalog.WEAPONS]
        groups = [names + [messages["familyLabel"]], weapons + weapon_headers]
        col = [min(maximum, max(minimum, math.ceil(max(extent(n, widths, 10) for n in strings))+5))
               for strings, minimum, maximum in zip(groups, (152,110), (218,320), strict=True)]
        # Reserve room for the 98th percentile of full labels, within a
        # compact band. No abbreviated label may require further scaling.
        styles = script[loc]["style"].split("/")
        reduced = [shorten(n, loc, styles) for n in names]
        full = sorted(extent(n, widths, 10) for n in names)
        col[0] = max(152, min(180, math.ceil(full[int(.98 * len(full))]) + 5),
                     math.ceil(max(extent(n, widths, 10) for n in reduced)))
        assert col[0] <= 218 and extent(messages["familyLabel"], widths, 10) <= col[0]
        shortened = []
        for index, name in enumerate(names):
            alt = reduced[index]
            if loc == "eng":
                # Store one byte per row instead of duplicating the English catalog.
                # The high bit selects Gunner. Zero leaves a shared piece unchanged.
                stem, _, style = name.rpartition(" (")
                units = len(stem.encode("utf-16le")) // 2
                assert 0 < units < 48 and len(alt.encode("utf-16le")) <= 94
                english_styles.append(0 if alt == name else units | (styles.index(style[:-1]) << 7))
                if alt == name:
                    continue
            elif extent(name, widths, 10) <= col[0]:
                continue
            else:
                cases.append(f"case {index*5+i}: return u{json.dumps(alt)};")
            assert alt != name and extent(alt, widths, 10) <= col[0]
            groups[0][index] = alt
            shortened.append([name, alt])
        columns.append(col)
        fits = []
        def add(group, value, size, available):
            metric = extent(value, widths, size)
            scale = min(1., (available-2)/(metric-2))
            assert scale >= 0.78 and len(value) <= 47, (loc, group, value, metric, available)
            fits.append((scale, group, value))
        for key, value in start[loc].items():
            if key.startswith("h"):
                for page in pages(value, widths):
                    add("help", page, 12, 220)
                continue
            idx = int(key)
            if idx in (25,26):
                add("entry", value, 12, 121)
            elif idx in (30,31):
                add("switch", value, 10, 52)
            elif idx in (27,28,29):
                add("exception", value, 12, 220)
            else:
                add("feature", value, 11, 192 if widened else 128)
                if idx in (22,23,24):
                    add("title", value, 12, 84 if idx == 23 else 136)
        for key, value in messages.items():
            if key.endswith("Title") or key in ("searchTyping", "searchEmpty", "searchUnavailable",
                                                "needWeapon", "needEquipped"):
                add("box title", value, 11, 110 if key.endswith("Title") else 176)
            if key in ("weaponTitle","pageTitle"):
                add("item box", value, 11, 114)
            if key in ("headLabel","chestLabel","armsLabel","waistLabel","legsLabel"):
                add("column", value, 8, 27)
            if key.endswith("RankActive"):
                add("tab", value, 10, 82)
            if key.startswith("guide"):
                add("hint", value, 9, 364)
        for idx, group in enumerate(groups):
            for value in group:
                add("armor" if idx == 0 else "weapon", value, 10, col[idx])
        for records in equipment.values():
            for record in records:
                add("status", record["names"][i], 10, 364)
        report[loc] = dict(armor_width=col[0], weapon_width=col[1],
                           strings_checked=len(fits), scaled=sum(v[0]<1 for v in fits),
                           worst=min(fits), shortened=len(shortened), example=shortened[0] if shortened else None,
                           widest_armor=max(names,key=lambda n:advance(n,widths)),
                           widest_weapon=max(weapons,key=lambda n:advance(n,widths)))
    values = [str(widths.get(chr(i),14)) for i in range(256)]
    source = "constexpr unsigned char latinWidths[256] = {" + ",".join(values) + "};\n"
    assert LANG[0] == "eng" and len(english_styles) == len(armor)
    source += "constexpr unsigned char englishStyle[] = {" + ",".join(map(str, english_styles)) + "};\n"
    source += "constexpr const char16_t* englishSuffix[] = {" + ",".join(
        "u"+json.dumps(f" ({word})") for word in SHORT_STYLES["eng"]) + "};\n"
    source += "constexpr unsigned nameWidths[][2] = {" + ",".join(
        "{" + str(a) + "," + str(b) + "}" for a,b in columns) + "};\n"
    source += "constexpr const char16_t* instructions[][2] = {" + ",".join(hints) + "};\n"
    source += "static unsigned Glyph(unsigned c) {\n    if (c < 256) return latinWidths[c];\n    switch (c) {\n"
    for ch, width in sorted(widths.items()):
        if ord(ch) >= 256 and width != 14:
            source += f"    case {ord(ch)}: return {width};\n"
    source += "    default: return 14;\n    }\n}\n"
    (output / "metrics.inc").write_text(source, encoding="ascii")
    (output / "short_forms.inc").write_text("\n".join(cases)+"\n", encoding="ascii")
    return report


