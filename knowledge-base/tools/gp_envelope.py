"""Recheck stock CPU lifetime and color writes on private five-row lists. No renderer is involved."""
from collections import Counter
import argparse
import gc
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

from envelopes_probes import lookup, trajectory
from gp_package import (Early, Mounted, replay, MAN, O, DATA, PINS, inspect_archive, KIND, HANDLE,
                        RESOURCE, GROUP, DRIVER, P, FULL, SOURCE, COMPACT, STORE, MEMBERS, REMOVE,
                        INSTANCE, REQ, parse, RESERVE)
from lighting_probes import single, examples, change, words, f32, u32
from mount_probes import lookup as mounts
from resource_streams import Stream, INSTANCE as CLIP
from resource_survey import archive
from native_index import ROOT, records, require
from owner_probes import KIND as PARENT_KIND
from replay_native import ARENA, STACK, h16

LEDGER = ROOT/"formats/gp-envelopes.json"
OLD = "4bff61c95403935d5f507aada9a3c150e2d0cf7ea2c5ae8782ff804bd0590fac"
HOLD = (7,0,0,0,10)
FADE = (0,10,20,7,0)
LAST = (8,10,20,7,11)
PRIOR = (0x80ffffff,0x80e5e5e5,0x80ffffff,0x80ffffff,0x80ffffff)
PRESENT = (0x80ffffff,0x80e5e5e5,0x87bcbcbc,0x80e5e5e5,0xffffffff)
BASES = (0x80fdfdfd,0x80e4e4e4,0x80fdfdfd,0x80fdfdfd,0x80fdfdfd)
ENDPOINTS = (0x80fdfdfd,0x67e4e4e4,0x73fdfdfd,0x5efdfdfd,0x80fdfdfd)
ROWS = tuple(tuple(trajectory(0,h,f)) for h,f in zip(HOLD,FADE))
ANIMATION = ARENA+0x182000
LIGHT = ARENA+0x190000
CAMERA = ARENA+0x194000
TABLE = ARENA+0x198000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def conditions():
    yield "neutral",0.,0.,0,4
    yield "neighbor",single(2/250),0.,0,4
    yield "short",0.,0.,0,1
    yield "edge",0.,0.,0,2
    yield "long",0.,0.,0,64
    for strength,channel,a in examples():
        yield "fit",strength,channel,a,4


def defaults(values,strength,a):
    return [change(u32(v),single(1-strength),(a,)*3) for v in values]


def clip_time(t,length):
    value = 0.
    for _ in range(t):
        value = single(value+single(.32))
        if value>=length:
            return single((length-1)+single(.99999))
    return value


def update(base,index,t):
    gain = ROWS[index][t][0]
    return base[:3]+bytes([base[3]*int(256*single(gain*gain))>>8])


