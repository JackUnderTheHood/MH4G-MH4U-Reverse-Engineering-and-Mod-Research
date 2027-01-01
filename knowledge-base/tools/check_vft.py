"""Compare all routed VFT1 tables with effective stock quest members. Never extract a ZIP."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
from zipfile import ZipFile

import mod_formats as codec
from native_index import ROOT, file_hash, require
from resource_survey import title_reader


def terrain():
    spec = importlib.util.spec_from_file_location("terrain_transfer",ROOT.parent/"terrain/shared/transfer.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def encode(rows):
    data = bytearray(struct.pack("<4sI",b"VFT1",len(rows)))
    for key,row in rows.items():
        edits = row["edits"]
        data.extend(codec.VFT_RECORD.pack(key,row["stage"],row["length"],*row["headers"],len(edits)))
        for values in edits:
            data.extend(codec.VFT_EDIT.pack(*values))
    return bytes(data)


def check(route,zip_path,members):
    with ZipFile(zip_path) as archive:
        entries = [f for f in archive.infolist() if f.filename.lower().endswith("/"+route+".vft")]
        require(len(entries) == 1 and 8 <= entries[0].file_size < 0x8800,"Missing or ambiguous VFT1")
        data = archive.read(entries[0])
    rows = codec.vft(data)
    require(encode(rows) == data,"VFT1 encoding changed")
    total = 0
    for key,row in rows.items():
        src = members[key]
        on = TRANSFER.apply_quest_record(src,row,True)
        require(on != src and TRANSFER.apply_quest_record(on,row,True) == on and
                TRANSFER.apply_quest_record(on,row,False) == src,"Quest check failed")
        total += len(row["edits"])
    return len(data),len(rows),total,hashlib.sha256(data).hexdigest()


TRANSFER = terrain()


def verify(titles,packages):
    with (ROOT/"regional/packages-128.tsv").open(encoding="utf8") as f:
        pins = list(csv.DictReader(f,delimiter="\t"))
    by_digest = {file_hash(path):path for path in packages}
    require(len(pins) == len(packages) == len(by_digest) == 6 and
            set(by_digest) == {row["package_sha256"] for row in pins},"Need all six reference ZIPs")
    romfs = title_reader()
    results = []
    for region in ("jpn","usa","eur"):
        game = romfs.Game(titles,region)
        for route,count in TRANSFER.QUESTS.items():
            raw = game.get(TRANSFER.romfs_key(region.upper(),route))
            entries = TRANSFER.parse_arc(raw)
            lookup = {int(k[-5:]):b for (k,t),b in entries.items() if t == TRANSFER.QUEST_TYPE}
            require(len(lookup) == len(entries) == count,"Unexpected quest archive")
            digest = hashlib.sha256(raw).hexdigest()
            for row in pins:
                if row["region"] == region:
                    result = check(route,by_digest[row["package_sha256"]],lookup)
                    results.append((region,row["platform"],route,count,*result,digest))
    return sorted(results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path,required=True)
    p.add_argument("--packages",type=Path,nargs=6,required=True,metavar="ZIP")
    p.add_argument("--json",action="store_true")
    args = p.parse_args()
    found = verify(args.titles,args.packages)
    with (ROOT/"formats/terrain.tsv").open(encoding="utf8") as f:
        rows = list(csv.reader(f,delimiter="\t"))
    require(rows[1:] == [[str(c) for c in r] for r in found],"VFT1 verification mismatch")
    if args.json:
        print(json.dumps([dict(zip(rows[0],r)) for r in found]))
    else:
        print(f"Verified {len(found)} VFT1 streams and {sum(r[5] for r in found)} reversible quest rows.")


if __name__ == "__main__":
    main()
