"""Recheck health gates and decay parameters in three private sets of enemy data."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import struct

import vitality_probes as vp
import enemy_parameters as ep
from native_index import require
from replay_native import h16, u32
from stock_flow import REGIONS
from verify_ports import images

OUT = ep.PREFIX/"enemy-health.json"


@dataclass
class Profile:
    pointers: dict
    status: tuple
    window: tuple | None


def profile(data):
    require(len(data)>=152 and data[:4]==b"etd\0" and ep.word(data,4)==1,"Unexpected ETD header")
    refs = {}
    status = []
    for k in range(5):
        p = ep.pointer(data,refs,0x44+4*k,6,True,152)
        if p:
            start,period,step = struct.unpack_from("<hhh",data,p)
            require(period>0 and step>0,"Nonpositive decay rate")
            status.append((start,period,step))
        else:
            status.append(None)
    p = ep.pointer(data,refs,0x60,12,True,152)
    window = None
    if p:
        start,*values = struct.unpack_from("<h10b",data,p)
        pairs = tuple(zip(values[::2],values[1::2]))
        require(all(0<=a<=100 and -1<=b<=100 for a,b in pairs),"Unexpected percentage pair")
        window = (start,pairs)
    return Profile(refs,tuple(status),window)


def probe(f,p,checks):
    m,invoke,call,lit,reset,quest = f
    reset()
    for j,slot in enumerate(p.status):
        if not slot:
            continue
        checks["status_"+str(j)] += 1
        start,period,step = slot
        m.put(vp.PAIRS,struct.pack("<hhh",*slot))
        m.put(vp.VALUE,h16(50))
        m.put(vp.TIMER,vp.floats(1))
        invoke(16212,vp.O,vp.PAIRS,vp.VALUE,vp.TIMER)
        require(m.get(vp.VALUE,2)==h16(max(0,50-step)) and m.get(vp.TIMER,4)==vp.floats(period),
                "Stock decay update")
    if not p.window:
        checks["absent"] += 1
        return
    start,rows = p.window
    checks["initial_"+str(start)] += 1
    m.put(vp.PAIRS,struct.pack("<h10b",start,*(v for pair in rows for v in pair)))
    for tier,(first,second) in zip((1,2,4,5,6),rows):
        quest(active=1,tier=tier)
        checks["disabled_byte"] += second==-1
        for branch,value in enumerate((first,second)):
            if value==-1:
                continue
            for hp in (max(0,value-1),value,value+1):
                m.put(vp.S+0x3E8,u32(hp)+u32(100))
                m.put(vp.S+0x7A74,h16(start&65535))
                expected = bool(vp.accepted(hp,100,value) and (not branch or start>0))
                require(invoke(16331 if branch else 15807,vp.O)==expected,"Native boundary")
                checks["gate_calls"] += 1
                if hp==value and (not branch or start>0):
                    checks[("second" if branch else "first")+"_equal_rejected"] += not expected
        if second==-1:
            m.put(vp.S+0x3E8,u32(0)+u32(100))
            m.put(vp.S+0x7A74,h16(1))
            require(invoke(16331,vp.O)==0,"Disabled signed byte")
            checks["sentinel_controls"] += 1


def survey(titles,programs):
    starts = vp.lookup(programs)
    first = ep.paired(titles,"jpn")
    result = {}
    for reg in REGIONS:
        pairs = first if reg=="jpn" else ep.paired(titles,reg)
        require(first==pairs,"Regional tune difference")
        f = vp.setup(programs[reg],reg,starts[reg])
        m = ep.MemberStream(programs[reg],reg)
        checks = Counter()
        for raw,tune in pairs.values():
            p = profile(tune)
            ep.relocate(m,"rEnemyTuneData",tune,p.pointers)
            checks["relocations"] += len(p.pointers)
            probe(f,p,checks)
        result[reg] = dict(checks)
        require(checks==result["jpn"],"Different health results")
    return (json.dumps(result,indent=2,sort_keys=True)+"\n").encode()


def check():
    rows = json.loads(OUT.read_text(encoding="utf8"))
    c = rows["jpn"]
    require(set(rows)==set(REGIONS) and all(v==c for v in rows.values()),"Regional health summary")
    active = sum(v for k,v in c.items() if k.startswith("initial_"))
    require(active+c["absent"]==110 and c["relocations"]==660 and
            c["gate_calls"]==3*(10*active-c["disabled_byte"]) and
            c["disabled_byte"]==c["sentinel_controls"] and
            all(0<c["status_"+str(i)]<=110 for i in range(5)),"Incomplete health controls")
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path)
    p.add_argument("--config",type=Path)
    a = p.parse_args()
    require(bool(a.titles)==bool(a.config),"Supply both stock inputs or neither")
    report = check()
    if a.titles:
        require(OUT.read_bytes()==survey(a.titles,images(a.config)),"Health summary changed")
    print(json.dumps(dict(verified_files=bool(a.titles),regional=report),sort_keys=True))


if __name__=="__main__":
    main()
