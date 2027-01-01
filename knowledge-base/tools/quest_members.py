"""Audit v005 quest groups in the two numbered stock archives and compare VFT1 edits."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from native_index import ROOT, records, require, file_hash
from mod_formats import vft


@dataclass(frozen=True)
class Groups:
    quest: int
    stage: int
    gate: int
    lower: int
    table: int
    upper: int
    offsets: tuple[int,...]
    lanes: tuple[tuple[int,...],...]


def groups(blob):
    """A conservative reader for quest00 and quest01. Reject unfamiliar layouts."""
    def word(at):
        return struct.unpack_from("<I",blob,at)[0]
    require(len(blob)>=0xC8 and word(0)==0xA0 and blob[4:8]==b"v005","Expected a v005 member")
    table,lower,upper = struct.unpack_from("<III",blob,0x28)
    require(not ((table|lower|upper)&3) and 0xC8<=lower<table<upper<=len(blob),"Invalid region bounds")
    offsets = []
    for i in range(5):
        p = table+4*i
        require(p+4<=upper,"Missing group terminator")
        offset = word(p)
        if offset==0:
            break
        require(lower<=offset and offset%4==0 and offset+40<=table and
                (not offsets or offset>offsets[-1]),"Group directory out of order")
        offsets.append(offset)
    else:
        raise ValueError("No zero in the supported directory window")
    require(offsets,"No initial group")
    lanes = []
    for start,end in zip(offsets,offsets[1:]+[table]):
        found = []
        for i in range(3):
            p = start+40*i
            require(p+40<=end,"Truncated group or missing terminator")
            if word(p)==0xFFFFFFFF:
                break
            found.append(p)
        else:
            raise ValueError("No terminator after the two supported entries")
        lanes.append(tuple(found))
    return Groups(word(0xC0)&65535,blob[0xC4],struct.unpack_from("<b",blob,0x8C)[0],
                  lower,table,upper,tuple(offsets),tuple(lanes))


def zone(layout,position):
    for group in layout.lanes:
        for p in group:
            if p<=position<p+40:
                return f"lane_{position-p:02x}"
    if position<layout.lower:
        return "early"
    if position>=layout.upper:
        return "late"
    return "other"


HEADER = ("region route members groups empty one two max_groups flag0 flag1 flag2 listed "
          "early lane_10 lane_14 lane_18 late other").split()
SAVED = ROOT/"formats/quest-groups.tsv"


def audit(titles,packages):
    from check_vft import TRANSFER as t, title_reader
    from collections import Counter
    pins = {r["package_sha256"]:r for r in records(ROOT/"regional/packages-128.tsv")}
    selected = {file_hash(p):p for p in packages}
    require(len(selected)==len(pins)==len(packages)==6 and pins.keys()==selected.keys(),
            "Expected the six standalone v1.2.8 ZIPs")
    game = title_reader()
    outputs = []
    joined = {}
    for row in records(ROOT/"formats/terrain.tsv"):
        reg,route = row["region"],row["route"]
        if (reg,route) in joined:
            continue
        digests = [k for k,r in pins.items() if r["region"]==reg]
        source = game.Game(titles,reg).get(t.romfs_key(reg.upper(),route))
        require(hashlib.sha256(source).hexdigest()==row["archive_sha256"],"Archive digest")
        files = t.parse_arc(source)
        tables = []
        for k in digests:
            with ZipFile(selected[k]) as z:
                paths = [f for f in z.infolist() if f.filename.lower().endswith("/"+route+".vft")]
                require(len(paths)==1 and paths[0].file_size==int(row["bytes"]),"Need one VFT file")
                tables.append(z.read(paths[0]))
        require(len(tables)==2 and tables[0]==tables[1] and
                hashlib.sha256(tables[0]).hexdigest()==row["table_sha256"],"Package agreement")
        changes = vft(tables[0])
        shapes = {}
        c = Counter()
        for (name,kind),blob in files.items():
            g = groups(blob)
            key = g.quest
            require(kind==t.QUEST_TYPE and key==int(name[-5:]) and key not in shapes,
                    "Unexpected member type or identity")
            spans = tuple(len(group) for group in g.lanes)
            c["members"] += 1
            c["groups"] += len(spans)
            c["max_groups"] = max(len(spans),c["max_groups"])
            c[f"flag{g.gate}"] += 1
            c.update(("empty","one","two")[n] for n in spans)
            zones = []
            if key in changes:
                c["listed"] += 1
                item = changes[key]
                edited = t.apply_quest_record(blob,item,True)
                require(edited!=blob and groups(edited)==g,"Group layout changed")
                zones = [zone(g,pos) for pos,before,after in item["edits"]]
                c.update(zones)
            shapes[key] = g.stage,g.gate,spans,tuple(zones)
        require(all(k in HEADER for k in c) and c["members"]==int(row["members"]) and
                c["listed"]==len(changes) and sum(c[k] for k in HEADER[12:])==int(row["edits"]),
                "Quest group census")
        joined[reg,route] = shapes
        outputs.append((reg,route,*(c[k] for k in HEADER[2:])))
    for route in t.QUESTS:
        require(joined["jpn",route]==joined["usa",route]==joined["eur",route],"Regional shape drift")
    return sorted(outputs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path,required=True)
    p.add_argument("--packages",type=Path,nargs=6,required=True,metavar="ZIP")
    a = p.parse_args()
    data = audit(a.titles,a.packages)
    with SAVED.open(encoding="utf8") as f:
        require(list(csv.reader(f,delimiter="\t"))==[HEADER]+[list(map(str,r)) for r in data],
                "Quest group report changed")
    print(json.dumps(dict(members=sum(r[2] for r in data),groups=sum(r[3] for r in data))))


if __name__=="__main__":
    main()
