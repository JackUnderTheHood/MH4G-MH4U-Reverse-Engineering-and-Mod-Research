"""Generate language-independent armor and weapon indices from the western tables."""
from collections import defaultdict
import json
from os.path import commonprefix

import catalog

PARTS = [p[0] for p in catalog.PARTS]
WEAPONS = [p[0] for p in catalog.WEAPONS]


def rank(item):
    if item["relic"]:
        return 3
    return next(i for i, grades in enumerate(catalog.PRODUCTION_BANDS) if item["rarity"] in grades)


def family(names, loc):
    # Prefer whole shared words. When the only common part is a grade, use
    # a complete piece name instead of inventing a name for the set.
    if len(names) == 1:
        return names[0]
    parts = [s.replace("-", " ").split() for s in names]
    prefix = commonprefix(parts)
    suffix = commonprefix([s[::-1] for s in parts])[::-1]
    if loc in ("eng", "ger") and prefix:
        words = prefix + (suffix if len(suffix) == 1 and suffix[0] in ("S", "U", "X", "Z") else [])
    else:
        words = suffix
        while words and words[0].lower() in ("de", "du", "des", "di", "da", "del", "della", "la", "le"):
            words = words[1:]
    label = " ".join(words)
    return label if any(len(w) >= 3 for w in words) else names[0]


def group(records, messages, widths):
    groups = defaultdict(lambda: [[] for _ in PARTS])
    for p, part in enumerate(PARTS):
        for r in records[part]:
            key = (*r["models"], r["flags"] & 0x13, rank(r), r["rarity"])
            groups[key][p].append(r)
    rows = []
    for key, parts in groups.items():
        count = max(map(len, parts))
        if count > 1:
            # Six relic pairs share model and grade. The head flags allow
            # both classes. All four other columns agree on class and order.
            if any(parts[1:]):
                assert key[-2:] == (3, 1) and list(map(len, parts)) == [2]*5
                assert all([r["flags"] & 12 for r in col] == [4, 8] for col in parts[1:])
            else:
                assert count == 2
        for i in range(count):
            pieces = [col[i] if col else None for col in parts]
            used = [p for p in pieces if p]
            styles = {r["flags"] & 12 for r in pieces[1:] if r} or {used[0]["flags"] & 12}
            style, = styles
            label = {4: "bladeLabel", 8: "gunnerLabel", 12: "bothLabel"}[style]
            displays = []
            for j, (loc, terms) in enumerate(messages.items()):
                names = [item["names"][j] for item in used]
                display = family(names, loc) + " (" + terms[label] + ")"
                assert len(display) <= 47 and sum(widths[c] for c in display)*10 <= 228*14, display
                displays.append(display)
            rows.append(dict(ids=[r["id"] if r else 0 for r in pieces], names=displays,
                             sex=key[2] & 3, rank=key[-2], rarity=key[-1], style=style))
    rows.sort(key=lambda r: (r["rank"], r["rarity"]))
    for p, part in enumerate(PARTS):
        assert sorted(r["ids"][p] for r in rows if r["ids"][p]) == [r["id"] for r in records[part]]
    return rows


def generate(records, messages, widths, out):
    rows = group(records, messages, widths)
    lines = ["namespace Western {", "struct Names { const char16_t* text[5]; };",
             "struct Appearance { unsigned short ids[5]; unsigned char sex, rank, rarity; Names label; };",
             "constexpr Appearance sets[] = {"]

    def strings(values):
        return "{{" + ",".join("u" + json.dumps(s) for s in values) + "}}"

    for r in rows:
        lines.append("{{" + ",".join(map(str, r["ids"])) + "}," +
                     f'{r["sex"]},{r["rank"]},{r["rarity"]},' + strings(r["names"]) + "},")
    lines.append("};")
    for key in PARTS:
        by_id = {item["id"]: item["names"] for item in records[key]}
        lines.append(f"constexpr Names {key}Names[] = {{")
        for i in range(max(by_id)+1):
            lines.append((strings(by_id[i]) if i in by_id else "{}") + ",")
        lines.append("};")
    lines.append("constexpr const Names* pieceNames[] = {" + ",".join(k + "Names" for k in PARTS) + "};")
    lines.append("struct Weapon { unsigned short id; unsigned char rank, rarity; Names label; };")
    lines.append("constexpr Weapon weapons[] = {")
    boundaries = [0]
    for name in WEAPONS:
        entries = sorted([r for r in records[name] if r["show"]], key=lambda r: (rank(r), r["rarity"]))
        assert len(entries) <= len(rows)
        boundaries.append(boundaries[-1] + len(entries))
        for item in entries:
            lines.append("{" + f'{item["id"]},{rank(item)},{item["rarity"]},' + strings(item["names"]) + "},")
    lines += ["};", "constexpr unsigned firstWeapon[] = {" + ",".join(map(str, boundaries)) + "};", "}"]
    (out / "inventory.inc").write_text("\n".join(lines) + "\n", encoding="ascii")
    (out / "sets.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return dict(armor_rows=len(rows), armor_pieces=sum(len(records[k]) for k in PARTS),
                armor_relic_pieces=sum(item["relic"] for k in PARTS for item in records[k]),
                armor_by_sex=[sum(bool(r["sex"] & bit) for r in rows) for bit in [1, 2]],
                weapon_entries=boundaries[-1], weapon_classes=len(WEAPONS),
                relic_weapons=sum(r["relic"] and r["show"] for k in WEAPONS for r in records[k]))


