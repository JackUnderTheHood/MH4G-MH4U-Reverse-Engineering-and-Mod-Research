"""Join the five-row private list in pinned local packages to stock CPU setup. Emit counts only."""
from __future__ import annotations

import argparse
from collections import Counter
import io
import hashlib
import json
from pathlib import Path
import zipfile

from effect_lists import Reader,MODEL,ANIM,INSTANCE,HANDLE,parse
from generator_probes import PARTS,MEMBERS,STORE
from mef_members import EFL
from mount_probes import Mounted,lookup,TURNED
from native_index import require,records
from owner_probes import MAN,GROUP,DRIVER,O,P,EFL as RESOURCE,DATA,REQ,FULL,REMOVE
from replay_native import u32,h16
from resource_survey import archive
from terrain_policy import PINS
from verify_ports import images

SLOTS = ((0,24),(1,24),(2,24),(3,24),(3,20),(4,24))
DIRECT = (226,221,222,223,227,222)
KIND = {MODEL:0x58A15856,ANIM:0x4E397417}
SOURCE = (3,2,0,1,2)
COMPACT = (0,1,2,3,1)
RESERVE = (400,432,432,432,400)


class Early(Reader):
    def acquire(self,m,manager,t,ptr,kind):
        super().acquire(m,manager,t,ptr,kind)
        cls,name,mode = self.refs[-1]
        require(mode==1 and cls in KIND,"Unexpected GP request")
        slot = self.available.get((KIND[cls],name))
        if slot is None:
            return 0
        return HANDLE+128*slot


def inspect_archive(raw):
    items = list(archive(raw))
    require(len(items)==405,"Unexpected weapon archive")
    indexes = [i for i,(n,t,*_) in enumerate(items) if t==EFL and n.endswith(b"\\gp_five_rows_v1")]
    require(indexes==[228],"Private list identity")
    data = items[228][-1]
    layout = parse(data)
    require(len(layout.rows)==5 and len(layout.transforms)==9 and all(q.kind==5 for q in layout.rows)
            and tuple(q.transform for q in layout.rows)==SOURCE,"Five model rows")
    typed = {}
    names = Counter(n for n,k,*_ in items)
    for i,(n,k,*_) in enumerate(items):
        if k in KIND.values():
            require((k,n) not in typed,"Repeated typed key")
            typed[k,n] = i
    order = [(j,slot,KIND[cls],name) for j,row in enumerate(layout.rows) for slot,cls,name in row.requests]
    require(tuple((j,slot) for j,slot,_,_ in order)==SLOTS and
            tuple(typed.get((k,n)) for _,_,k,n in order)==DIRECT and
            all(names[n]>1 for _,_,k,n in order if k==KIND[MODEL]),"Typed GP dependencies")
    return data,order,typed


