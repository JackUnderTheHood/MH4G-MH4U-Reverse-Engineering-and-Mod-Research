"""Check ordinary EFL directories, typed dependencies and compact member choices against stock readers."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import struct

from enemy_parameters import MemberStream
from generator_probes import factory,registry
from resource_streams import FONT_CONTEXT,INSTANCE,SERVICE,u32
from layout_members import members,stock,half,word
from mef_members import EFL
from native_index import ROOT,require
from stock_flow import REGIONS
from verify_ports import images

TEXTURES = ("rTexture","rRenderTargetTexture","rLtProceduralTexture")
STRIP = "rEffectStrip"
ANIM = "rEffectAnim"
MODEL = "rModel"
LIST = "rEffectList"
CLASSES = (*TEXTURES,STRIP,ANIM,MODEL,LIST)
OUT = ROOT/"formats/effect-lists.json"


@dataclass(frozen=True)
class Row:
    transform: int
    kind: int
    alternate: bool
    subkind: int
    masks: tuple
    requests: tuple
    missing: int
    runtime: int
    params: tuple


@dataclass(frozen=True)
class ListData:
    rows: tuple
    transforms: tuple
    linked: bytes
    options: int


def parse(data):
    """Read the observed ordinary form. Stop before following an unknown descriptor branch."""
    require(48<=len(data)<=0x40000 and data[:4]==b"EFL\0" and word(data,4)==0x30111104,
            "EFL signature or version")
    data = bytes(data)
    count,nt,options = struct.unpack_from("<HHI",data,16)
    payload = data[48:]
    end = 16*count+4*nt
    require(0<count<=4095 and 0<nt<=256 and end<=len(payload)==word(data,8) and
            not options&15 and not any(data[32:44]),"EFL bounds or additional row")
    def check(p,n):
        require(end<=p<=len(payload)-n,"Descriptor outside payload")
        return p
    def text_at(p):
        check(p,1)
        q = payload.find(b"\0",p,min(p+64,len(payload)))
        require(q>=p,"Name outside bounded field")
        return payload[p:q]
    def conditional(p,delta):
        return text_at(p+delta) if delta else b""
    transforms = tuple(check(word(payload,16*count+4*i),8) for i in range(nt))
    tail = word(data,44)
    linked = conditional(check(tail,12),half(payload,tail+10)) if tail else b""
    rows = []
    for i in range(count):
        a,b,_,f = struct.unpack_from("<4I",payload,16*i)
        source = a&255
        kind = b&255
        sub = f&15
        require(source<nt and kind in (0,1,2,5,7,9,10,15,20,25) and sub<=8,"Unsurveyed selector")
        first = check(a>>8,188)
        masks = struct.unpack_from("<II",payload,first)
        second = check(b>>8,8)
        third = check(f>>8,8)
        request = []
        miss,runtime = 0,0
        params = ()
        def add(lane,cls,name,required=False):
            nonlocal miss
            if name:
                request.append((lane,cls,name))
            elif required:
                miss |= {8:0x10000,12:0,16:0,20:0x1000,24:0x2000,32:0x4000}[lane]
        add(28,STRIP,conditional(first,half(payload,first+184)))
        if sub==3:
            add(32,STRIP,text_at(third+128),True)
        more = half(payload,third+6)
        if more:
            node = check(third+more,32)
            for j in (0,1):
                add(36+j*4,LIST,conditional(node,half(payload,node+28+j*2)))
            runtime |= 8
        if kind==5:
            check(second,314)
            add(24,MODEL,text_at(second+80),True)
            off = half(payload,second+312)
            if off:
                add(20,ANIM,text_at(second+off),True)
        elif kind==7:
            add(20,ANIM,text_at(second+160),True)
            add(8,TEXTURES[0],text_at(second+224),True)
        elif kind==9:
            check(second,65)
            if not payload[second+64]:
                add(8,TEXTURES[0],text_at(second+128))
        elif kind==10:
            runtime |= 1
        elif kind==25:
            add(20,ANIM,text_at(second+96))
            add(8,TEXTURES[0],text_at(second+160),True)
        else:
            add(20,ANIM,text_at(second+304),kind in (0,20))
            for j in range(3):
                add(8+4*j,TEXTURES[0],text_at(second+112+64*j),True)
            if word(payload,second+4)&0x400:
                runtime |= 4
            params = struct.unpack_from("<HHI",payload,second+104)
        rows.append(Row(source,kind,bool(f&240),sub,masks,tuple(request),miss,runtime,params))
    return ListData(tuple(rows),transforms,linked,options)

LOOK = SERVICE+0x174
DROP = SERVICE+0x178
HANDLE = FONT_CONTEXT+0x2000


class Reader(MemberStream):
    def __init__(self,image,reg):
        super().__init__(image,reg)
        self.mgr = FONT_CONTEXT
        self.put(self.mgr,u32(self.mgr+0x100))
        self.put(self.mgr+0x138,u32(LOOK))
        self.put(self.mgr+0x148,u32(DROP))
        self.address = int(self.entries["rEffectList"]["read"],16)-0x22C
        self.bind(self.literal(self.address+0x18),self.mgr)
        self.labels = {int(r["descriptor"],16):k for k,r in self.entries.items()}
        self.hooks = {LOOK:self.acquire,DROP:self.drop}

    def ready(self,give=False):
        self.refs = []
        self.drops = []
        self.give = give
        self.create("rEffectList")

    def acquire(self,m,manager,t,ptr,kind):
        require(manager==self.mgr and t in self.labels and kind in (1,128),"Unknown resource request")
        name = self.get(ptr,64).split(b"\0")[0]
        self.refs.append((self.labels[t],name,kind))
        return HANDLE+len(self.refs)*128 if self.give else 0

    def drop(self,m,manager,obj,*_):
        require(manager==self.mgr,"Release manager")
        self.drops.append(obj)
        return 0

def expected(resource,give):
    row_results = []
    lookups = []
    drops = []
    for row in resource.rows:
        status = row.missing
        handles = {}
        for slot,cls,key in row.requests:
            if cls==TEXTURES[0]:
                lookups.append((cls,key,128))
                if not give:
                    lookups.extend((lab,key,128) for lab in TEXTURES[1:])
                    lookups.extend((lab,key,1) for lab in TEXTURES)
                    status |= (1<<((slot-8)//4))|(0x10000 if slot==8 else 0)
            else:
                lookups.append((cls,key,1))
                if not give:
                    status |= 1<<((slot-8)//4)
            if give:
                handles[slot] = HANDLE+128*len(lookups)
        drops.extend(handles[q] for q in sorted(handles))
        row_results.append((status,handles))
    if resource.linked:
        lookups.append((LIST,resource.linked,1))
        if give:
            drops.append(HANDLE+128*len(lookups))
    return row_results,lookups,drops


def check_member(m,data,resource,give):
    m.ready(give)
    steps = m.read_member(data,m.hooks)
    count = len(resource.rows)
    p = m.word(INSTANCE+104)
    r = m.word(INSTANCE+112)
    require(m.get(INSTANCE+100,4)==data[12:16] and m.word(INSTANCE+108)==len(data)-48 and
            m.get(INSTANCE+116,8)==data[16:20]+struct.pack("<HH",count,16*count) and
            m.word(INSTANCE+124)&4095==resource.options&4095 and m.get(INSTANCE+132,16)==data[32:48] and
            m.live=={p:len(data)-48,r-8:8+56*count} and m.get(r-8,8)==u32(56)+u32(count) and
            m.get(p,len(data)-48)==data[48:],"Loaded EFL layout")
    outcomes,lookups,drops = expected(resource,give)
    require(lookups==m.refs,"Different dependency sequence")
    statuses = []
    for j,(row,(status,handles)) in enumerate(zip(resource.rows,outcomes,strict=True)):
        where = r+56*j
        require(m.get(where,44)==u32(status)+u32(row.runtime)+
                b"".join(u32(handles.get(s,0)) for s in range(8,44,4)),"Live dependency status or handle")
        if row.params:
            scale = struct.unpack("<f",struct.pack("<f",0.001))[0]
            x,y,z = row.params
            require(m.get(where+44,12)==struct.pack("<ffI",x*scale,y*scale,z),"Derived row values")
        statuses.append(status)
    require(m.word(INSTANCE+128)==(drops[-1] if give and resource.linked else 0),"Nested tail")
    m.close(m.hooks)
    require(m.drops==drops,"Unbalanced reference order")
    return len(lookups),len(drops),statuses,steps

def inspect(game,image,reg,progress=None):
    m = Reader(image,reg)
    totals,types,subclasses,requested = (Counter() for _ in range(4))
    live,first,missing = Counter(),Counter(),Counter()
    shapes,headers = set(),Counter()
    for path,name,_,data in members(game,{EFL}):
        resource = parse(data)
        rows = resource.rows
        totals["lists"] += 1
        totals["rows"] += len(rows)
        totals["transforms"] += len(resource.transforms)
        totals["max_rows"] = max(totals["max_rows"],len(rows))
        totals["max_transforms"] = max(totals["max_transforms"],len(resource.transforms))
        totals["max_payload"] = max(totals["max_payload"],len(data)-48)
        totals["referenced_transforms"] += len({r.transform for r in rows})
        totals["shared_transform_lists"] += len({r.transform for r in rows})<len(rows)
        totals["with_tail"] += bool(word(data,44))
        totals["nested"] += bool(resource.linked)
        headers[f"0x{resource.options:08X}"] += 1
        shapes.add(name)
        for row in rows:
            item = factory(row.kind,0xF0 if row.alternate else 0)
            require(item is not None,"Unknown class")
            types[f"J12-{item[2]:05d}"] += 1
            subclasses[str(row.subkind)] += 1
            requested.update(cls for slot,cls,key in row.requests)
            live[f"0x{row.runtime:08X}"] += 1
            totals["high_flags"] += row.alternate
            totals["empty_mask"] += not all(row.masks)
        for give,codes in ((False,missing),(True,first)):
            calls,drops,statuses,steps = check_member(m,data,resource,give)
            codes.update(f"0x{v:08X}" for v in statuses)
            key = "first" if give else "missing"
            totals[key+"_calls"] += calls
            totals[key+"_drops"] += drops
            totals[key+"_max_instructions"] = max(totals[key+"_max_instructions"],steps)
        if progress and totals["lists"]%500==0:
            progress(reg,totals["lists"])
    totals["distinct_names"] = len(shapes)
    require(sum(requested.values())+totals["nested"]==totals["first_calls"]==totals["first_drops"] and
            not totals["missing_drops"] and sum(types.values())==sum(first.values())==sum(missing.values())==
            totals["rows"] and totals["lists"]>0,"Coverage")
    return dict(totals=totals,constructors=types,subclasses=subclasses,dependencies=requested,headers=headers,
                runtime=live,first_status=first,missing_status=missing)


def validate(source,titles):
    require(registry(source)==(ROOT/"formats/generator-classes.tsv").read_bytes(),"Generator registry drift")
    return {r:inspect(stock(titles,r),source[r],r) for r in REGIONS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--titles",required=True,type=Path)
    parser.add_argument("--region",choices=REGIONS)
    args = parser.parse_args()
    source = images(args.config)
    if args.region:
        reg = args.region
        actual = {reg:inspect(stock(args.titles,reg),source[reg],reg)}
    else:
        actual = validate(source,args.titles)
    expected = json.loads(OUT.read_text(encoding="utf-8"))
    require(all(content==expected[reg] for reg,content in actual.items()),"Effect list survey drift")
    print(json.dumps(actual,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