class Observed(Mounted):
    def call(self,i,*args,**kwargs):
        ret = super().call(i,*args,**kwargs)
        if i==22244:
            self.inspect()
        return ret

    def context(self,nodes):
        r = self.r
        name,strength,channel,a,length = self.condition
        for j,gen in enumerate(nodes):
            resource = self.word(gen+36)
            model = self.word(resource+24)
            animation = self.word(resource+20)
            require(model and not self.word(model+120) and
                    bool(animation)==(j==3 and not self.old),"Synthetic dependency types")
            if animation:
                self.put(animation+100,words(128,1,ANIMATION))
                self.put(ANIMATION,self.payload)
                self.put(ANIMATION+4,u32(length))
        for j,addr in enumerate(r["class"][:13]):
            self.inject(addr,words(0,17 if j==12 else 200+j))
        self.bind(r["check"],ARENA+0x180000)
        self.put(MAN+40,f32(60)+u32(1))
        self.bind(r["lighting"],LIGHT if name not in ("neutral","short","long","edge") else 0)
        self.bind(r["camera"],CAMERA)
        self.inject(r["kind5"],words(0,0x123))
        self.put(CAMERA+28,u32(CAMERA+0x100))
        self.put(LIGHT+152,u32(TABLE))
        self.put(TABLE+76,words(TABLE+0x100,1))
        self.put(TABLE+0x100,u32(TABLE+0x200))
        self.put(TABLE+0x200,words(TABLE+0x300,0,LIGHT+0x100))
        self.put(TABLE+0x308,words(r["label5"],TABLE+0x400))
        self.put(TABLE+0x404,u32(0x123))
        self.put(LIGHT+0x134,u32(0)+f32(channel,channel,channel,1,0,1,2*strength,1))
        self.put(CAMERA+0x140,f32(2,5,9))
        require(self.get(P+224,12)==f32(3,5,9) and self.get(O+248,4)==f32(60)
                and self.get(O+260,4)==f32(1) and self.word(O+272)==0x10000,"Fixed parent and rate")
        self.base = defaults(PRIOR if self.old else PRESENT,strength,a)
        self.allowed = [(g,448) for g in nodes]+[(O,0x2a8),(MEMBERS,3312)]
        self.edits = []
        def write(uc,access,p,n,v,user):
            if not STACK-0x2000<=p<=STACK+0x100-n:
                self.edits.append((p,n,v&FULL,uc.reg_read(self.a.UC_ARM_REG_PC)))
        self.hook = self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,write)
        self.call(22246,O)
        require(all(e[0]==PARENT_KIND and e[1]==P for e in self.events) and len(self.events)==13
                and self.get(O+0x21a,1)==bytes([13]) and self.get(O+0x23c,4)==f32(single(1-strength))
                and self.get(O+0x260,4)==bytes([a,a,a,0]) and self.word(O+0x228)==0,
                "Parent class and independent owner inputs")
        require(all(O<=p<=O+0x2a8-n for p,n,_,_ in self.edits),"Preparation writes")
        require(r[22232] in self.trace and (r[14101] in self.trace)==bool(strength),"Environment decision")

    def frame(self,t,nodes):
        r = self.r
        self.edits.clear()
        self.call(22250,O)
        require(not self.events and all(any(a<=p<=a+b-n for a,b in self.allowed)
                                      for p,n,_,_ in self.edits),"Model update write set")
        length = self.condition[-1]
        early = not self.old and length==1
        keep = (8,10,20,5,11) if early else LAST
        live = [j for j in range(5) if t<keep[j]]
        active = sum(t<=n for n in keep)
        hit = Counter(self.trace)
        require(self.word(O+268)==t and self.word(O+272)==0x10001 and self.get(O+252,4)==f32(1)
                and self.word(O+0x1e0)==(5|len(live)<<16)
                and self.word(O+0x1e4)==(4|len({COMPACT[j] for j in live})<<16)
                and self.word(O+4)&7==(1 if live else 3),"Owner time, generator and transform counts")
        require(hit[r[19128]]==hit[r[19158]]==1 and hit[r[22239]]==5 and hit[r[5929]]==active
                and hit[r[6296]]==5*int(t==1) and hit[r[6300]]==len(live)
                and hit[r[6298]]==int(not self.old and 3 in live) and hit[r[6298]+0x59c]==int(early and t==4)
                and hit[r[22241]]==hit[r[6300]+0x94]==0,"Owner, initial, continuing and skipped entries")
        for j,g in enumerate(nodes):
            s = self.word(g+32)
            base = self.base[j]
            last = 4 if early and j==3 else LAST[j]
            active_now = t<last
            expected = words(s,s,0,0) if active_now else words(0,0,s,s)
            require(self.get(g+168,16)==expected and self.word(g+200)==(1|int(j in live)<<16)
                    and self.word(s+20)==min(t,last) and bool(self.word(s+12)&0x4000000)==active_now
                    and self.word(s+16)&0x20000==0,"Age, active flag and list membership")
            require(self.get(g+360,4)==self.get(s+260,4)==base,"Generator and stored base")
            if not self.old and j==3:
                require(self.get(s+176,16)==words(9,length|(length-1)<<16)+
                        f32(clip_time(min(t,6),length),.32),"Animation count, cursor and step")
            expected_slots = []
            if t==1:
                expected_slots += [(s+260,r[6296]+0x15c),(s+244,r[6296]+0x228),(s+240,r[6296]+0x22c)]
            if active_now:
                dest = t&1
                expected_slots.append((s+240+4*dest,r[6300]+(0x1a4 if FADE[j] else 0x1c8)))
                require((self.word(s+12)>>24)&3==2-dest and self.get(s+240+4*dest,4)==update(base,j,t),
                        "Selected bank, gain and final alpha")
                if self.get(s+240+4*dest+3,1)==bytes(1):
                    self.zero.append([j,t])
            actual = [(p,pc) for p,n,_,pc in self.edits if
                      p<s+248 and p+n>s+240 or p<s+264 and p+n>s+260 or p<g+364 and p+n>g+360]
            require(actual==[(g+360,r[22239]+0x368),*expected_slots],"Exact writers and order")
            sample = min(t,last)
            gain,cursor,phase,_,_ = ROWS[j][sample]
            aux = s+self.word(g+188)
            require(self.get(aux,16)==struct.pack("<f6H",single(gain*gain),0,HOLD[j],FADE[j],cursor,0,phase),
                    "Scalar, durations, remaining time and phase")
            for slot in (0,1):
                n = min(t,last-1)
                n -= int((n&1)!=slot)
                require(self.get(s+240+4*slot,4)==(update(base,j,n) if n else base),"Both retained slots")
            if t==1 and self.old and self.condition[0]=="fit":
                require(self.get(s+240,8)==words(BASES[j],ENDPOINTS[j])
                        and self.word(s+260)==BASES[j],"Historical first-update agreement")

    def inspect(self):
        nodes = self.members()
        require(len(nodes)==5 and not hasattr(self,"zero"),"Five registered models once")
        self.zero = []
        for j,g in enumerate(nodes):
            src = self.word(g+48)
            pair = u32((PRIOR if self.old else PRESENT)[j])*2
            require(self.word(src+64)==0 and self.get(src+72,8)==self.get(g+360,8)==pair
                    and self.word(g+376)==src+72 and self.word(g+396)&255==0 and
                    self.word(g+60)&0x4f00f000==0x40001000,"Default pair, gain, no keyed or owner callback")
            require(self.get(self.word(g+52),12)==words(0,HOLD[j],FADE[j]) and self.word(g+200)==1
                    and self.word(g+32)+self.word(g+28)<=MEMBERS+3312,"Verified timing and reservation")
        self.context(nodes)
        for t in range(1,21):
            self.frame(t,nodes)
        self.uc.hook_del(self.hook)
        require(self.zero==[[2,19]] and self.get(MEMBERS+3312,4)==b"end!","Zero alpha before removal")


