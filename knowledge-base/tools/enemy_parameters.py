"""Measure paired enemy parameters and tuning data without writing any stock member."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path
import struct

import scoring_probes as score
from enemy_scripts import EMD, PREFIX, number, render
from native_index import file_hash, records, require
from replay_native import STACK, RETURN, u32
from resource_streams import Stream, INSTANCE, STREAM, SERVICE, FONT_CONTEXT
from resource_survey import archive, title_reader, word
from stock_flow import REGIONS
from verify_ports import images

ETD = 0x3D8BBBAC


@dataclass
class Tune:
    offsets: dict[int,int]
    cuts: tuple
    rates: tuple | None
    profiles: list


@dataclass
class Parameters:
    offsets: dict[int,int]
    seed: int
    rank: int
    excluded: tuple
    scenes: dict


def bounds(d,p,n,alignment=4):
    require(p>0 and p%alignment==0 and p+n<=len(d),"Invalid enemy parameter span")


def pointer(d,refs,at,n,optional=False,minimum=0x40):
    bounds(d,at,4)
    p = word(d,at)
    if p or not optional:
        require(p>=minimum,"Missing or overlapping parameter reference")
        bounds(d,p,n)
    refs[at] = p
    return p


def cutoffs(d,p):
    values = struct.unpack_from("<4f",d,p)
    require(all(math.isfinite(v) and v>=0 for v in values),"Invalid distance")
    return values


def band(distance,cuts):
    """Respect branch order even if the final cutoff is below the preceding one."""
    if distance<0:
        return 5
    return next((i for i,limit in enumerate(cuts) if distance<=limit),4)


def tune(d):
    require(len(d)>=0x90 and d[:4]==b"etd\0" and word(d,4)==1,"Unrecognized tune data")
    refs = {}
    def ptr(i,n,opt=False):
        return pointer(d,refs,i,n,opt,0x90)
    q = ptr(0x30,8)
    cuts = cutoffs(d,ptr(q,16))
    rates = ptr(q+4,28,True)
    table = ptr(0x34,12)
    profiles = []
    for k in range(3):
        p = ptr(table+4*k,12,True)
        if not p:
            profiles.append(None)
            continue
        dist = ptr(p,16,True)
        weights = ptr(p+4,32,True)
        extra = ptr(p+8,(28,24,4)[k],True)
        profiles.append((cutoffs(d,dist) if dist else None,
                         struct.unpack_from("<8i",d,weights) if weights else None,bool(extra)))
    return Tune(refs,cuts,struct.unpack_from("<7i",d,rates) if rates else None,profiles)


def parameters(d):
    require(len(d)>=192 and d[:4]==b"emd\0" and word(d,4)==1 and not word(d,188),"Parameter header")
    refs = {}
    def ptr(i,n,opt=False):
        return pointer(d,refs,i,n,opt,192)
    delay = ptr(0x58,2)
    omitted = []
    p = ptr(0x64,2,True)
    while p:
        bounds(d,p,2,2)
        key = struct.unpack_from("<h",d,p)[0]
        if not key:
            break
        omitted.append(key)
        p += 2
    scenes = {}
    p = ptr(0x44,8,True)
    while p:
        bounds(d,p,8)
        tag = d[p]
        if tag==255:
            require(not word(d,p+4),"Unexpected scene terminator")
            break
        require(tag not in scenes,"Duplicate scene")
        rooms = scenes[tag] = {}
        q = ptr(p+4,8)
        while True:
            bounds(d,q,8)
            room = d[q]
            require(room not in rooms,"Duplicate room")
            rooms[room] = struct.unpack_from("<3h",d,q+2)
            if room==255:
                break
            q += 8
        p += 8
    return Parameters(refs,struct.unpack_from("<h",d,delay)[0],d[17],tuple(omitted),scenes)


def paired(titles,reg):
    game = title_reader().Game(titles,reg)
    pins = {(r["region"],r["layer"]):r for r in records(PREFIX/"inputs.tsv")}
    for layer,fs in (("base",game.base),("update",game.update)):
        r = pins[reg,layer]
        require(fs.path.stat().st_size==int(r["bytes"]) and file_hash(fs.path)==r["sha256"],
                "Wrong title revision")
    result = {ETD:{},EMD:{}}
    for key,kind,*_,data in archive(game.get("data/em_data.arc")):
        if kind in result:
            idx = number(key,b"")
            require(idx not in result[kind],"Repeated resource key")
            result[kind][idx] = data
    require(result[EMD].keys()==result[ETD].keys() and len(result[EMD])==110,"Paired member set")
    return {i:(result[EMD][i],result[ETD][i]) for i in sorted(result[EMD])}


class MemberStream(Stream):
    """Give the reader a separate budget for whole files. Preserve the small factory and delete limits."""

    def read_member(self,body,extra=None):
        self.body = bytes(body)
        self.events.clear()
        self.trace.clear()
        self.halted = None
        self.stubs = {**self.services(),**(extra or {})}
        uc,a = self.uc,self.a
        uc.reg_write(a.UC_ARM_REG_CPSR,0x13)
        for i,reg in enumerate(self.regs):
            uc.reg_write(reg,(INSTANCE,STREAM)[i] if i<2 else 0)
        uc.reg_write(a.UC_ARM_REG_SP,STACK)
        uc.reg_write(a.UC_ARM_REG_LR,RETURN)
        self.put(STACK-0x8000,bytes(0x8100))
        uc.emu_start(self.reader,RETURN,timeout=2500000,count=180000)
        require(self.halted is None and uc.reg_read(a.UC_ARM_REG_PC)==RETURN and
                uc.reg_read(a.UC_ARM_REG_SP)==STACK and self.trace[0]==self.reader and
                uc.reg_read(self.regs[0])==1 and self.pos==len(body),"Incomplete resource read")
        for ptr in self.live:
            self.guard(ptr)
        self.check_guards(self.size)
        return len(self.trace)


def relocate(m,cls,data,refs):
    m.create(cls)
    manager = FONT_CONTEXT
    m.bind(m.literal(int(m.entries["rEnemyData"]["read"],16)+0x2710),manager)
    m.put(manager,u32(manager+0x100))
    m.put(manager+0x138,u32(SERVICE+0x174))
    m.put(manager+0x148,u32(SERVICE+0x178))
    ref = manager+0x3000
    m.put(ref+100,u32(ref+0x1000))
    steps = m.read_member(data,{SERVICE+0x174:lambda *_:ref})
    p = m.word(INSTANCE+100)
    require(m.live[p]==len(data),"Wrong relocated owner")
    if cls=="rEnemyData":
        require(m.word(p+188)==ref+0x1010,"Runtime link into tune data")
    for k,v in refs.items():
        require(m.word(p+k)==(p+v if v else 0),f"{cls} relocation at offset {k}")
    m.close({SERVICE+0x178:lambda *_:0})
    return steps


def distance_inputs(cuts):
    values = [-1.0,0.0]
    for limit in cuts:
        values.extend((limit,score.f32(limit+0.5)))
    return values


def profile_cases(f,t):
    m,invoke,reset,call,literal,state,stubs = f
    count = 0
    rates = t.rates or score.DEFAULT
    for dist in distance_inputs(t.cuts):
        reset()
        m.put(score.DIST,score.floats(*t.cuts))
        if t.rates:
            m.put(score.ALT+4,u32(score.WEIGHT))
            m.put(score.WEIGHT,struct.pack("<7i",*rates))
        m.put(score.S+0x330,score.s32(500)*6)
        m.put(score.S+0x37C,score.floats(*([dist]*6)))
        invoke(15810,stubs=stubs)
        require(state(0x330,6)==(score.clip(500+rates[band(dist,t.cuts)],20000),)*6,
                "Unexpected threshold increment")
        count += 1
    for kind,profile in enumerate(t.profiles,1):
        if not profile or not profile[0]:
            continue
        cuts,rates,_ = profile
        require(kind in (1,2) and rates,"Unobserved profile")
        for distance in distance_inputs(cuts)[1:]:
            reset()
            obj = score.traits(m,kind)
            m.put(score.DIST,score.floats(*cuts))
            m.put(score.ALT,u32(score.DIST)+u32(score.WEIGHT)+u32(0))
            m.put(score.WEIGHT,struct.pack("<8i",*rates))
            m.put(score.S+0x34C,b"\1")
            m.put(score.S+0x37C,score.floats(distance))
            m.put(obj+0x1000+(16 if kind==1 else 8),score.floats(distance,0,0))
            hooks = {**stubs,call(16219,0x278):score.zero,call(16219,0x4AC):score.zero}
            value = invoke(16219,score.ALT,score.ALT,obj,stack=(kind,0),stubs=hooks)
            require(value==rates[band(distance,cuts)]&0xFFFFFFFF,"Unexpected target score")
            count += 1
    return count


def replay(pairs,image,reg,starts):
    m = MemberStream(image,reg)
    f = score.make_fixture(image,reg,starts)
    counts = Counter()
    for i,(d,t) in pairs.items():
        raw,rates = parameters(d),tune(t)
        for name,param,source,refs in (("EMD","rEnemyData",d,raw.offsets),
                                       ("ETD","rEnemyTuneData",t,rates.offsets)):
            steps = relocate(m,param,source,refs)
            counts[name+"_checks"] += len(refs)
            counts[name+"_files"] += 1
            counts[name+"_max_steps"] = max(counts[name+"_max_steps"],steps)
        counts["profile_runs"] += profile_cases(f,rates)
    return dict(counts)


META = ("parameter delay rank excluded scenes rooms fallback_nonzero distinct_bands ordered "
        "threshold_override hunter_profile secondary_profile peer_profile").split()


def summarize(pairs,checks):
    rows = []
    configs = set()
    for i,(d,t) in sorted(pairs.items()):
        p,q = parameters(d),tune(t)
        configs.add(q.cuts)
        sets = list(p.scenes.values())
        labels = []
        for opt in q.profiles:
            if opt:
                a,b,c = opt
                require(bool(a)==bool(b),"Unpaired stock override")
                labels.append("bands+flags" if a and c else "bands" if a else "flags" if c else "empty")
            else:
                labels.append("default")
        rows.append([i,p.seed,p.rank,len(p.excluded),len(sets),sum(len(r)-1 for r in sets),
                     sum(any(r[255]) for r in sets),len(set(q.cuts)),
                     int(tuple(sorted(q.cuts))==q.cuts),int(q.rates is not None),*labels])
    report = {"files_per_class":len(rows),"unique_cutoff_sets":len(configs),
              "equal_member_bytes":True,"regional_checks":checks}
    return {"enemy-parameters.tsv":render(META,rows),
            "enemy-parameters.json":(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()}


def survey(titles,programs):
    starts = score.lookup(programs)
    stock = paired(titles,"jpn")
    checks = {}
    for reg in REGIONS:
        files = stock if reg=="jpn" else paired(titles,reg)
        require(files==stock,"Parameter or tune files differ by region")
        checks[reg] = replay(files,programs[reg],reg,starts[reg])
    return summarize(stock,checks)


def check():
    rows = list(records(PREFIX/"enemy-parameters.tsv"))
    info = json.loads((PREFIX/"enemy-parameters.json").read_text(encoding="utf8"))
    keys = [int(r["parameter"]) for r in rows]
    require(len(keys)==info["files_per_class"]==110 and keys==sorted(set(keys)) and
            all(list(r)==META for r in rows),"Parameter summary")
    requested = {int(r["parameter"]) for r in records(PREFIX/"enemy-keys.tsv") if r["requested"]=="1"}
    require(requested<=set(keys),"Unknown parameter key")
    require({int(r["parameter"]) for r in rows if r["ordered"]=="0"}=={73} and
            {int(r["parameter"]) for r in rows if r["threshold_override"]=="1"}=={33,116} and
            Counter(int(r["delay"]) for r in rows)=={2700:106,3600:4} and
            sum(int(r["rooms"]) for r in rows)==1720,"Stock observations changed")
    cases = 10*len(rows)+9*sum(r[k].startswith("bands") for r in rows for k in META[-3:])
    require(set(info["regional_checks"])==set(REGIONS) and
            all(k["EMD_files"]==k["ETD_files"]==len(rows) and k["profile_runs"]==cases
                for k in info["regional_checks"].values()),"Incomplete checks")
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path)
    p.add_argument("--config",type=Path)
    a = p.parse_args()
    require(bool(a.titles)==bool(a.config),"Supply both stock inputs or neither")
    info = check()
    if a.titles:
        for filename,expected in survey(a.titles,images(a.config)).items():
            require((PREFIX/filename).read_bytes()==expected,"Parameter summary changed")
    print(json.dumps(dict(verified_files=bool(a.titles),**info),sort_keys=True))


if __name__=="__main__":
    main()
