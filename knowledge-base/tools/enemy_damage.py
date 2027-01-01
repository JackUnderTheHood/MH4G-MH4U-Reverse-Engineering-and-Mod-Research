"""Check monster body, hitzone, part and status tables against the three stock programs.

All data stays in memory. Only aggregate counts are exported.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path
import struct

from contact_rules import body_gate
from damage_math import fold,merge
import enemy_parameters as ep
from family_probes import old
from geometry_probes import ACTOR,STATE,DEFENSE,HIT,f32
from hitzone_probes import EXTRA,PARAM,ZONE,half
from native_index import require
import placement_members as pm
from replay_native import h16,u32
from resolver_probes import INFO
from roster_probes import byte,put
import setup_probes as prep
from status_probes import Status,TICK,BLAST,lookup
from stock_flow import REGIONS
from verify_ports import images

OUT = ep.PREFIX/"enemy-damage.json"
BODY = struct.Struct("<5h3H7f")
PIECE = struct.Struct("<HHBBhBB")
STATUS = struct.Struct("<8h")


@dataclass
class Profile:
    fixed: dict
    tuned: dict
    sections: tuple
    exceptions: tuple
    hp: int
    pieces: tuple
    columns: tuple
    poison: tuple
    blast: tuple


def parse(d,t):
    require(len(d)>=192 and d[:4]==b"emd\0" and ep.word(d,4)==1 and not ep.word(d,188),"EMD header")
    require(len(t)>=160 and t[:4]==b"etd\0" and ep.word(t,4)==1,"ETD header")
    fixed,tuned = {},{}
    start = ep.pointer(d,fixed,32,44,False,192)
    end = ep.pointer(d,fixed,36,4,True,192)
    limit = min(v for v in (ep.pointer(d,fixed,k,4,k!=52,192) for k in (40,44,52)) if v)
    require(not end or start<=end<limit,"Second list position")
    end = limit
    require(start<end and (end-start)%44==0,"Body directory span")
    sections = []
    bucket = []
    for p in range(start,end,44):
        r = BODY.unpack_from(d,p)
        if r[0]==-1:
            require(len(bucket)<=256 and len(sections)<2,"Body section")
            sections.append(tuple(bucket))
            bucket = []
        else:
            require(all(0<=v<=255 for v in r[:2]) and 0<=r[2]<=2 and 0<=r[3]<8 and 0<=r[4]<8 and
                    all(math.isfinite(v) for v in r[8:]) and r[8]>0,"Body row")
            bucket.append(p)
    require(sections and not bucket,"Unterminated body table")
    second = fixed[36]
    if not second:
        require(len(sections)==1,"Unreferenced body list")
    else:
        require(len(sections)==2,"Missing second list")
        p = start+44*(len(sections[0])+1)
        if second==start:
            require(d[start:p]==d[p:end],"Alias without matching second copy")
        else:
            require(p==second,"Second list does not follow first")
    exceptions = []
    p = ep.pointer(d,fixed,64,1,True,192)
    while p and d[p]!=255:
        require(p+3<len(d),"No end of room list")
        exceptions.append(tuple(d[p:p+3]))
        p += 3
    def ptr(offset,size,optional=False):
        return ep.pointer(t,tuned,offset,size,optional,160)
    hp = ep.word(t,16)
    require(0<hp<0x80000000,"Maximum HP")
    p = ptr(20,80)
    pieces = tuple(PIECE.iter_unpack(t[p:p+80]))
    ptr(24,2,True)
    columns = []
    for off in (28,32):
        p = ptr(off,80,off==32)
        if p:
            columns.append(tuple(struct.iter_unpack("<10B",t[p:p+80])))
    ptr(56,16,True)
    ptr(128,40,True)
    ptr(136,16,True)
    p = ptr(68,16,True)
    poison = STATUS.unpack_from(t,p) if p else ()
    require(not poison or min(poison[1],poison[3],poison[6],poison[7])>0,"Invalid poison timing")
    p = ptr(100,176,True)
    blast = STATUS.unpack_from(t,p) if p else ()
    if p:
        for i in range(8):
            joint,*values = struct.unpack_from("<i4f",t,p+16+20*i)
            require(-1<=joint<=255 and all(math.isfinite(v) for v in values),"Blast attachment")
    return Profile(fixed,tuned,tuple(sections),tuple(exceptions),hp,pieces,tuple(columns),poison,blast)

def setup(s,m,d,t,q,n):
    s.profile()
    put(s,PARAM,q.hp)
    s.put(prep.PART,t[q.tuned[20]:q.tuned[20]+80])
    s.put(ZONE,t[q.tuned[28]:q.tuned[28]+80])
    put(s,PARAM+16,prep.ALT if len(q.columns)==2 else 0)
    if len(q.columns)==2:
        s.put(prep.ALT,t[q.tuned[32]:q.tuned[32]+80])
    s.put(EXTRA,d[8:12])
    s.put(EXTRA+40,d[48:52])
    s.put(prep.RATES+96+12,f32(1))
    s.put(prep.RATES+32,f32(1))
    s.call(16182,ACTOR,1)
    require(s.word(STATE+0x3EC)==q.hp and s.get(STATE+0x1B4,4)==d[8:12] and
            s.get(STATE+0x420,4)==d[48:52] and s.table()==tuple(ZONE+10*i for i in range(8))
            and s.parts()==tuple((0,0,r[0],r[4]) for r in q.pieces),"Default HP, flags and thresholds")
    for i in range(8):
        s.call(16139,ACTOR,i,i)
        require(s.get(s.table()[i],10)==bytes(q.columns[-1][i]),"Default or changed hitzone")
        s.call(16200,ACTOR,i)
        require(s.get(s.table()[i],10)==bytes(q.columns[0][i]),"Restored hitzone")
    n["setup"] += 1
    n["alternate"] += len(q.columns)==2
    n["changed_zone_rows"] += sum(a!=b for a,b in zip(q.columns[0],q.columns[-1]))
    for k,label in ((24,"selector_pairs"),(56,"factor_a"),(128,"adjustment"),(136,"factor_b")):
        n[label] += bool(q.tuned[k])
    if q.tuned[128]:
        pos = q.tuned[128]
        m.fresh()
        m.put(INFO+0x7000,t[pos:pos+40])
        put(m,PARAM+112,INFO+0x7000)
        require(m.call(16428,ACTOR)==ep.word(t,pos+16),"Hitzone adjustment")
    if q.exceptions:
        m.fresh()
        put(m,EXTRA+56,INFO+0x7000)
        m.put(INFO+0x7000,b"".join(bytes(v) for v in q.exceptions)+bytes([255]))
        put(m,STATE+0x5F8,8192)
        for scene,room,index in q.exceptions:
            m.put(STATE+0x14B,bytes([scene,room]))
            byte(m,STATE+0x5F5,index)
            require(m.call(16068,ACTOR,0)==0 and m.call(16068,ACTOR,1)==1,"Room exception")
        put(m,EXTRA+56,0)
        n["room_lists"] += 1
        n["room_rows"] += len(q.exceptions)


def stagger(m,t,q,n):
    for slot,piece in enumerate(q.pieces):
        m.fresh()
        p = STATE+0x42E+slot*6
        m.put(INFO+0x800C,f32(1.5))
        m.put(INFO+0x4000,t[q.tuned[20]:q.tuned[20]+80])
        half(m,p+2,50)
        half(m,STATE+0x4B4+2*slot,50)
        m.commit(True)
        require(m.word(STATE+0x3E8)==950 and m.get(p,1)==bytes([1]) and
                m.get(p+2,2)==h16(int(fold(1.5,piece[0]))) and m.get(STATE+0x428,2)==h16(1<<slot),
                "Reloaded primary threshold")
        n["stagger"] += 1
        n["nonzero_limit"] += piece[1]!=0
        n["feedback_"+str(piece[5])] += 1


def shots(m,d,q,n):
    for section,rows in enumerate(q.sections):
        label = "second" if section else "primary"
        n[label+"_rows"] += len(rows)
        if section and q.fixed[36]==q.fixed[32]:
            n["alias_rows"] += len(rows)
            n["aliases"] += 1
            continue
        n[label+"_lists"] += 1
        for p in rows:
            _,_,_,zone,slot,mask,_,_,*rest = BODY.unpack_from(d,p)
            n[label+"_different_slots"] += zone!=slot
            n[label+"_ordinary_flags"] += body_gate(0,mask)
            if section:
                continue
            m.event(100,1,q.columns[0][zone][:8],slot,zone)
            m.put(DEFENSE,d[p:p+44])
            m.resolve()
            for num,k in enumerate(("cut","impact","shot")):
                n[k+"_above_100"] += q.columns[0][zone][num]>100
                if len(q.columns)==2:
                    n[k+"_alternate_above_100"] += q.columns[1][zone][num]>100
            value = q.columns[0][zone][2]
            amount = merge(100,1,fold(value,0.01),1,1,1,0)[2]
            require(not m.events and not m.hp_stores and m.snap[21199,0x248][0][0]==ZONE and
                    m.snap[15955,0x44][0][4:7]==(amount,STATE+0x4B0,slot)
                    and m.get(STATE+0x4B4,16)==h16(0)*slot+h16(amount)+h16(0)*(7-slot),
                    "Direct shot through one stock body row")
            n["shot_45_or_higher"] += value>=45
            n["shot_exact_45"] += value==45
            n["shot_rounding_loss"] += amount<value
            n["shot_lower_at_45"] += value==45 and amount<45

def statuses(m,t,q,n):
    if q.poison:
        m.fresh()
        m.put(TICK,STATUS.pack(*q.poison))
        half(m,STATE+0x7968,q.poison[0])
        m.call(16001,ACTOR)
        period = q.poison[-1]
        m.tick(period-1)
        require(m.get(STATE+0x7A6E,2)==h16(q.poison[-2]),"Stock poison tick")
        m.commit()
        require(m.word(STATE+0x3E8)==1000-q.poison[-2],"Poison-only HP")
        m.tick(q.poison[3])
        require(m.get(STATE+0x7E80,1)==bytes(1) and m.get(STATE+0x7A70,1)==bytes([1]),"Poison expiry")
        n["poison"] += 1
    if q.blast:
        m.fresh()
        m.put(BLAST,t[q.tuned[100]:q.tuned[100]+176])
        m.rows(0)
        half(m,STATE+0x7AB0,q.blast[0])
        half(m,STATE+0x4EC,q.blast[0])
        for i in range(8):
            half(m,STATE+0x430+6*i,1500)
        m.commit(True)
        require(m.word(STATE+0x3E8)==1000-q.blast[6] and m.get(STATE+0x4B4,2)==h16(q.blast[6])
                and m.get(STATE+0x7AAE,1)==bytes([1]),"Blast-only HP")
        n["blast"] += 1
        for i in range(8):
            m.visual.clear()
            byte(m,STATE+0x14C,1)
            byte(m,STATE+0x7AB8,i)
            m.call(16154,ACTOR,stubs=m.effect_stubs)
            joint,x,y,z,scale = struct.unpack_from("<i4f",t,q.tuned[100]+16+20*i)
            require(0<=joint<=255 and len(m.visual)==2,"Stock attachment selector")
            p = m.visual[0][1]
            require(p[40:52]==struct.pack("<3f",x,y,z) and p[72:84]==f32(fold(0.7,scale))*3 and
                    p[92:100]==u32(ACTOR)+u32(joint),"Stock request inputs")
            n["blast_attachments"] += 1


def quests(s,titles,reg):
    table = old()
    counts = Counter()
    s.profile()
    for name,q,d in pm.numbered(titles,reg):
        p = pm.word(d,0)
        require(p+34<len(d),"Missing quest byte")
        key = struct.unpack_from("<b",d,p+34)[0]
        s.quest(q.quest,key)
        s.call(16432,ACTOR,1)
        require(s.word(STATE+0x3EC)==prep.scaled(reg,510,1.25,q.quest,key),"Quest HP branch")
        band = "other"
        if q.quest<=9999 and 1<=key<=11:
            band = "low" if key<=6 else "high"
        counts["eligible_"+band] += 1
        counts["maximum_"+str(s.word(STATE+0x3EC))] += 1
        if q.quest==821:
            require(name=="quest00" and q.stage==18 and not q.invasion and
                    tuple(map(len,q.phases))==(25,25,25) and
                    [(pm.word(d,j),table[pm.word(d,j)][0]) for wave in q.waves for j in wave]==[(1,14281)],
                    "Quest and first family")
            counts["quest821"] += 1
    return counts


def survey(titles,programs):
    starts = lookup(programs)
    setup_starts = prep.lookup(programs)
    first = ep.paired(titles,"jpn")
    result = {}
    for reg in REGIONS:
        pairs = first if reg=="jpn" else ep.paired(titles,reg)
        require(first==pairs,"Different region data")
        m = Status(programs[reg],reg,starts[reg])
        s = prep.Setup(programs[reg],reg,setup_starts[reg])
        stream = ep.MemberStream(programs[reg],reg)
        cnt = Counter()
        for d,t in pairs.values():
            q = parse(d,t)
            ep.relocate(stream,"rEnemyData",d,q.fixed)
            ep.relocate(stream,"rEnemyTuneData",t,q.tuned)
            cnt["reference_cells"] += len(q.fixed)+len(q.tuned)
            setup(s,m,d,t,q,cnt)
            stagger(m,t,q,cnt)
            shots(m,d,q,cnt)
            statuses(m,t,q,cnt)
        quest = quests(s,titles,reg)
        cnt["cpu_launches"] = sum(m.summary.values())+sum(s.summary.values())
        result[reg] = dict(parameters=dict(cnt),quests=dict(quest))
    return (json.dumps(result,indent=2,sort_keys=True)+"\n").encode()

def check():
    result = json.loads(OUT.read_text(encoding="utf8"))
    p = result["jpn"]["parameters"]
    require(set(result)==set(REGIONS) and all(row["parameters"]==p for row in result.values()),
            "Regional damage census")
    require(p["setup"]==p["primary_lists"]==110 and p["primary_rows"]==2917 and
            p["stagger"]==sum(p["feedback_"+str(k)] for k in range(5))==880 and
            (p["cut_above_100"],p["impact_above_100"],p["shot_above_100"])==(2,3,0) and
            p["primary_different_slots"]<=p["primary_rows"] and
            p["second_lists"]+p["aliases"]==107 and p["alias_rows"]<=p["second_rows"] and
            p["changed_zone_rows"]<=8*p["alternate"] and p["shot_lower_at_45"]==0 and
            0<p["shot_exact_45"]<p["shot_45_or_higher"]<p["primary_rows"] and
            0<p["poison"]<=110 and 0<p["blast_attachments"]==8*p["blast"],"Damage profile sizes")
    for reg in REGIONS:
        q = result[reg]["quests"]
        low,high,other = (q["eligible_"+name] for name in ("low","high","other"))
        require(q["quest821"]==1 and low+high+other==508 and
                (q["maximum_637"]==508 if reg=="jpn" else
                 (q["maximum_509"],q["maximum_573"],q["maximum_637"])==(low,high,other)),
                "Regional HP sample")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path)
    p.add_argument("--config",type=Path)
    args = p.parse_args()
    require(bool(args.titles)==bool(args.config),"Supply both stock inputs or neither")
    rows = check()
    if args.titles:
        require(OUT.read_bytes()==survey(args.titles,images(args.config)),"Recomputed counts differ")
    print(json.dumps(dict(verified_files=bool(args.titles),regional=rows),sort_keys=True))


if __name__=="__main__":
    main()
