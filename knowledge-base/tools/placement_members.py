"""Check quest rows, placement keys and EMD coordinates. Export counts and controls only."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import struct

from check_vft import TRANSFER as transfer, title_reader
import enemy_parameters as ep
from native_index import ROOT, records, require
import placement_probes as pp
from quest_members import groups
from replay_native import u32
from stock_flow import REGIONS
from verify_ports import images

OUT = ROOT/"formats/placement-totals.json"
QUESTS = ROOT/"formats/quest-placements.tsv"
EMD = ROOT/"formats/placement-vectors.tsv"
QCOL = "archive quest stage waves large invasion phase0 phase1 phase2 small_unique small_shared repeated_id".split()
ECOL = "parameter scenes rooms vectors defaults matched no_room".split()


def word(d,p):
    require(0<=p<=len(d)-4,"Placement offset")
    return struct.unpack_from("<I",d,p)[0]


def vector(d,p):
    require(0<=p and p%4==0 and p+12<=len(d) and
            all(math.isfinite(v) for v in struct.unpack_from("<3f",d,p)),"Position span")
    return d[p:p+12]


def offsets(data,begin,end,limit):
    require(200<=begin<end<=len(data) and begin%4==0,"Quest directory start")
    for k in range(limit+1):
        at = begin+k*4
        require(at+4<=end,"Unterminated quest directory")
        item = word(data,at)
        if not item:
            return
        require(k<limit and item%4==0 and 200<=item<begin,"Invalid earlier offset")
        yield item
    raise ValueError("Excess pointers")


def actors(data,p,end,stride,limit):
    require(200<=p and p%4==0 and p<end<=len(data),"Actor range")
    for i in range(limit+1):
        require(p+4<=end,"Missing actor terminator")
        key = word(data,p)
        if key==0xFFFFFFFF:
            return
        require(key<124 and p+stride<=end and i<limit,"Invalid actor row")
        vector(data,p+16)
        yield p
        p += stride
    raise ValueError("Excess actors")


@dataclass(frozen=True)
class Placement:
    quest: int
    stage: int
    waves: tuple
    invasion: tuple
    phases: tuple

    def shape(self,data):
        return tuple(tuple(data[p:p+40] for p in rows) for rows in (*self.waves,self.invasion,*self.phases))


def read_quest(data):
    g = groups(data)
    require(sum(map(len,g.lanes))<=5,"Unsupported large row count")
    for a,lane in zip(g.offsets,g.lanes):
        require(tuple(actors(data,a,g.table,40,2))==lane,"Large rows")
    keys = list(offsets(data,g.lower,min(g.offsets),3))
    require(len(keys)==3,"Expected three phases")
    phases = []
    for origin in keys:
        clusters = tuple(offsets(data,origin,g.lower,32))
        rows = tuple(p for c in clusters for p in actors(data,c,min(keys),40,128))
        require(len(rows)<=128 and len(set(rows))==len(rows),"Small phase overflow or alias inside phase")
        phases.append(rows)
    invasion = tuple(actors(data,g.upper+4,len(data),44,8))
    return Placement(g.quest,g.stage,g.lanes,invasion,tuple(phases))


def numbered(titles,reg):
    game = title_reader().Game(titles,reg)
    hashes = {r["route"]:r["archive_sha256"] for r in records(ROOT/"formats/terrain.tsv") if r["region"]==reg}
    for name,n in transfer.QUESTS.items():
        data = game.get(transfer.romfs_key(reg.upper(),name))
        require(hashlib.sha256(data).hexdigest()==hashes[name],"Quest archive revision")
        archive = transfer.parse_arc(data)
        require(len(archive)==n,"Quest archive size")
        for (label,kind),member in sorted(archive.items()):
            require(kind==transfer.QUEST_TYPE,"Quest member class")
            layout = read_quest(member)
            require(layout.quest==int(label[-5:]),"Quest name and ID")
            yield name,layout,member


def scene_rows(data,start,stride):
    if not start:
        return
    require(192<=start<len(data) and start%4==0,"EMD list")
    used = set()
    for p in range(start,len(data),stride):
        if data[p]==255:
            return
        require(p+stride<=len(data) and data[p] not in used,"Duplicate or incomplete EMD key")
        used.add(data[p])
        yield p
    raise ValueError("Missing EMD terminator")


def coordinates(d):
    """Return file positions for private reads and the pointer cells used by the tests."""
    require(192<=len(d)<=0x20000 and d[:8]==b"emd\0\1\0\0\0","EMD type")
    links = {}
    locations = {}
    defaults = {}
    def follow(at):
        value = word(d,at)
        if value:
            require(192<=value<len(d) and value%4==0,"EMD pointer range")
            links[at] = value
        return value
    for scene in scene_rows(d,follow(0x48),8):
        for room in scene_rows(d,follow(scene+4),16):
            size = d[room+1]
            head = follow(room+4)
            require(head and size>0 and head+size*12<=len(d),"Position storage")
            slots = tuple(head+12*i for i in range(size))
            for p in slots:
                vector(d,p)
            locations[d[scene],d[room]] = slots
    base = follow(0x4C)
    if base:
        for scene in scene_rows(d,follow(base+8),8):
            p = follow(scene+4)
            if p:
                while True:
                    require(p+2<=len(d),"Missing default terminator")
                    index,room = d[p:p+2]
                    if room==255:
                        break
                    tag = d[scene],room
                    require(tag not in defaults and ((tag not in locations and index==0) or
                            index<len(locations.get(tag,()))),"Invalid default")
                    defaults[tag] = index
                    p += 2
    return links,locations,defaults


def check_vectors(m,pairs):
    out = []
    for key,(d,_) in sorted(pairs.items()):
        m.reset()
        links,locs,presets = coordinates(d)
        m.put(pp.TABLE+key*4,u32(pp.TABLE+512))
        m.put(pp.TABLE+512,u32(pp.META+8))
        m.put(pp.S+0x1C0,bytes([key]))
        m.put(pp.META,d)
        for field,dest in links.items():
            m.put(pp.META+field,u32(pp.META+dest))
        for (stage,area),items in locs.items():
            require(stage!=13,"Use a separate scene thirteen fixture")
            m.put(pp.CTX+0xC8C,u32(stage))
            m.put(pp.S+0x14B,bytes([stage]))
            for idx,p in enumerate(items):
                m.put(pp.DEST,b"\xcd"*16)
                m.invoke(16188,pp.O,area*256+idx,pp.DEST)
                require(m.get(pp.DEST,16)==vector(d,p)+bytes(4),"Indexed slot or zero tail")
        unresolved = 0
        for tag,idx in presets.items():
            stage,area = tag
            require(stage!=13,"Separate default scene")
            m.put(pp.CTX+0xC8C,u32(stage))
            m.put(pp.S+0x14B,bytes([stage]))
            m.put(pp.DEST,b"\xcd"*16)
            result = m.invoke(16328,pp.O,area,pp.DEST)
            expect = vector(d,locs[tag][idx]) if tag in locs else bytes(12)
            require(result==1 and m.row[13505] in m.trace and
                    m.get(pp.DEST,16)==expect+bytes(4),"Default slot mismatch")
            packet = pp.fixture(key,area,7)[8:]
            require(m.enter(key,9,packet)==expect,"Override failed to consume default")
            unresolved += tag not in locs
        out.append((key,len({a for a,b in locs}),len(locs),sum(map(len,locs.values())),len(presets),
                    len(presets)-unresolved,unresolved))
    return out


def check_rows(m,item,d):
    from placement_probes import QUEST, CTX, S, O, SESSION, DATA
    require(len(d)<=0x80000,"Quest span")
    m.reset()
    m.put(DATA,d)
    m.put(CTX+0xC8C,u32(item.stage))
    m.put(S+0x14B,bytes([item.stage]))
    # Use the same known quest-parameter branch for all supplied rows.
    groups_in = tuple((n,k,p) for n,wave in enumerate(item.waves) for k,p in enumerate(wave))
    for wave,lane,pos in (*groups_in,*((0,0,p) for p in item.invasion)):
        m.put(QUEST+0xAD0E,bytes([wave]))
        m.invoke(14053,QUEST,DATA+pos,lane,admit=True)
        kind,packet,identity,sp = m.recorded
        expected = 10*wave+lane
        loc = QUEST+0xAC90+16*(sum(map(len,item.waves[:wave]))+lane)
        require(identity==expected and m.word(loc+8)==DATA+pos and kind==word(d,pos) and
                packet[1:]==d[pos+9:pos+40] and packet[0]==(50+expected if 13<=kind<=16 else d[pos+8])
                and sp==(-104 if m.jp else -96),"Large row to factory")
        require(m.enter(kind,identity,packet)==vector(d,pos+16),"Large row to actor")
    for n,phase in enumerate(item.phases):
        m.clear_pool()
        m.put(QUEST+0xAD0C,bytes([n]))
        m.invoke(14054,QUEST,n,0)
        require(m.word(QUEST+0x9858+4*n)==len(phase),"Small count after registration")
        for i,pos in enumerate(phase):
            loc = QUEST+0x8058+2048*n+16*i
            tag = 10000+n*100+i
            r = m.pool+i*128
            require(m.word(loc+8)==DATA+pos and m.word(loc)==tag and m.word(loc+12)==r,
                    "Small table order")
            m.invoke(13553,SESSION,r,admit=True)
            kind,packet,identity,sp = m.recorded
            require(kind==word(d,pos) and identity==tag and sp==-56 and packet[:6]==d[pos+8:pos+14] and
                    packet[7:]==d[pos+15:pos+40] and m.get(r+76,1)==b"\1" and
                    m.row[13834] in m.trace,"Scheduled row to factory")
            require(m.enter(kind,tag,packet)==vector(d,pos+16),"Small row to actor")


def check_quests(m,books):
    ids = Counter(b.quest for name,b,d in books)
    rows,seen = [],{}
    for name,item,d in books:
        require(item.quest not in seen or seen[item.quest]==d,"Different payloads for a shared quest")
        seen[item.quest] = d
        check_rows(m,item,d)
        frequencies = Counter(p for phase in item.phases for p in phase)
        rows.append((name,item.quest,item.stage,len(item.waves),sum(map(len,item.waves)),len(item.invasion),
                     *map(len,item.phases),len(frequencies),sum(n>1 for n in frequencies.values()),
                     int(ids[item.quest]>1)))
    return rows


def totals(quest,emd):
    require(len({(r["archive"],r["quest"]) for r in quest})==len(quest)==508,"Quest key coverage")
    ids = Counter(r["quest"] for r in quest)
    require(max(ids.values())==2 and all(int(r["repeated_id"])==(ids[r["quest"]]>1)
            for r in quest),"Cross-archive repeats")
    require(len({r["parameter"] for r in emd})==len(emd)==110,"Placement keys")
    q = {k:sum(int(r[k]) for r in quest) for k in QCOL[3:-1]}
    e = {k:sum(int(r[k]) for r in emd) for k in ECOL[1:]}
    q["small_references"] = sum(q["phase"+str(n)] for n in range(3))
    q["max_phase"] = max(int(r[k]) for r in quest for k in ("phase0","phase1","phase2"))
    q["members"] = len(quest)
    q["ids"] = len(ids)
    q["shared_ids"] = sum(n>1 for n in ids.values())
    require(all(int(r["defaults"])==int(r["no_room"])+int(r["matched"]) for r in emd),"EMD split")
    require(all(int(r["small_shared"])<=int(r["small_unique"]) and int(r["small_unique"])<=
            sum(int(r["phase"+str(i)]) for i in range(3)) for r in quest),"Phase sharing")
    calls = {14053:q["large"]+q["invasion"],14054:3*q["members"],13553:q["small_references"],
             15943:q["large"]+q["invasion"]+q["small_references"]+e["defaults"],
             16188:e["vectors"],16328:e["defaults"]}
    return dict(quests=q,coordinates=e,calls_per_region={str(i):n for i,n in calls.items()},
                regions=list(REGIONS),total_calls=sum(calls.values())*len(REGIONS))


def survey(titles,programs):
    starts = pp.lookup(programs)
    previous = None
    for reg in REGIONS:
        m = pp.Placement(programs[reg],reg,starts[reg])
        books = list(numbered(titles,reg))
        pairs = ep.paired(titles,reg)
        quests = check_quests(m,books)
        emd = check_vectors(m,pairs)
        info = totals([dict(zip(QCOL,v,strict=True)) for v in quests],
                      [dict(zip(ECOL,v,strict=True)) for v in emd])
        require({str(i):n for i,n in m.summary.items()}==info["calls_per_region"],"Placement CPU coverage")
        current = quests,emd,pairs,[(n,b.quest,b.shape(d)) for n,b,d in books]
        require(previous is None or current==previous,"Regional placement data or selector change")
        previous = current
    return {QUESTS:ep.render(QCOL,quests),EMD:ep.render(ECOL,emd),
            OUT:(json.dumps(info,indent=2,sort_keys=True)+"\n").encode()}


def check():
    q,e = list(records(QUESTS)),list(records(EMD))
    require(list(q[0])==QCOL and list(e[0])==ECOL,"Placement headers")
    cfg = totals(q,e)
    require(cfg==json.loads(OUT.read_text(encoding="utf-8")),"Placement totals")
    return cfg


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path)
    p.add_argument("--titles",type=Path)
    a = p.parse_args()
    require(bool(a.config)==bool(a.titles),"Supply both private inputs or neither")
    if a.config:
        for file,expected in survey(a.titles,images(a.config)).items():
            require(file.read_bytes()==expected,"Placement result drift at "+file.name)
    print(json.dumps(dict(check(),replayed=bool(a.config)),sort_keys=True))


if __name__=="__main__":
    main()