def replay(m,w,data,order,typed,delay,mask):
    # Supply only direct dependencies that precede the EFL in this controlled order.
    w.ready()
    w.available = {k:v for k,v in typed.items() if v<228 and v!=delay}
    w.read_member(data,w.hooks)
    require([(KIND[c],n) for c,n,mode in w.refs]==[(k,n) for _,_,k,n in order],"Changed request path")
    live = w.word(INSTANCE+112)
    statuses = [0]*5
    holds = []
    for (j,slot,k,name),idx in zip(order,DIRECT,strict=True):
        val = w.available.get((k,name))
        require(w.word(live+56*j+slot)==(HANDLE+128*idx if val is not None else 0),"Typed reference")
        if val is None:
            statuses[j] |= 8 if k==KIND[ANIM] else 16
        else:
            holds.append((j,slot,HANDLE+128*idx))
    require(statuses==[w.word(live+56*j) for j in range(5)],"Dependency outcome")
    m.restart()
    m.put(RESOURCE+100,w.get(INSTANCE+100,48))
    m.put(RESOURCE+104,u32(DATA))
    m.put(RESOURCE+112,u32(STORE))
    m.put(DATA,w.get(w.word(INSTANCE+104),len(data)-48))
    m.put(STORE,w.get(live,5*56))
    m.put(GROUP+0xD1C,u32(32))
    m.put(GROUP+0x698,u32(0)+u32(9)+u32(0)+u32(DRIVER+0x500))
    require(m.call("create",MAN)==O and (m.word(O+4)>>3)&127==127 and not any(m.get(O+12,8)+m.get(O+24,8)),
            "Fresh effect")
    require(m.call(12557,GROUP,20,O,0,stack=(0,0))==1 and m.get(O+24,8)==u32(16)+u32(0)
            and m.word(GROUP+0x698)==1 and m.word(DRIVER+0x500)==O and m.word(GROUP+0x200)==O
            and m.word(GROUP+0x204)==O,"Registration before setup")
    m.call(19151,O,RESOURCE,mask,FULL,stack=(REQ,P,FULL,REQ+16,4),extra=m.mount_calls)
    releases = [e[2] for e in m.events if e[0]==REMOVE]
    require(m.get(O+48,10)==u32(P)+u32(FULL)+h16(4) and m.get(O+64,12)==TURNED and
            m.word(O+244)==RESOURCE and m.word(RESOURCE+72)==5 and
            m.word(GROUP+0x200)==O and m.r[19138] in m.trace,"Attachment and retained EFL")
    nodes = m.members()
    if delay is not None or mask==0:
        failed = next((i for i,s in enumerate(statuses) if s),None)
        if mask==0:
            count,flag = 0,0x1000000
        else:
            count,flag = failed+1,0x4000000
        require(m.word(O+240)&0x7000000==flag and not m.word(O+0x118)&0x1000000 and not nodes and
                m.word(O+0x1E4)==0 and m.word(O+0x1E0)==0 and releases==[PARTS+640*i for i in range(count)],
                "Partial setup must roll back")
        m.call(21153,RESOURCE)
        result = dict(statuses=statuses,released=count,error=flag)
    else:
        ids = tuple(range(5)) if mask&1 else (1,)
        slots = COMPACT if len(ids)==5 else (0,)
        n = len(set(slots))
        total = 304*n+sum(RESERVE[j] for j in ids)
        require(len(nodes)==len(ids) and m.word(O+0x1E4)==n*0x10001 and not releases and
                m.word(O+0x118)&0x1000000 and not m.word(O+240)&0x7000000 and m.word(O+0x1EC)==total
                and m.get(MEMBERS+total,4)==b"end!" and not m.word(O+0x228)&4,"Owner and member bytes")
        cursor = MEMBERS+n*304
        for k,(p,j,slot) in enumerate(zip(nodes,ids,slots,strict=True)):
            require(m.word(p)==m.r["table",6310] and m.get(p+16,4)==h16(k)+h16(j) and
                    m.get(p+24,4)==h16(slot)+h16(SOURCE[j]) and m.word(p+20)==MEMBERS+slot*304 and
                    m.word(p+32)==cursor and m.word(p+28)==RESERVE[j] and m.get(p+200,2)==h16(1)
                    and m.get(p+206,2)==h16(288 if not j else 320),"GP assignment and stride")
            cursor += RESERVE[j]
        require(cursor==MEMBERS+total,"Unaccounted GP storage")
        m.call(21153,RESOURCE)
        # A one-row control does not meet the plugin readiness test.
        if len(ids)==5:
            m.call(22244,O,1)
            require(m.word(O+240)&0x44000==0x40000 and
                    all(m.word(MEMBERS+j*304+272)&128 for j in range(n)),"Activation options")
        m.call(19130,O,extra=m.mount_calls)
        require([e[2] for e in m.events if e[0]==REMOVE]==nodes+[MEMBERS],"Storage release order")
        result = dict(statuses=statuses,generators=len(ids),transforms=n,total=total)
    w.close(w.hooks)
    require(w.drops==[v for _,_,v in sorted(holds)],"Direct reference pairing")
    return result


def package(pin,blob,images,rows):
    require(hashlib.sha256(blob).hexdigest()==pin["package_sha256"],"Use an exact local package")
    with zipfile.ZipFile(io.BytesIO(blob)) as f:
        names = [a for a in f.namelist() if a.endswith("/data/pl_w14.arc")]
        require(len(names)==1 and len(f.infolist())==int(pin["members"]),"Weapon archive selection")
        data,order,typed = inspect_archive(f.read(names[0]))
    reg = pin["region"]
    m = Mounted(images[reg],reg,rows[reg])
    w = Early(images[reg],reg)
    controls = [(None,1),(None,FULL),(None,2),(None,0),*((delay,1) for delay in sorted(set(DIRECT)))]
    cases = [replay(m,w,data,order,typed,d,mask) for d,mask in controls]
    return dict(region=reg,platform=pin["platform"],list_sha256=hashlib.sha256(data).hexdigest(),cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--packages",nargs="+",type=Path,required=True)
    args = parser.parse_args()
    source = images(args.config)
    rows = lookup(source)
    pins = {r["package_sha256"]:r for r in records(PINS)}
    for path in args.packages:
        blob = path.read_bytes()
        pin = pins.pop(hashlib.sha256(blob).hexdigest(),None)
        require(pin is not None,"Unrecognized or repeated package")
        print(json.dumps(package(pin,blob,source,rows),sort_keys=True))
    require(not pins,"Missing release profile")


if __name__=="__main__":
    main()
