"""Build localized armor and weapon catalogs from JPN equipment definitions."""

from collections import Counter, defaultdict
from json import dumps
from os.path import commonprefix
from pathlib import Path
from struct import unpack_from
from unicodedata import normalize

from layout import (CATALOG_CELLS, CATALOG_CONFIRM, CATALOG_CURSOR, CATALOG_EQUIPPED, CATALOG_FAMILY,
                    CATALOG_GUIDE, CATALOG_HEADERS, CATALOG_ICONS, CATALOG_NAMES,
                    CATALOG_PANEL, CATALOG_RARITY, CATALOG_STATUS, CATALOG_TABS, LABELS, ROW_NODES, WEAPON_LABELS, EDIT_LABELS,
                    ARMOR_NAME_WIDTH, CATALOG_FILLS, CATALOG_FRAME, LAYOUT_TYPE, NAME_CAPACITY, PANEL_EXTENSION,
                    WEAPON_NAME_WIDTH, archive_members, digest, layout_rows, name_key, read_member, word)

RANKS = ("G", "High", "Low", "Relic")
PRODUCTION_BANDS = ((8, 9, 10), (4, 5, 6, 7), (1, 2, 3))
BANDS = (*PRODUCTION_BANDS, (1, 7, 8))
CLASSES = ("Blade", "Gunner", "Both")
TAGS = (("（剣士）", "（剑士）"), ("（ガンナー）", "（射手）"), (" 共用", " 共用"))
TAGS += tuple((" *" + ja, " *" + zh) for ja, zh in TAGS)


def rarity_line(rank, rarity, locale):
    return grade_line(BANDS[RANKS.index(rank)], rarity, locale)


def grade_line(grades, rarity, locale):
    active = " ".join(f"[{n}]" if n == rarity else str(n) for n in grades)
    return ("レア度" if locale == "ja" else "稀有度") + " " + active


ARMOR_TYPES = (5, 1, 2, 3, 4)  # Head, body, arms, waist, legs.
BASE_ARC_HASH = "5512b81e8b310a12755d2c25db504fc1316e00f6b5633a56af87ff9a24ba775d"
ZH_ARC_HASH = "b84f55f1073739a89ad09192e060b69be97fe32c0f40bf703a3d5245abe846ac"
LOCALES = ("ja", "zh")
MESSAGES = {
    "pageTitle": (LABELS["ja"], LABELS["zh"]),
    "rankTitle": ("ランク選択", "选择位阶"),
    "bandTitle": ("レア度選択", "选择稀有度"),
    "editTitle": (EDIT_LABELS["ja"], EDIT_LABELS["zh"]),
    "editReady": ("再編集を取消", "取消重新编辑"),
    "editHelp": ("次のロードでハンターを再編集", "下次读档时重新编辑角色"),
    "editNext": ("セーブしてタイトルへ戻り再選択", "保存返回标题后选择此角色"),
    "editBlocked": ("セイラーを外す", "请卸下水手装"),
    "editWait": ("編集できません", "暂时无法编辑"),
    "weaponTitle": (WEAPON_LABELS["ja"], WEAPON_LABELS["zh"]),
    "guideWeapon": ("↑↓選択　Ａ試着　Ｘ解除", "↑↓选择　Ａ预览　Ｘ清除"),
    "needWeapon": ("装備中の武器を選択", "请选择正在装备的武器"),
    "catalogTitle": ("外観選択", "选择外观"),
    "previewTitle": ("試着中", "预览中"),
    "appliedTitle": ("外観決定", "已应用外观"),
    "clearedTitle": ("外観解除", "已清除外观"),
    "saveFailed": ("外観保存失敗", "外观保存失败"),
    "failedTitle": ("一覧表示失敗", "目录打开失败"),
    "needEquipped": ("装備中の防具を選択", "请选择正在装备的防具"),
    "incompatible": ("この外観は使用できません", "当前角色无法使用此外观"),
    "guideRank": ("←→　ランク　Ａ　レア度へ", "←→选择位阶　Ａ选择稀有度"),
    "guideBand": ("←→　レア度　Ａ　部位へ", "←→选择稀有度　Ａ选择部位"),
    "guideBack": ("Ｂ戻る Ｙ装備名で検索", "Ｂ返回 Ｙ搜索（英数输入拼音首字母）"),
    "guideResults": ("Ｙ再検索　Ｂ検索終了", "Ｙ重新搜索　Ｂ退出搜索"),
    "searchTitle": ("検索", "搜索"),
    "searchTyping": ("装備名の一部を入力", "切换英数输入拼音首字母"),
    "searchEmpty": ("該当なし　Ｙ再検索", "未找到装备　Ｙ重新搜索"),
    "searchUnavailable": ("入力できません", "暂时无法输入"),
    "noPiece": ("この部位はありません", "此套装没有该部位"),
    "guideBrowse": ("↑↓防具 ←→部位 Ａ試着 Ｘ解除", "↑↓套装 ←→部位 Ａ预览 Ｘ清除"),
    "guidePreview": ("Ｙ検索　試着時Ａ決定 Ｂキャンセル", "Ｙ搜索　预览时Ａ确定 Ｂ取消"),
    "familyLabel": ("名称", "名称"),
    "columns": ("頭胴腕腰脚", "头胸手腰腿"),
    "chestLabel": ("胴", "胸甲"),
    "gRank": ("Ｇ級", "Ｇ位"),
    "gRankActive": ("[Ｇ級]", "[Ｇ位]"),
    "relicRank": ("発掘", "挖掘"),
    "relicRankActive": ("[発掘]", "[挖掘]"),
}
PARTS = (
    ("Head", "helm", 0xF640E8, 987),
    ("Body", "body", 0xF6DB20, 972),
    ("Arm", "arm", 0xF77300, 956),
    ("Waist", "wst", 0xF80860, 956),
    ("Leg", "leg", 0xF89DC0, 964),
)

