"""Generate the private v1.2.8 Mandarin tables from the user's Japanese equipment catalog."""
from __future__ import annotations

import argparse
from collections import defaultdict
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import unicodedata


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RULES = HERE / "pinyin-rules.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def latin(chars):
    """Match the original offline Windows ICU Han-Latin pass on isolated BMP characters."""
    if os.name != "nt" or ct.sizeof(ct.c_wchar) != 2:
        raise ValueError("Generate the tables on Windows with system ICU or supply the two pinned outputs")
    dll = ct.WinDLL("icu.dll", winmode=0x800)
    integer = ct.c_int32
    ptr = ct.POINTER(integer)
    open_tr = dll.utrans_openU
    open_tr.argtypes = (ct.c_wchar_p, integer, integer, ct.c_wchar_p, integer, ct.c_void_p, ptr)
    open_tr.restype = ct.c_void_p
    transform = dll.utrans_transUChars
    transform.argtypes = (ct.c_void_p, ct.POINTER(ct.c_wchar), ptr, integer, integer, ptr, ptr)
    transform.restype = None
    dll.utrans_close.argtypes = (ct.c_void_p,)
    dll.utrans_close.restype = None
    status = integer()
    handle = open_tr("Han-Latin", -1, 0, None, 0, None, ct.byref(status))
    require(handle and status.value <= 0, "System ICU cannot open Han-Latin")
    codes = {}
    try:
        for start in range(0, len(chars), 400):
            group = chars[start:start+400]
            source = "\n".join(group)
            buf = ct.create_unicode_buffer(source, len(source)*12+64)
            length, end = integer(len(source)), integer(len(source))
            transform(handle, buf, ct.byref(length), len(buf), 0, ct.byref(end), ct.byref(status))
            require(status.value <= 0, "System ICU conversion failed")
            for ch, value in zip(group, buf.value.upper().split("\n"), strict=True):
                text = unicodedata.normalize("NFD", value).replace("U\u0308", "V")
                key = text.encode("ascii", "ignore").decode().strip()
                if key.isalpha() and len(key) <= 6:
                    codes[ch] = key
    finally:
        dll.utrans_close(handle)
    return codes


def entries(catalog, rules):
    """Read only the two existing catalog sections, names and stored initials."""
    def table(name):
        return catalog.split(name+"[] = {", 1)[1].split("};", 1)[0].strip()

    def values(name):
        return list(map(int, re.findall(r"\d+", table(name))))

    tails = bytes(values("initialTails"))
    data = {}
    for label, name in (("Armor", "catalogEntries"), ("Weapon", "weaponEntries")):
        rows = []
        for line, start in zip(table(name).splitlines(), values(label.lower()+"Initials"), strict=True):
            words = re.findall(r'u("(?:[^"\\]|\\.)*")', line)
            first = int(re.findall(r"\d+", line.partition('u"')[0])[-1])
            initials = chr(first) + tails[start:].split(b"\0", 1)[0].decode("ascii")
            text = unicodedata.normalize("NFKC", json.loads(words[1])).upper()
            han = "".join(c for c in text if 0x3400 <= ord(c) <= 0x9FFF)
            if label == "Armor":
                for suffix in rules["suffixes"]:
                    if len(han) > len(initials):
                        han = han.removesuffix(suffix)
            rows.append((initials, han))
        data[label] = rows
    return data


def index(rows, codes, rules):
    pool = bytearray()
    offsets = {}
    arrays = {}
    for label, entries_for_class in rows.items():
        values = []
        for initials, han in entries_for_class:
            if initials in {"EX", "GMH"} and han in ("", rules["suffixes"][1]):
                han = ""
            require(not han or len(han) == len(initials), "Unexpected search key length")
            words = [rules["readings"].get(c+initial, codes[c]) for c, initial in zip(han, initials)]
            require(not han or "".join(s[0] for s in words) == initials, "Spelling conflicts with initials")
            full = "".join(s.title() for s in words) or initials
            if full not in offsets:
                offsets[full] = len(pool)
                pool.extend(full.encode("ascii")+b"\0")
            values.append(offsets[full])
        arrays[label] = values
    require(len(pool) < 65536, "Search pool exceeds 16-bit offsets")
    return bytes(pool), arrays


