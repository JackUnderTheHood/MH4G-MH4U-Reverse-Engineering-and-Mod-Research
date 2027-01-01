"""Compare private W14 headers to linked GP submission and a separate stock command queue."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from control_policy import ROOTS
from linked_model import Guest, profiles, HEAP
from native_index import ROOT, require, records, file_hash
from replay_native import STACK, u32, h16
from resource_survey import archive, word, half
from sound_members import REQUEST, BANK, bank_rows, request_rows, selection
import sound_probes as s
import voice_probes as v
from verify_ports import images

PLAYER = HEAP+0x10000
WORK = HEAP+0x20000
MAN = HEAP+0x30000
Q = HEAP+0x40000
RAW,INDEX,B,GROUPS,SAMPLES,MCA = (Q+k*0x3000 for k in range(1,7))
TEMP = HEAP+0x2000
COMMON = b"sound\\se\\pl\\wp\\gaxe\\com\\snd_wp_gaxe_com"
EFFECT = b"sound\\se\\pl\\wp\\gaxe\\com\\wave\\gaxe_fx"
FAMILIES = (0x0b,0x1c,0x34,0x0a,0x35,0x38,0x06,0x1b,0x0d,0x12,0x25,0x39,0x3a,0x3d,0x40,0x4c)
MEMBERS = ROOT.parent/"integrations/valor-flattened-terrain/resources.json"


def layouts(directory,reg):
    expected = json.loads(MEMBERS.read_text(encoding="utf8"))["regions"][reg]["donors"]["data/pl_w14.arc"]
    path = directory/expected
    require(path.is_file() and not path.is_symlink() and file_hash(path)==expected,"Wrong W14 donor")
    pairs = [(kind,body) for name,kind,_,_,_,body in archive(path.read_bytes())
             if name==COMMON and kind in (REQUEST,BANK)]
    require(len(pairs)==len(dict(pairs))==2,"Missing or ambiguous W14 resource")
    data = dict(pairs)
    q,b = data[REQUEST],data[BANK]
    rows = list(request_rows(q))
    groups = tuple(bank_rows(b))
    require(len(rows)==78 and len(groups)==5 and word(b,12)==52 and rows[31][0]==257,
            "Unexpected GP resource revision")
    for key,gain,pitch in ((72,-1.5,0),(82,-2,600),(257,-6,800)):
        ordinal, = (i for i,row in enumerate(rows) if row[0]==key)
        row = rows[ordinal]
        require(row[1:7]==(1,65535,COMMON,0,72,127) and selection(groups,*row[4:7])==(8,) and
                struct.unpack_from("<ffi",q,16+92*ordinal+36)==(gain,gain,pitch),"Cue descriptors")
    p = 20+12*len(groups)
    samples = bytearray()
    for i in range(52):
        k = b.index(0,p)
        if i==8:
            require(b[p:k]==EFFECT and word(b,k+1)==0x67195a2e,"Cue source identity")
        samples.extend(u32(MCA if i==8 else 0)+b[k+1:k+81])
        p = k+81
    return q,b,bytes(samples)


class Submit(Guest):
    def __init__(self,pin,blob,stock,r,parts):
        super().__init__(pin,blob)
        q,b,samples = parts
        self.root,player_type = ROOTS[self.region][3:5]
        self.manager,self.enqueue = r["manager"],r[21007]
        self.reads = []
        self.failed = self.different = None
        self.submissions = []
        self.entry,self.last,self.count,self.attempts,self.outcome = (
            self.find(lambda name:"GpAudioV834L"+term in name)
            for term in ("6SubmitE","14lastGenerationE","6calledE","9attemptedE","7outcomeE"))
        self.delegate(self.find("_ZN18CTRPluginFramework7Process6Read32EmRm",local=False),self.read)
        self.delegate(self.enqueue,self.command)
        self.constants = {self.root:PLAYER,self.manager:MAN}
        for offset in (0,0x44):
            p = self.enqueue+offset
            self.constants[p] = word(stock,p-0x100000)
        self.put(PLAYER,u32(player_type))
        self.put(PLAYER+0xa29c,u32(WORK))
        self.put(PLAYER+0xe08,u32(Q))
        self.put(RAW,q)
        self.put(Q+100,struct.pack("<3I",RAW,78,RAW+16))
        self.put(Q+132,u32(INDEX)+h16(304))
        self.put(INDEX,b"\xff"*608)
        for i,row in enumerate(request_rows(q)):
            require(row[0]<304,"Unbounded request id")
            self.put(INDEX+2*row[0],h16(i))
            self.put(RAW+16+i*92+88,u32(B if row[3]==COMMON else 0))
        self.put(B+100,struct.pack("<4I",5,GROUPS,52,SAMPLES))
        for i in range(5):
            raw = b[20+12*i:32+12*i]
            self.put(GROUPS+12*i,raw[:4]+u32(SAMPLES+84*word(raw,4))+raw[8:])
        self.put(SAMPLES,samples)
        types = {int(d["type_id"],16):int(d["vtable"],16) for d in records(ROOT/"formats/dispatch.tsv")
                 if d["region"]==self.region and d["vtable"]}
        for addr,kind,name in ((Q,REQUEST,COMMON),(B,BANK,COMMON),(MCA,0x67195a2e,EFFECT)):
            self.put(addr,u32(types[kind]))
            self.put(addr+8,name+b"\0")
            self.put(addr+92,u32(kind))

    def read(self,m,p,dest,*_):
        self.reads.append(p)
        if self.failed==len(self.reads):
            return 0
        if p in self.constants:
            n = self.constants[p]
        else:
            require(HEAP<=p<HEAP+0x400000,"Unexpected object read")
            n = self.word(p)
        self.put(dest,u32(n^int(self.different==len(self.reads))))
        return 1

    def command(self,m,manager,resource,key,actor):
        sp = self.cpu.reg_read(self.a.UC_ARM_REG_SP)
        require(self.get(sp,8)==bytes(8) and (manager,resource,key,actor)==(MAN,Q,257,PLAYER),
                "Unexpected request arguments")
        self.submissions.append((manager,resource,key,actor))

    def submit(self,key=0xb0400,flags=0x2013,special=False,reuse=False):
        self.put(PLAYER+0x11a8,u32(key))
        self.put(WORK+240,u32(flags))
        self.put(TEMP,struct.pack("<5I",PLAYER,WORK,key,flags,1))
        self.reads.clear()
        self.submissions.clear()
        count,attempts = self.word(self.count),self.word(self.attempts)
        generation = self.word(self.last)+int(not reuse)
        self.run(self.entry,TEMP,generation,int(special))
        result = self.word(self.outcome)
        require(self.word(self.last)==generation and self.word(self.attempts)==attempts+int(not reuse)
                and self.word(self.count)==count+len(self.submissions),"Cue counters")
        if reuse:
            require(not self.events,"Same-generation work")
        else:
            require(len(self.submissions)==int(result==6),"Outcome and call disagree")
        return result


def drain(stock,reg,r,parts,submitted,full):
    require(submitted==[(MAN,Q,257,PLAYER)],"Expected one enqueue")
    _,_,key,actor = submitted[0]
    m = v.Voice(stock,reg,r)
    m.prepare()
    q,b,samples = parts
    # Mirror the validated pointers into the separate stock CPU. Keep actor as an opaque token.
    m.put(s.DATA,q[16:word(q,12)])
    m.put(s.REQUEST+104,u32(78))
    m.put(s.DATA+31*92+88,u32(s.BANK))
    m.put(s.BANK+100,u32(5)+u32(s.GROUPS)+u32(52)+u32(s.SAMPLES))
    for i in range(5):
        raw = b[20+12*i:32+12*i]
        m.put(s.GROUPS+12*i,raw[:4]+u32(s.SAMPLES+84*word(raw,4))+raw[8:])
    m.put(s.SAMPLES,samples)
    m.put(s.SAMPLES+84*8,u32(s.TOOLS))
    m.put(s.TOOLS,u32(s.INDEX)+bytes(120)+u32(1))
    m.put(s.INDEX+80,u32(m.r[318]))
    m.put(s.INDEX+112,u32(m.r[316]))
    if full:
        m.put(s.QUEUE+48,u32(s.RING+64))
    m.call(21007,s.MAN,s.REQUEST,key,actor,stack=(0,0),stubs=m.ops,allow=((s.RING,64),(s.QUEUE+52,4)))
    if full:
        require(m.word(s.QUEUE+52)==s.RING and m.get(s.RING,64)==bytes(64),"Full ring accepted request")
        return
    require(m.word(s.QUEUE+52)==s.RING+64 and m.word(s.RING+4)==key,"No request")
    # Publish one slot to the consumer. This step is supplied by the fixture.
    m.put(s.QUEUE+56,u32(s.RING+64))
    allow = ((v.V,v.STRIDE),(s.QUEUE+0x340,4),(s.RING,64),(s.QUEUE+48,4),(s.QUEUE+60,4))
    m.call(20835,s.MAN,allow=allow,stubs=m.ops)
    require(m.word(s.QUEUE+0x340)==1 and m.word(v.V+12)==key and m.word(v.V+16)==actor
            and m.word(v.V+120)==800 and m.word(v.V+0x1fc)==s.TOOLS
            and m.word(v.V+0x210)==s.BANK and m.word(v.V+0x290)==s.REQUEST,"Wrong voice")
    for offset in (112,132):
        require(abs(struct.unpack("<f",m.get(v.V+offset,4))[0]-10**(-0.3))<0.000002,"Wrong gain")


def challenge(m,stock,r,parts):
    report = Counter()
    require(m.submit()==6,"Reference submission")
    sequence = m.reads.copy()
    require(sequence[-4:]==[m.root,PLAYER+0xe08,m.manager,WORK+240],"Final identity check")
    for full in (False,True):
        drain(stock,m.region,r,parts,m.submissions,full)
        report["queue_full" if full else "voice"] += 1
    require(m.submit(reuse=True)==6,"Repeated generation")
    for n in range(1,len(sequence)+1):
        m.failed = n
        result = m.submit()
        require(0<result<6 and len(m.reads)==n,"Unreadable input accepted")
        report["read_failure"] += 1
        report[f"refused_{result}"] += 1
    m.failed = None
    require(m.submit(reuse=True)==1,"Refused generation retried")
    for n in range(len(sequence)-3,len(sequence)+1):
        m.different = n
        require(m.submit()==1,"Owner drift accepted")
        report["switched"] += 1
    m.different = None
    for family in FAMILIES:
        for flags in (0x2013,0x2012,0x10):
            require(m.submit((family<<16)+0x400,flags)==(6 if flags==0x2013 else 1),"Standard opening")
            report["standard"] += 1
    for action in (0x9e,0x9f,0xa0,6,0):
        for flags in (0,0x10,0x2000,0x2010,0x2013):
            good = bool(action and flags&16 and (action!=6 or not flags&0x2000))
            require(m.submit(action<<16,flags,True)==(6 if good else 1),"Special opening")
            report["special"] += 1
    for p,bad,decision in ((PLAYER+0xe08,0,3),(Q+100,0,3),(RAW+8,77,3),(Q+136,305,3),
                           (INDEX+512,30<<16,3),(RAW+16+31*92+44,799,3),(GROUPS+8,1,4),
                           (GROUPS+4,SAMPLES+84,4),(B+108,51,4),(SAMPLES+84*8,0,5),
                           (SAMPLES+84*8+8,0x10000,5),(MCA+8,0,5)):
        original = m.get(p,4)
        m.put(p,u32(bad))
        require(m.submit()==decision,"Changed dependency")
        m.put(p,original)
        report["bad_resource"] += 1
    require(m.submit()==6,"Recovery on later generation")
    return dict(report,linked_calls=m.calls)


def survey(stock,guests,directory):
    results = {}
    found = v.lookup(stock)
    for pin,blob in guests:
        g = pin["region"]
        parts = layouts(directory,g)
        m = Submit(pin,blob,stock[g],found[g],parts)
        results[g+"-"+pin["platform"]] = challenge(m,stock[g],found[g],parts)
    require(len(results)==6 and len({tuple(sorted(r.items())) for r in results.values()})==1,
            "Different regional sound coverage")
    return results


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    p.add_argument("--kit-inputs",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(survey(images(a.config),profiles(a.linked),a.kit_inputs),sort_keys=True))