# Keep event provenance separate from the catalog's rarity-based tabs.
# Keys are JPN v1.2 head armor definition IDs, including the class variants.
EVENTS = {
    402: "High", 403: "High", 404: "Low", 407: "High", 408: "High",
    411: "High", 412: "High", 413: "High", 414: "High",
    854: "G", 855: "G", 856: "G", 857: "G", 858: "G", 859: "G",
    895: "G", 896: "G",
}

STOCK_GRID_GROUPS = tuple(f"ui400_boxcursor{i:02}" for i in (1, 2, 3, 0)) + (
    "ui400_yazi01", "ui400_item_s00", "ui400_yazi00", "ui400_mozi00", "ui400_suji00", "ui400_suji01",
)


def detail_groups(code, common):
    # Equipment page setup at 0x27C9D0 binds both 30-group comparison panels.
    # Cross-check the two stock registration tables with each locale's layout.
    members = archive_members(common)
    groups = []
    for prefix, table in (("ui034", 0xDDCDB0), ("ui041", 0xDDD974)):
        data = read_member(common, members[rf"lyt\common\{prefix}", LAYOUT_TYPE])
        names = [name for name, kind, _ in layout_rows(data)[0] if kind == 2]
        assert len(names) == 30 and names[0] == prefix + "_b_waku00"
        assert all(name_key(name) == word(code, table - 0x100000 + 12*i) for i, name in enumerate(names))
        groups.extend(names)
    return tuple(groups)


def names(data, count):
    if len(data) < 36 or count < 0:
        raise ValueError("Truncated equipment message header")
    magic, version, total, _, _, _, _, descriptors, end = unpack_from("<9I", data)
    if (magic, version, total) != (0x00646D6C, 0x1010B, count):
        raise ValueError("Unexpected Japanese armor message format")
    start = descriptors + 12 * total
    if not 36 <= descriptors <= start <= end <= len(data):
        raise ValueError("Armor message descriptors are outside the resource")
    result = []
    for index in range(count):
        pointer, length, capacity = unpack_from("<3I", data, descriptors + 12 * index)
        if not start <= pointer <= end or length > capacity or pointer + length * 2 > end:
            raise ValueError(f"Invalid armor name entry {index}")
        result.append(data[pointer:pointer + length * 2].decode("utf-16-le"))
    return result


def model_files(roots, part):
    return [
        {int(file.stem[len(prefix):]) for root in roots for file in root.glob(f"{prefix}*.arc")
         if file.stem[len(prefix):].isdigit()}
        for prefix in (f"pl_m_{part}", f"pl_f_{part}")
    ]