def key(s):
    v = 0
    for c in s:
        require("A" <= c <= "Z", "Use uppercase syllables")
        v = 27*v + ord(c) - 64
    return v


def groups(chars, codes, rules):
    buckets = defaultdict(list)
    for ch in dict.fromkeys(rules["priority"] + "".join(chars)):
        if ch in codes:
            for reading in dict.fromkeys([codes[ch], *rules["alternates"].get(ch, [])]):
                buckets[reading].append(ch)
    for reading, lead in rules["first"].items():
        if reading in buckets:
            current = buckets[reading]
            buckets[reading] = list(dict.fromkeys([c for c in lead if c in current] + current))
    return buckets


def lines(items):
    return ",\n".join(",".join(map(str, items[i:i+28])) for i in range(0, len(items), 28))


def check_word(data):
    value = 2166136261
    for b in data:
        value = ((value ^ b) * 16777619) & 0xFFFFFFFF
    return value

def generate(data):
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    require(sha256(data).hexdigest() == rules["catalog"], "Start with the pinned Japanese base catalog")
    rows = entries(data.decode("utf-8"), rules)
    raw = bytes(v for hi in range(0xB0, 0xF8) for lo in range(0xA1, 0xFF) for v in (hi, lo))
    # Decode pairs separately. One undefined pair must not shift the next one.
    chars = list("".join(raw[i:i+2].decode("gb2312", "ignore") for i in range(0, len(raw), 2)))
    require(len(chars) == 6763, "Unexpected GB2312 repertoire")
    extras = {ch for entries_for_class in rows.values() for _, han in entries_for_class for ch in han}
    chars += sorted(extras.difference(chars))
    codes = latin(chars)
    pool, arrays = index(rows, codes, rules)
    buckets = groups(chars, codes, rules)
    text = "static constexpr char completePinyin[]={\n" + lines(pool) + "\n};\n"
    binary = bytearray(pool)
    for label, offsets in arrays.items():
        text += "static constexpr std::uint16_t "+label+"Pinyin[]={\n"+lines(offsets)+"\n};\n"
        binary.extend(struct.pack("<%dH" % len(offsets), *offsets))
    require(check_word(binary) == rules["search_word"], "Search check word differs")
    alphabet, ranges, binary = [], [], bytearray()
    for spelling in sorted(buckets, key=key):
        values = buckets[spelling]
        triple = (key(spelling), len(alphabet), len(values))
        binary.extend(struct.pack("<IHH", *triple))
        ranges.append("{%du,%d,%d}" % triple)
        alphabet.extend(values)
    require(set(alphabet) == set(chars) and len(alphabet) < 65536, "Missing or excessive character rows")
    binary.extend("".join(alphabet).encode("utf-16le"))
    require(check_word(binary) == rules["compose_word"], "Composition check word differs")
    compose = "static constexpr struct Tone5 { unsigned key; unsigned short base,count; } tones[]={\n"
    compose += lines(ranges) + "\n};\nstatic constexpr char16_t characters[]={\n"
    compose += lines(list(map(ord, alphabet))) + "\n};\n"
    return verify({"pinyin-search.inc": text.encode("ascii"), "pinyin-compose.inc": compose.encode("ascii")})


def verify(files):
    expected = json.loads(RULES.read_text(encoding="utf-8"))["tables"]
    require(set(files) == set(expected), "Need the search and composition tables")
    for name, data in files.items():
        require(sha256(data).hexdigest() == expected[name], f"{name} differs from the release")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    require(not out.is_relative_to(ROOT) and not out.exists(), "Choose a new private directory")
    tables = generate(args.catalog.read_bytes())
    out.mkdir(parents=True)
    for name, data in tables.items():
        with (out/name).open("xb") as stream:
            stream.write(data)
        print(name, len(data), sha256(data).hexdigest())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"full_pinyin: {error}") from error
