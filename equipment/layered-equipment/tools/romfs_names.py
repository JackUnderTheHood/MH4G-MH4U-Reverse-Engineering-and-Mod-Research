"""Export five independent name tables from the pinned western V1.0 inventory."""
import json
import re
import struct
from pathlib import Path

LOCALES = ("eng", "fre", "spa", "ger", "ita")
COUNT = 8468
# Constructor, open, size, read and release in each title's native resource API.
API = {
    "usa": (0xcfca8c,0x64c6b0,0x64c82c,0x64c714,0x64e68c),
    "eur": (0xcfcadc,0x64c6d8,0x64c854,0x64c73c,0x64e6b4)
}
GUARDS = (0xe92d4070,0xe92d41f0,0xe5d01008,0xe92d4010,0xe92d4010)
ITEM = r'u"(?:[^"\\]|\\.)*"'
GROUP = re.compile(r'\{\{'+','.join([ITEM]*5)+r'\}\}')


def paths():
    return [f"{loc}/data/tm5_names.dat" for loc in LOCALES]


def hash_words(data):
    assert len(data)%4 == 0
    result = 2166136261
    for (word,) in struct.iter_unpack("<I",data):
        result = ((result ^ word) * 16777619) & 0xffffffff
    return result


def pack(values, lang, *, expected_count=COUNT):
    if not 1 <= lang <= len(LOCALES) or expected_count <= 0 or len(values) != expected_count:
        raise ValueError("Invalid TM5N language or entry count")
    pool, positions, offsets = bytearray(), {}, []
    for name in values:
        if not name or "\0" in name:
            raise ValueError("TM5N names must be nonempty and contain no NUL")
        if name not in positions:
            positions[name] = len(pool)//2
            pool.extend((name+"\0").encode("utf-16le"))
        offsets.append(positions[name])
    pool.extend(bytes(-len(pool)%4))
    return struct.pack(f"<4sIII{expected_count}I", b"TM5N", 1, lang, expected_count, *offsets)+pool


def unpack(data, lang, *, expected_count=COUNT, expected_hash=None):
    """Read a standalone name table for offline checking of private output."""
    if expected_count <= 0 or not 1 <= lang <= len(LOCALES):
        raise ValueError("Invalid expected TM5N language or entry count")
    boundary = 16 + 4 * expected_count
    if len(data) <= boundary or len(data) % 4:
        raise ValueError("Invalid TM5N size or alignment")
    magic, version, locale, count = struct.unpack_from("<4sIII", data)
    if (magic, version, locale, count) != (b"TM5N", 1, lang, expected_count):
        raise ValueError("Unexpected TM5N header")
    if expected_hash is not None and hash_words(data) != expected_hash:
        raise ValueError("TM5N checksum differs from the expected hash")
    pool = data[boundary:]
    if pool[-2:] != b"\0\0":
        raise ValueError("TM5N pool is not terminated")
    names = []
    decoded = {}
    for offset in struct.unpack_from(f"<{count}I", data, 16):
        start = offset * 2
        if start >= len(pool) or pool[start:start + 2] == b"\0\0" or (start and pool[start - 2:start] != b"\0\0"):
            raise ValueError("TM5N offset does not identify a string start")
        if offset not in decoded:
            end = start
            while end < len(pool) and pool[end:end + 2] != b"\0\0":
                end += 2
            decoded[offset] = pool[start:end].decode("utf-16le")
        names.append(decoded[offset])
    return names


def export(src, *, expected_count=COUNT):
    rows = []
    def substitute(match):
        rows.append([json.loads(item[1:]) for item in re.findall(ITEM, match[0])])
        return "{{"+str(len(rows))+"}}"
    reduced = GROUP.sub(substitute,src)
    if len(rows) != expected_count or not all(len(row) == 5 for row in rows) or 'u"' in reduced:
        raise ValueError("Unexpected localized inventory declaration")
    decl = "struct Names { const char16_t* text[5]; };"
    assert reduced.count(decl)==1
    reduced = reduced.replace(decl,'#include "catalog_reader.inc"\nstruct Names { NameRef text; };')
    files = {key: pack([row[i] for row in rows], i+1, expected_count=expected_count) for i,key in enumerate(paths())}
    for i, data in enumerate(files.values(), 1):
        if unpack(data, i, expected_count=expected_count, expected_hash=hash_words(data)) != [row[i-1] for row in rows]:
            raise ValueError("TM5N language readback differs from the source inventory")
    return reduced, files


def render_reader(region, code, files):
    api = API[region]
    for addr,word in zip(api,GUARDS):
        assert struct.unpack_from("<I",code,addr-0x100000)[0]==word
    slots = ",\n".join(f'    {{"{p}", {len(b)}u, 0x{hash_words(b):08x}u}}' for p,b in files.items())
    definitions = {
        "@COUNT@":str(COUNT), "@MAX@":str(max(map(len,files.values()))),
        "@FILES@":slots, "@API@":", ".join(f"0x{x:08x}u" for x in api),
        "@GUARDS@":", ".join(f"0x{x:08x}u" for x in GUARDS)
    }
    text = Path(__file__).with_name("catalog_reader.inc.in").read_text("utf8")
    for key,val in definitions.items():
        assert key in text
        text = text.replace(key,val)
    assert "@" not in text
    return text


def install(region, stage, code):
    source = stage / "source"
    inventory = source / "inventory.inc"
    reduced, files = export(inventory.read_text("utf8"))
    reader = render_reader(region, code, files)
    inventory.write_bytes(reduced.encode())
    (source/"catalog_reader.inc").write_bytes(reader.encode())
    box = source / "box.hpp"
    src = box.read_text("utf8")
    marker = "    const unsigned row = menu[7];\n    Open(closeNativePage, lobby, menu);"
    assert src.count(marker)==1
    src = src.replace(marker, '''    // Keep the native appearance menu intact when the optional files are missing.
    if (!Western::LoadEquipmentNames(language)) {
        DrawText(menu[7] ? appearance.weaponLabel : appearance.label, Western::CatalogError(language));
        return true;
    }
    DrawText(appearance.label, Message(Msg::pageTitle));
    DrawText(appearance.weaponLabel, Message(Msg::weaponTitle));
''' + marker)
    box.write_bytes(src.encode())
    return files


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Validate a local TM5N equipment name table")
    parser.add_argument("file", type=Path)
    parser.add_argument("--language", choices=LOCALES, required=True)
    parser.add_argument("--entries", type=int, default=COUNT)
    parser.add_argument("--hash", type=lambda value: int(value, 0), help="Expected native word hash (hex or decimal)")
    args = parser.parse_args()
    data = args.file.read_bytes()
    names = unpack(data, LOCALES.index(args.language) + 1, expected_count=args.entries, expected_hash=args.hash)
    print(json.dumps({"entries": len(names), "language": args.language, "bytes": len(data),
                      "native_word_hash": f"0x{hash_words(data):08x}"}, indent=2))


if __name__ == "__main__":
    main()