def load_parts(code, base_archive, roots):
    members = archive_members(base_archive)
    parts = []
    for name, model, address, count in PARTS:
        resource, = (entry for key, entry in members.items() if key[0] == rf"msg\{name}Name_jpn")
        labels = names(read_member(base_archive, resource), count)
        files = model_files(roots, model)
        if min(map(len, files)) < 500:
            raise ValueError(f"Missing base or update models for {name}")
        start = address - 0x100000
        table = code[start:start + count * 40]
        if len(table) != count * 40:
            raise ValueError(f"Truncated {name} definition table")
        entries = {}
        for index, label in enumerate(labels):
            if index == 0 or label in ("", "dummy"):
                continue
            male, female, flags, rarity, kind = unpack_from("<HHBBB", table, index * 40)
            if rarity > 9 or kind not in (0, 0x40, 0x80):
                raise ValueError(f"Unknown {name} definition {index}: {rarity}, {kind}")
            models = (male, female)
            for model_id, available in zip(models, files, strict=True):
                if model_id and model_id not in available:
                    raise ValueError(f"Missing {name} model {model_id} for definition {index}")
            entries[index] = (label, models, flags, rarity, kind)
        parts.append(entries)
    return parts


def family_key(entry):
    _, models, flags, rarity, kind = entry
    return models, flags & 0x10, rarity, kind


def build_rows(parts):
    # Seed with heads, then cover unmatched pieces in display order. Only
    # join a unique unused member of the same model/grade/style family.
    available, aliases, matchers = [], [], []
    family_classes = defaultdict(set)
    for part, table in enumerate(parts):
        # The 0x40 block has its own native grade, even when models repeat.
        # Keep the original alias metadata and expose these IDs in the relic tab.
        other_models = {e[1] for e in table.values() if e[4] != 0x40}
        block = sorted(i for i, e in table.items() if e[4] == 0x40)
        assert len(block) == 82 and all(table[i][1] in other_models for i in block)
        aliases.append(block)
        available.append(set(table))
        by_family = defaultdict(list)
        for index, entry in table.items():
            if any(entry[1]):
                by_family[family_key(entry)].append(index)
                if part:
                    family_classes[family_key(entry)].add(entry[2] & 0x0C)
        matchers.append(by_family)

    rows = []
    for part, table in enumerate(parts):
        for index in sorted(available[part]):
            entry = table[index]
            label, models, flags, rarity, kind = entry
            related = [0] * 5
            related[part] = index
            available[part].remove(index)
            for col in range(part + 1, 5):
                candidates = [i for i in matchers[col][family_key(entry)] if i in available[col]
                              and len(commonprefix([label, parts[col][i][0]])) >= 2]
                if kind == 0x40:
                    # Six pairs share model, grade and head flags. Each of these
                    # five blocks uses the same order. Require the actual family
                    # and name checks above to agree with that correspondence.
                    assert part == 0
                    aligned = aliases[col][aliases[0].index(index)]
                    assert aligned in candidates
                    candidates = [aligned]
                if len(candidates) == 1:
                    related[col] = candidates[0]
                    available[col].remove(related[col])
            labels = [t[i][0] if i else "" for t, i in zip(parts, related, strict=True)]
            family = commonprefix([s for s in labels if s]).rstrip("【 (・")
            styles = family_classes[family_key(entry)] or {flags & 0x0C}
            if kind == 0x40:
                styles = {parts[col][related[col]][2] & 0x0C for col in range(1, 5)}
            assert len(styles) == 1, (part, index, styles)
            style = {4: "Blade", 8: "Gunner", 12: "Both"}[next(iter(styles))]
            rank = "Relic" if kind else next(name for name, grades in zip(RANKS, PRODUCTION_BANDS)
                                              if rarity + 1 in grades)
            assert rarity + 1 in BANDS[RANKS.index(rank)]
            rows.append({"name": family, "head_name": labels[0], "names": labels, "ids": related,
                         "rank": rank, "rarity": rarity + 1, "class": style,
                         "rank_source": "native relic flag" if kind else "native rarity band",
                         "event_rank": EVENTS.get(related[0]),
                         "dlc": related[0] in EVENTS, "models": models, "flags": flags})
    for part, table in enumerate(parts):
        covered = [r["ids"][part] for r in rows if r["ids"][part]]
        assert sorted(covered) == sorted(table)
    assert EVENTS.keys() <= {row["ids"][0] for row in rows}
    return sorted(rows, key=lambda row: (RANKS.index(row["rank"]), row["rarity"])), aliases