def historical(m,w,source,typed):
    """Use the archived list and successful typed stand-ins from the release index."""
    require(digest(source)==OLD,"Historical input identity")
    plan = parse(source)
    req = [(j,slot,KIND[t],name) for j,row in enumerate(plan.rows) for slot,t,name in row.requests]
    ids = (226,221,222,223,222)
    require(len(plan.rows)==5 and all(row.kind==5 for row in plan.rows)
            and tuple(row.transform for row in plan.rows)==SOURCE
            and [(j,off,typed[k,n]) for j,off,k,n in req]==[(j,24,a) for j,a in enumerate(ids)],
            "Original five model requests")
    w.ready()
    w.available = {k:v for k,v in typed.items() if v<228}
    w.read_member(source,w.hooks)
    require([(KIND[c],n) for c,n,_ in w.refs]==[(k,n) for _,_,k,n in req],"Archived names and types")
    live = w.word(INSTANCE+112)
    holds = []
    for j,idx in enumerate(ids):
        row = live+56*j
        handle = HANDLE+128*idx
        require(w.word(row)==w.word(row+20)==0 and w.word(row+24)==handle,"Earlier resource rows")
        holds.append(handle)
    m.restart()
    m.put(RESOURCE+100,w.get(INSTANCE+100,48))
    m.put(RESOURCE+104,u32(DATA))
    m.put(RESOURCE+112,u32(STORE))
    m.put(DATA,w.get(w.word(INSTANCE+104),len(source)-48))
    m.put(STORE,w.get(live,5*56))
    m.put(GROUP+0xd1c,u32(32))
    m.put(GROUP+0x698,words(0,9,0,DRIVER+0x500))
    require(m.call("create",MAN)==O and m.call(12557,GROUP,20,O,0,stack=(0,0))==1,"New group")
    m.call(19151,O,RESOURCE,1,FULL,stack=(REQ,P,FULL,REQ+16,4),extra=m.mount_calls)
    nodes = m.members()
    require(m.word(O+0x1ec)==3312 and m.word(O+0x1e4)==0x40004 and m.word(RESOURCE+72)==5
            and m.word(O+0x118)&0x1000000 and len(nodes)==5 and not any(e[0]==REMOVE for e in m.events),
            "Archived owner")
    for j,g in enumerate(nodes):
        require(m.word(g)==m.r["table",6310] and m.get(g+16,4)==h16(j)*2 and
                m.get(g+24,4)==h16(COMPACT[j])+h16(SOURCE[j]) and m.word(g+28)==RESERVE[j] and
                m.word(g+32)==MEMBERS+1216+sum(RESERVE[:j]),"Earlier chain and reservation")
    m.call(21153,RESOURCE)
    m.call(22244,O,1)
    m.call(19130,O,extra=m.mount_calls)
    require([e[2] for e in m.events if e[0]==REMOVE]==nodes+[MEMBERS],"Earlier release order")
    w.close(w.hooks)
    require(w.drops==holds,"Earlier reference pairing")