def translated_names(archive, rows):
    # Keep all joins and IDs from the original catalog. Only translate the display labels.
    members = archive_members(archive)
    labels = []
    for part, _, _, count in PARTS:
        resource, = (v for k, v in members.items() if k[0] == rf"msg\{part}Name_jpn")
        labels.append(names(read_member(archive, resource), count))
    for row in rows:
        translated = [table[i] if i else "" for table, i in zip(labels, row["ids"], strict=True)]
        pieces = [s for s, i in zip(translated, row["ids"], strict=True) if i]
        head = pieces[0]
        if any(x in ("", "dummy") for x in pieces):
            raise ValueError(f"Missing translated piece {row['ids']}")
        prefix = commonprefix(pieces).rstrip("【 (・")
        # E.g. the translation places the grade after the piece name.
        if len(pieces) > 1 and len(prefix) >= 2:
            if head[-1] in "ＳＵＸＺ" and all(p.endswith(head[-1]) for p in pieces) and prefix != head:
                prefix += head[-1]
        else:
            prefix = head
        row.update(zh_name=prefix, zh_head_name=translated[0], zh_names=translated)
        tag = CLASSES.index(row["class"]) + (len(CLASSES) if row["dlc"] else 0)
        row["display"] = row["name"] + TAGS[tag][0]
        row["zh_display"] = row["zh_name"] + TAGS[tag][1]


WEAPONS = (
    ("Lsword", "two", "大剣", "大剑"), ("Sword", "one", "片手剣", "片手剑"),
    ("Hammer", "ham", "ハンマー", "大锤"), ("Lance", "lan", "ランス", "长枪"),
    ("Light", "lbg", "ライトボウガン", "轻弩"), ("Heavy", "hbg", "ヘビィボウガン", "重弩"),
    ("Lsword2", "swo", "太刀", "太刀"), ("Axe", "axe", "スラッシュアックス", "斩斧"),
    ("Lance2", "gun", "ガンランス", "铳枪"), ("Bow", "bow", "弓", "弓"),
    ("Wsword", "sou", "双剣", "双剑"), ("Hammer2", "hue", "狩猟笛", "狩猎笛"),
    ("Rod", "rod", "操虫棍", "操虫棍"), ("Gaxe", "gaxe", "チャージアックス", "盾斧"),
)
GRADES = sum(PRODUCTION_BANDS, ())


def weapon_catalog(code, roots, archives):
    result = []
    for kind, (resource, prefix, ja, zh) in enumerate(WEAPONS, 7):
        assert max(len(ja), len(zh)) <= 9
        texts = []
        for arc in archives:
            member, = (v for k, v in archive_members(arc).items() if k[0] == rf"msg\{resource}Name_jpn")
            data = read_member(arc, member)
            texts.append(names(data, unpack_from("<I", data, 8)[0]))
        count = len(texts[0])
        assert count == len(texts[1])
        ranged = kind in (11, 12, 16)
        pointers, stride, grade_at = (0xF391DC, 40, 4) if ranged else (0xF391A4, 24, 19)
        address, = unpack_from("<I", code, pointers - 0x100000 + 4 * (kind - 7))
        files = {int(p.stem[len(prefix)+3:]) for root in roots for p in root.glob(f"pl_{prefix}*.arc")
                 if p.stem[len(prefix)+3:].isdigit()}
        entries = []
        for i, labels in enumerate(zip(*texts, strict=True)):
            if not i or labels[0] in ("", "dummy", "ダミー"):
                continue
            start = address - 0x100000 + i * stride
            model, = unpack_from("<H", code, start)
            grade = code[start + grade_at] + 1
            assert model and model in files and grade in GRADES, (resource, i, model, grade)
            assert labels[1] not in ("", "dummy", "ダミー"), (resource, i, labels)
            # 0x2EF088 tests bit 7 at these offsets for the two native table layouts.
            relic = bool(code[start + (28 if ranged else 22)] & 0x80)
            entries.append({"id": i, "names": labels, "model": model, "rarity": grade, "relic": relic})
        standard = {e["model"] for e in entries if not e["relic"]}
        # Keep the definition range intact for equipped bases and earlier save files.
        hidden = [e for e in entries if e["relic"] and e["model"] in standard]
        entries = [e for e in entries if e not in hidden]
        # Keep the three production ranks intact. Relic grades vary by class.
        entries.sort(key=lambda e: (e["relic"], e["rarity"] if e["relic"] else GRADES.index(e["rarity"]), e["id"]))
        assert {e["rarity"] for e in entries if not e["relic"]} == set(GRADES)
        relic_grades = sorted({e["rarity"] for e in entries if e["relic"]})
        assert 1 <= len(relic_grades) <= 4
        result.append({"kind": kind, "titles": (ja, zh), "table": address, "count": count,
                       "relic_grades": relic_grades,
                       "icon": code[0xF98C34 - 0x100000 + kind], "entries": entries, "hidden_relics": hidden})
    return result


def armor_sex_pairs(rows):
    # Definition numbers can be far apart. Match opposite-sex families by
    # their native model number, style, source, grade and occupied parts.
    families = defaultdict(dict)
    for i, row in enumerate(rows):
        if row["sex_mask"] == 3:
            continue
        sex = row["sex_mask"] - 1
        model = row["models"][sex]
        # Helios X and Selene X fill both fields but restrict use by flags.
        assert model and row["models"][1 - sex] in (0, model)
        key = (model, row["class"], row["rank"], row["rarity"], tuple(map(bool, row["ids"])))
        assert sex not in families[key], (key, row["ids"])
        families[key][sex] = i
    pairs = [(g[0], g[1]) for g in families.values() if len(g) == 2]
    unmatched = sorted(rows[next(iter(g.values()))]["ids"] for g in families.values() if len(g) == 1)
    assert unmatched == [[391, 390, 389, 382, 390], [392, 391, 390, 383, 391]]
    assert len(pairs) == 80 and sum(sum(map(bool, rows[m]["ids"])) for m, _ in pairs) == 394
    return pairs


def load_initials():
    table = {}
    for line in Path(__file__).with_name("pinyin_initials.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        key, letters = line.split()
        assert len(key) == 1 and "A" <= key <= "Z"
        for ch in letters:
            assert ch not in table
            table[ch] = key
    return table


INITIALS = load_initials()


def initials(text):
    # Only the Han characters in the displayed family or weapon name count.
    # Ignore class labels, Latin prefixes and variant suffixes such as X or Z.
    text = normalize("NFKC", text).upper()
    han = "".join(ch for ch in text if not ch.isascii() and ch.isalpha())
    for phrase, key in (("长枪", "CQ"), ("长剑", "CJ"), ("长刀", "CD"), ("长笛", "CD"), ("长矛", "CM"),
                        ("八重", "BC"), ("声乐", "SY"), ("音乐", "YY"), ("神乐", "SY")):
        han = han.replace(phrase, key)
    # Require a mapping for every new Han character. Preserve literal names
    # for the two all-Latin exceptions (EX and GMH).
    key = "".join(ch if ch.isascii() else INITIALS[ch] for ch in han)
    if not key:
        key = "".join(ch for ch in text if "A" <= ch <= "Z")
    assert key and key.isascii() and key.isalpha() and len(key) <= 14, text
    return key

def japanese_mask(row):
    # A missing bit rules out this entire family. Collisions go through the
    # normal substring comparison. Mirror FoldKey for each UTF-16 character.
    mask = 0
    for char in row["display"] + "".join(row["names"]):
        key = ord(char)
        assert key <= 0xffff
        if 0xff01 <= key <= 0xff5e:
            key -= 0xfee0
        if 0x61 <= key <= 0x7a:
            key -= 32
        if 0x3041 <= key <= 0x3096:
            key += 0x60
        mask |= 1 << (key & 31)
    return mask


def emit_variants(lines, rows, weapons):
    # Display indices are dense within each grade. The master IDs remain unchanged.
    def values(seq):
        return "{" + ", ".join(map(str, seq)) + "}"

    def strings(pair):
        return values("u" + dumps(x) for x in pair)

    lines.append("constexpr std::uint16_t armorSexPairs[][2] = {")
    lines.extend("    " + values(pair) + "," for pair in armor_sex_pairs(rows))
    lines.append("};")
    # Keep the wide lobby resources. Center a narrower table for the actual
    # localized labels, with space for the longest name at full advance.
    widths = []
    for lang, field in enumerate(("display", "zh_display")):
        armor = max(len(r[field]) for r in rows)
        weapon = max(len(e["names"][lang]) for w in weapons for e in w["entries"])
        widths.append(values([min(10 * armor + 2, ARMOR_NAME_WIDTH), min(10 * weapon + 2, WEAPON_NAME_WIDTH)]))
    lines.append("constexpr unsigned nameWidths[][2] = " + values(widths) + ";")
    offsets = []
    for sex in range(2):
        indices = [i for i, row in enumerate(rows) if row["sex_mask"] & (1 << sex)]
        lines.append(f"constexpr std::uint16_t armorOrder{sex}[] = " + values(indices) + ";")
        limits = [0]
        for rank, grades in zip(RANKS, BANDS, strict=True):
            for grade in grades:
                count = sum(rows[i]["rank"] == rank and rows[i]["rarity"] == grade for i in indices)
                assert count >= len(CATALOG_NAMES)
                limits.append(limits[-1] + count)
        assert limits[-1] == len(indices)
        offsets.append(values(limits))
    lines.append("constexpr const std::uint16_t* armorOrders[] = {armorOrder0, armorOrder1};")
    lines.append(f"constexpr unsigned armorOffsets[][{len(limits)}] = " + values(offsets) + ";")
    # Preserve hidden legacy donors for reads and map excluded IDs to zero.
    for info in weapons:
        models = [0] * info["count"]
        for e in info["entries"] + info["hidden_relics"]:
            assert 0 < e["id"] < len(models) and models[e["id"]] == 0
            assert 0 < e["model"] <= 0xffff
            models[e["id"]] = e["model"]
        lines.append(f"constexpr std::uint16_t weaponModels{info['kind']}[] = " + values(models) + ";")
    lines.append("constexpr Word armorNameMasks[] = " + values(japanese_mask(r) for r in rows) + ";")
    weapon_keys = []
    lines.append("constexpr WeaponEntry weaponEntries[] = {")
    kinds, start = [], 0
    for info in weapons:
        limits = [start]
        relic_grades = info["relic_grades"]
        for relic, grades in ((False, GRADES), (True, relic_grades)):
            for grade in grades:
                for e in info["entries"]:
                    if e["relic"] == relic and e["rarity"] == grade:
                        key = initials(e["names"][1])
                        lines.append("    " + values([e["id"], grade - 1, ord(key[0]), strings(e["names"])]) + ",")
                        weapon_keys.append(key)
                        start += 1
                assert start > limits[-1]
                limits.append(start)
        assert start - limits[0] == len(info["entries"])
        labels = values(strings(grade_line(relic_grades, n, locale) for locale in LOCALES) for n in relic_grades)
        kinds.append(values([strings(info["titles"]), info["count"], f"weaponModels{info['kind']}",
                             info["icon"], values(limits), len(limits) - 1, labels]))
    lines.append("};")
    # The first letter occupies an existing padding byte in each row. Store
    # shared suffixes once and point into the pool with 16-bit offsets.
    tails, pool = {}, bytearray()
    for label, keys in (("armor", [initials(r["zh_name"]) for r in rows]), ("weapon", weapon_keys)):
        offsets = []
        for key in keys:
            tail = key[1:]
            if tail not in tails:
                tails[tail] = len(pool)
                pool.extend(tail.encode("ascii") + b"\0")
            offsets.append(tails[tail])
        lines.append(f"constexpr std::uint16_t {label}Initials[] = " + values(offsets) + ";")
    assert len(pool) <= 0x10000
    lines.append("constexpr char initialTails[] = " + values(pool) + ";")
    lines.append("constexpr WeaponKind weaponKinds[] = {\n    " + ",\n    ".join(kinds) + "\n};")


def check_font(archive, rows, locale, weapons):
    members = archive_members(archive)
    resource, = (v for k, v in members.items() if k[0] == r"lyt\font\font_jpn")
    font = read_member(archive, resource)
    magic, version, count, pages = unpack_from("<4I", font)
    start, end = unpack_from("<2I", font, 0x1C)
    assert (magic, version) == (0x64666C, 3) and end - start == count * 20
    glyphs = {chr(unpack_from("<I", font, i)[0]) for i in range(start, end, 20)}
    assert len(glyphs) == count
    strings = [pair[LOCALES.index(locale)] for pair in MESSAGES.values()]
    strings.append("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
    strings.append("[上位][下位]")
    strings.extend(pair[LOCALES.index(locale)] for pair in TAGS)
    strings.extend(rarity_line(rank, n, locale) for rank, band in zip(RANKS, BANDS) for n in band)
    prefix = "zh_" if locale == "zh" else ""
    for row in rows:
        assert 0 < len(row[prefix + "display"]) <= NAME_CAPACITY
        strings.extend([row[prefix + "display"], *row[prefix + "names"]])
    for info in weapons:
        strings.append(info["titles"][LOCALES.index(locale)])
        strings.extend(grade_line(info["relic_grades"], n, locale) for n in info["relic_grades"])
        strings.extend(e["names"][LOCALES.index(locale)] for e in info["entries"])
    assert max(map(len, strings)) <= NAME_CAPACITY
    assert max(len(pair[LOCALES.index(locale)]) for pair in MESSAGES.values()) <= 19
    required = set("".join(strings))
    if required - glyphs:
        raise ValueError(f"Missing {locale} font characters: {sorted(required - glyphs)}")
    return {"font_sha256": digest(font), "glyphs": count, "pages": pages,
            "required_characters": len(required), "missing": []}


def generate(code, base_common, roots, output):
    base_archive = base_common.read_bytes()
    if digest(base_archive) != BASE_ARC_HASH:
        raise ValueError("Expected the stock Japanese base core_common.arc")
    parts = load_parts(code, base_archive, roots)
    rows, aliases = build_rows(parts)
    icon_ids = [code[0xF98C34 - 0x100000 + kind] for kind in ARMOR_TYPES]
    assert icon_ids == [70, 71, 73, 72, 74]
    for row in rows:
        grades = {table[index][3] for table, index in zip(parts, row["ids"], strict=True) if index}
        assert grades == {row["rarity"] - 1}, row["ids"]
        masks = {table[i][2] & 3 for table, i in zip(parts, row["ids"], strict=True) if i}
        # All members of each verified JPN family share eligibility.
        assert len(masks) == 1 and 0 not in masks
        row["sex_mask"] = masks.pop()
    zh_archive = (roots[1] / "core_common.arc").read_bytes()
    if digest(zh_archive) != ZH_ARC_HASH:
        raise ValueError("Expected the locally verified Chinese message and font archive")
    translated_names(zh_archive, rows)
    comparison = detail_groups(code, base_archive)
    assert comparison == detail_groups(code, zh_archive)
    weapons = weapon_catalog(code, roots, (base_archive, zh_archive))
    fonts = {"ja": check_font(base_archive, rows, "ja", weapons),
             "zh": check_font(zh_archive, rows, "zh", weapons)}
    counts = Counter(row["rank"] for row in rows)
    distribution = {rank: dict(Counter(row["rarity"] for row in rows if row["rank"] == rank))
                    for rank in RANKS}
    report = {"base_common_sha256": BASE_ARC_HASH, "zh_common_sha256": ZH_ARC_HASH,
              "rarities_per_rank": distribution, "classes": dict(Counter(r["class"] for r in rows)),
              "fonts": fonts, "icon_ids": icon_ids, "head_definitions": PARTS[0][3],
              "named_definitions": len(parts[0]), "counts": dict(counts), "model_aliases": aliases[0],
              "part_aliases": aliases, "selectable_parts": [len(t) for t in parts],
              "excluded_empty_or_dummy": sorted(set(range(PARTS[0][3])) - set(parts[0])), "rows": rows}
    report["weapons"] = weapons
    report["weapon_counts"] = [len(w["entries"]) for w in weapons]
    report["armor_by_sex"] = []
    for sex in range(2):
        eligible = [r for r in rows if r["sex_mask"] & (1 << sex)]
        report["armor_by_sex"].append({"rows": len(eligible), "counts": dict(Counter(r["rank"] for r in eligible)),
            "parts": [sum(bool(r["ids"][i]) for r in eligible) for i in range(5)]})
    output.mkdir(parents=True, exist_ok=True)
    (output / "head_catalog.json").write_text(dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["constexpr CatalogEntry catalogEntries[] = {"]
    for row in rows:
        name = ", ".join("u" + dumps(row[k]) for k in ("display", "zh_display"))
        detail = ", ".join("{" + ", ".join("u" + dumps(t) if t else "nullptr" for t in row[k]) + "}"
                           for k in ("names", "zh_names"))
        ids = ", ".join(map(str, row["ids"]))
        initial = ord(initials(row["zh_name"])[0])
        lines.append(f'    {{{{{ids}}}, {row["rarity"]-1}, {initial}, {{{name}}}, {{{detail}}}}},')
    lines.append("};")
    emit_variants(lines, rows, weapons)
    first, offsets, labels = [0], [0], []
    for rank, band in zip(RANKS, BANDS, strict=True):
        first.append(first[-1] + len(band))
        for grade in band:
            assert distribution[rank][grade] >= len(CATALOG_NAMES)
            offsets.append(offsets[-1] + distribution[rank][grade])
            labels.append(tuple(rarity_line(rank, grade, locale) for locale in LOCALES))
    assert offsets[-1] == len(rows)
    for key, values in (("firstBand", first), ("partTypes", ARMOR_TYPES),
                        ("armorTables", [p[2] for p in PARTS]), ("armorCounts", [p[3] for p in PARTS])):
        lines.append("constexpr unsigned " + key + "[] = {" + ", ".join(map(str, values)) + "};")
    for key, pairs in (("rarityLabels", labels),):
        lines.append("constexpr const char16_t* " + key + "[][2] = {")
        lines.extend("    {" + ", ".join("u" + dumps(t) for t in pair) + "}," for pair in pairs)
        lines.append("};")
    for variable, pair in MESSAGES.items():
        lines.append(f"constexpr const char16_t* {variable}[] = {{" +
                     ", ".join("u" + dumps(text) for text in pair) + "};")
    lines.append("constexpr Byte catalogIconIds[] = {" + ", ".join(map(str, icon_ids)) + "};")
    for variable, keys in (("catalogGuideKeys", [CATALOG_GUIDE[k] for k in LOCALES]),
                           ("rowLabelKeys", [ROW_NODES[k][2] for k in LOCALES]),
                           ("weaponLabelKeys", [ROW_NODES[k][5] for k in LOCALES]),
                           ("editLabelKeys", [ROW_NODES[k][8] for k in LOCALES]),
                           ("rowBackgroundKeys", [ROW_NODES["ja"][i] for i in (0, 1, 3, 4, 6, 7)]),
                           ("catalogCursorKeys", CATALOG_CURSOR),
                           ("catalogTabKeys", CATALOG_TABS),
                           ("catalogHeaderKeys", CATALOG_HEADERS),
                           ("catalogNameKeys", CATALOG_NAMES), ("catalogEquippedKeys", CATALOG_EQUIPPED),
                           ("frameKeys", CATALOG_FRAME + CATALOG_FILLS),
                           ("stockGridKeys", STOCK_GRID_GROUPS + comparison)):
        lines.append(f"constexpr Word {variable}[] = {{" + ", ".join(f"0x{name_key(k):08x}u" for k in keys) + "};")
    lines.append(f"constexpr unsigned firstFill = {len(CATALOG_FRAME)};")
    lines.append(f"constexpr unsigned nameCapacity = {NAME_CAPACITY};")
    lines.append(f"constexpr float frameExtension = {PANEL_EXTENSION}.0f;")
    for variable, grid in (("catalogCellKeys", CATALOG_CELLS), ("catalogIconKeys", CATALOG_ICONS)):
        lines.append(f"constexpr Word {variable}[][5] = {{")
        lines.extend("    {" + ", ".join(f"0x{name_key(k):08x}u" for k in row) + "}," for row in grid)
        lines.append("};")
    lines.append(f"constexpr Word catalogRarityKey = 0x{name_key(CATALOG_RARITY):08x}u;")
    lines.append(f"constexpr Word catalogPanelKey = 0x{name_key(CATALOG_PANEL):08x}u;")
    lines.append(f"constexpr Word catalogFamilyKey = 0x{name_key(CATALOG_FAMILY):08x}u;")
    lines.append(f"constexpr Word catalogConfirmKey = 0x{name_key(CATALOG_CONFIRM):08x}u;")
    lines.append(f"constexpr Word catalogStatusKey = 0x{name_key(CATALOG_STATUS):08x}u;")
    (output / "catalog_entries.inc").write_text("\n".join(lines) + "\n", encoding="ascii")
    return report