def compare(im,reg,r,data,order,typed,payload=None):
    old = payload is None
    outcomes = Counter()
    total = 0
    for setup in conditions():
        if old and setup[0] in ("short","long","edge"):
            continue
        m = Observed(im,reg,dict(r))
        w = Early(im,reg)
        m.old,m.payload = old,payload
        m.condition = setup
        if old:
            historical(m,w,data,typed)
        else:
            result = replay(m,w,data,order,typed,None,1)
            require(result["generators"]==5 and not any(result["statuses"]),"Release reference pairing")
        require(m.zero==[[2,19]],"End of native update")
        if setup[0]=="fit":
            outcomes[m.base[2][0]] += 1
        total += 1
        del m,w
        gc.collect()
    require(outcomes==({253:18} if old else {187:4,188:5,189:4,190:4,191:1}),"Discriminating channel")
    one = int(not old)
    return dict(cases=total,owner_steps=20*total,live_visits=51*total-2*one,
                color_visits=51*total-3*one,generator_steps=56*total-2*one,early_removal=one,
                zero_before_release=total,first_writes=5*total,third_rgb={str(x):outcomes[x] for x in sorted(outcomes)})


def load_release(pin,blob,image):
    require(digest(blob)==pin["package_sha256"],"Release identity")
    with zipfile.ZipFile(io.BytesIO(blob)) as f:
        candidates = [a for a in f.namelist() if a.endswith("/data/pl_w14.arc")]
        require(len(candidates)==1 and len(f.infolist())==int(pin["members"]),"Package members")
        raw = f.read(candidates[0])
    triple = inspect_archive(raw)
    n,k,*_,data = list(archive(raw))[227]
    require(triple[2].get((k,n))==227 and k==0x4e397417 and len(data)==144 and data[8:16]==words(128,1)
            and data[20:24]==u32(4),"Typed animation and duration")
    m = Stream(image,pin["region"])
    m.create("rEffectAnim")
    require(m.read(data)==1 and m.transfers==[(144,144)] and m.pos==144 and
            m.get(CLIP+100,8)==words(128,1) and m.live=={m.word(CLIP+108):128},"Stock clip reader")
    payload = m.get(m.word(CLIP+108),128)
    require(payload==data[16:],"Clip body equality")
    m.close()
    return *triple,payload


def survey(images,packages,history=None):
    pins = {r["package_sha256"]:r for r in records(PINS)}
    indexed = {digest(p.read_bytes()):p for p in packages}
    require(len(pins)==len(packages)==6 and set(indexed)==set(pins),"Exactly six different release profiles")
    points = lookup(images)
    rows = mounts(images)
    for reg,r in rows.items():
        for k,v in points[reg].items():
            if isinstance(k,int) or k in ("class","lighting","camera","kind5","label5","check"):
                require(r.setdefault(k,v)==v,"Shared entry identity")
    output = {}
    for key,pin in pins.items():
        reg = pin["region"]
        data,order,typed,payload = load_release(pin,indexed[key].read_bytes(),images[reg])
        output[reg+"-"+pin["platform"]] = compare(images[reg],reg,rows[reg],data,order,typed,payload)
        if reg=="jpn" and pin["platform"]=="Azahar" and history is not None:
            output["archive-jpn"] = compare(images[reg],reg,rows[reg],history.read_bytes(),None,typed)
    require(len(output)==6+int(history is not None),"Cohorts")
    return output


def check():
    results = json.loads(LEDGER.read_text(encoding="utf8"))
    require(set(results)=={"archive-jpn"}|{pin["region"]+"-"+pin["platform"] for pin in records(PINS)},
            "Cohort coverage")
    for group,r in results.items():
        old = group=="archive-jpn"
        total = 20 if old else 23
        one = int(not old)
        require(r==dict(cases=total,owner_steps=20*total,live_visits=51*total-2*one,
                        color_visits=51*total-3*one,generator_steps=56*total-2*one,early_removal=one,
                        zero_before_release=total,first_writes=5*total,
                        third_rgb={"253":18} if old else {"187":4,"188":5,"189":4,"190":4,"191":1}),
                "Private comparison totals")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--packages",nargs="+",required=True,type=Path)
    parser.add_argument("--history",type=Path,help="Optional pinned local earlier EFL")
    args = parser.parse_args()
    from verify_ports import images
    results = survey(images(args.config),args.packages,args.history)
    expected = check()
    if args.history is None:
        del expected["archive-jpn"]
    require(results==expected,"Group replay changed")
    print(json.dumps(results,sort_keys=True))


if __name__=="__main__":
    main()
