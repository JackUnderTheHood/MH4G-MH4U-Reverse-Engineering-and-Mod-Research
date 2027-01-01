"""Rebuild native command boundaries and check the guarded GP insertion point without a GPU."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from itertools import product
from pathlib import Path

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover,targets
from native_index import require
from replay_native import ARENA,u32
from ring_packets import (Lists,LIST,BLOCKS,SCOPE,CONTEXT,HEAP,ROLES,scene,verify,words)
from stock_flow import BASE, REGIONS

CACHE = ARENA+0x1000
OUTPUT = ARENA+0x4000
VIDEO = ARENA+0x10000
GUARD = 0x4B315A37


def lookup(images):
    rows = recover(images,{21252:(0,0xB0),21249:(0,0x68),24500:(0x12C,0x70)})
    for g,r in rows.items():
        im = images[g]
        def val(index,off):
            return load_word(im,r[index]+off)
        targets(im,r,((21252,32,25485),(21252,44,25492),(21252,84,25495),(21252,104,25481),
                      (25492,0x138,10295),(25492,0x16C,25543)))
        r[10296] = tail(im,r[25492]+0x174)
        r["property"] = tail(im,r[25481]+0x1BC)
        r["root"] = val(25492,0x178)
        r["cursor"] = val(25492,0x17C)
        require(r["root"]==val(25481,0x1C0)==val(25495,0x98) and
                r["cursor"]==val(25485,20)==val(25481,0x1C4)==val(25495,0x9C) and
                r["cursor"]+4==val(25492,0x180)==val(25495,0xA0),"Command globals")
        r["write"] = r[21249]+0x78
        r["read"] = r[24500]+0x170
        r["copy"] = r[21249]+0x98
    return rows


class Seal(Batch):
    def __init__(self,im,reg,r):
        super().__init__(im,reg)
        self.r,self.reg = r,reg
        root,cur = r["root"],r["cursor"]
        require(root>BASE+len(im) and self.end<=cur<BASE+len(im)-8,"Command memory")
        rw = self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE
        self.uc.mem_map(root&~4095,8192,rw)
        self.uc.mem_map(HEAP,0x10000,rw)
        self.uc.mem_protect(cur&~4095,4096,rw)
        self.services = {r[i]:lambda *_:0 for i in (10295,10296,"property")}
        self.handoff = None

    def _visit(self,uc,pc,size,user):
        super()._visit(uc,pc,size,user)
        if pc==self.r[25492] and self.handoff:
            self.handoff()

    def call(self,i,*args):
        return self.run(i,self.r[i],*args,stubs=self.services)

    def prep(self,length=40,room=640,index=1,flags=2):
        limit = LIST+length+room
        self.uc.mem_write(self.r["root"]+0x9C,u32(CONTEXT))
        self.uc.mem_write(self.r["root"]+0x168,words(64,index))
        self.uc.mem_write(self.r["cursor"],words(LIST+length,limit))
        self.uc.mem_write(CONTEXT,words(GUARD,LIST-64,limit-LIST+64,0,17,64,limit,8,index,0,0,0x300)+bytes(24))
        self.uc.mem_write(LIST-64,bytes(0x4000))
        self.uc.mem_write(limit+28*index+12,u32(flags))
        self.put(CACHE,bytes(0xD00))
        return limit


def properties(m):
    root,cur = m.r["root"],m.r["cursor"]
    for kind,waiting in product(range(6),(0,1)):
        limit = m.prep(index=waiting)
        m.uc.mem_write(limit,words(kind,LIST,40))
        values = [0x300,0,104,waiting,limit-LIST+64,8,LIST-64,GUARD,LIST+40,17,0,limit,
                  0x310+kind if waiting and kind<5 else GUARD,LIST if waiting and kind==1 else GUARD]
        for code,expected in enumerate(values):
            m.put(OUTPUT,words(GUARD,GUARD))
            m.call(25481,0x200+code,OUTPUT)
            require(m.word(OUTPUT)==expected and
                    m.word(OUTPUT+4)==(40 if code==13 and waiting and kind==1 else GUARD) and
                    not m.events,"Command query")
        for code in (0x1FF,0x20E,0x20F):
            m.put(OUTPUT,words(GUARD,GUARD))
            m.call(25481,code,OUTPUT)
            require(m.get(OUTPUT,8)==words(GUARD,GUARD) and len(m.events)==int(code==0x20E),"Query dispatch")
    for run,active in product((0,1,2),(0,1)):
        m.uc.mem_write(root+0x11,bytes([run]))
        m.uc.mem_write(root+0xA0,u32(CONTEXT if active else 0))
        m.call(25481,0x201,OUTPUT)
        require(m.word(OUTPUT)==int(active and run!=0),"Active command context")
    m.uc.mem_write(root+0xA0,u32(0))
    m.uc.mem_write(root+0x11,bytes(1))
    for length,avail in product(range(0,128,8),(0,8,128)):
        m.prep(0,avail+length,index=2)
        m.call(25485,length)
        require(m.word(cur)==LIST+length,"Command cursor")
        m.uc.mem_write(CONTEXT+32,u32(5))
        m.call(25495,OUTPUT,OUTPUT+4,OUTPUT+8,OUTPUT+12)
        size = length+8*int(bool(length&8) and avail>=8)
        require(m.get(OUTPUT,16)==words(64,size,2,3) and m.word(cur)==LIST+size and
                m.word(CONTEXT+12)==64+length,"Command spans")


def device(m):
    for initial,on in product((0x1F076E,0,64,0xFFFFFFFF,0x12345678),range(3)):
        m.put(VIDEO+0x6BA4,words(GUARD,initial,GUARD))
        m.call("write",VIDEO,on)
        value = (initial&~64)+64*int(on!=0)
        require(m.get(VIDEO+0x6BA4,12)==words(GUARD,value,GUARD) and
                m.call("read",VIDEO)==int(on!=0),"Independent bit accessors")
    for before,value in product((0,2,80),(0,1,2,255)):
        m.put(CACHE+0xC04,words(OUTPUT,before))
        pos = OUTPUT+4*before
        m.put(pos-4,b"\x42"*328)
        m.call(21249,VIDEO,CACHE,value)
        require(m.word(CACHE+0xC08)==before+80 and m.word(pos+176)==(2 if value else 0) and
                m.word(pos+312)==value and m.word(pos-4)==m.word(pos+320)==0x42424242,
                "Geometry command group")


def complete(m,index,length,flag,kind,cache,expected):
    end = m.word(m.r["cursor"])
    limit = m.word(m.r["cursor"]+4)
    job = limit+index*28
    require(m.word(CONTEXT+32)==index+1 and m.word(CONTEXT+20)==end-LIST+64 and
            m.word(CONTEXT+12)==end-LIST+64 and m.word(job)==1 and m.word(job+4)==LIST and
            m.word(job+8)==end-LIST==expected and m.word(job+12)==flag and end<=limit,
            "Native job bounds or flags")
    require(m.get(CACHE+0xC78,16)==words(64,expected,index,1) and m.word(CACHE+0xC88)==cache+1 and
            m.get(CACHE+0xC38+cache*8,8)==words(LIST,expected|((kind&3)<<30)) and
            m.word(CACHE+0xC0C)==length//4,"Cached range")
    require([a[0] for a in m.events]==[m.r[10295],m.r[10296]],"Synchronization boundaries")


def finalize(m):
    for index,length,kind,cache,flag in product((0,2),(8,16,40,64),range(4),(0,3),(0,1)):
        m.prep(0,length+32,index,10)
        m.uc.mem_write(CONTEXT+61,bytes([flag]))
        m.put(CACHE+0xC08,words(length//4,0))
        m.put(CACHE+0xC88,u32(cache))
        m.call(21252,VIDEO,CACHE,kind)
        expected = length+(24 if length&8 else 32)
        complete(m,index,length,8+flag,kind,cache,expected)
    for cached in (2,8):
        m.prep(32,32)
        m.put(CACHE+0xC08,words(8,cached))
        m.uc.mem_write(m.r["cursor"],u32(LIST+4*cached))
        m.call(21252,VIDEO,CACHE,0)
        require((m.r[25485] in m.trace)==(cached!=8),"Delta branch")
        complete(m,1,32,0,0,0,64)


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = Seal(images[reg],reg,r)
        properties(m)
        device(m)
        finalize(m)
        counts = {i:m.summary[i] for i in (21249,21252,25481,25485,25495)}
        require(all(counts.values()) and (not out or out==counts),"Command coverage")
        out = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in out.items()}


def handoff(m,g,t):
    """Enter the linked list expansion at the genuine stock call, with a preselected scope."""
    require((g.root,g.cursor)==(m.r["root"],m.r["cursor"]),"Regional arena")
    for active,room,flag,late in product((1,5),(128,144,160),(2,4),(False,True)):
        roles = ROLES[:active]
        stream,starts,_ = scene(roles,late=late)
        end,limit = g.prepare(roles,stream,starts,room)
        length = end-LIST
        require(m.prep(0,length+4*room,1,flag)==limit,"Job edge")
        m.uc.mem_write(LIST,words(*stream))
        m.put(CACHE+0xC08,words(len(stream),0))
        applied = []
        def relay():
            require(m.word(g.cursor)==end and m.uc.reg_read(m.a.UC_ARM_REG_LR)==m.r[21252]+48,
                    "Native caller and byte cursor")
            g.put(CONTEXT,m.get(CONTEXT,64))
            g.put(LIST,m.get(LIST,limit-LIST+112))
            g.put(g.cursor,m.get(g.cursor,8))
            result = g.run(g.submit,SCOPE,BLOCKS,sum(1<<r for r in roles),limit=200000)
            require(result==(9 if flag&4 else 1),"Linked refusal")
            final = g.word(g.cursor)
            require(end<=final<=limit-32 and g.get(limit,112)==m.get(limit,112),"Job mutation")
            if flag&4:
                require(end==final and g.get(LIST,length)==words(*stream),"Rejected data")
            else:
                extras = {2} if active==1 else {2,4} if room==160 else set()
                verify(stream,[g.word(x) for x in range(LIST,final,4)],roles,extras)
            m.uc.mem_write(LIST,g.get(LIST,final-LIST))
            m.uc.mem_write(g.cursor,u32(final))
            applied.append(final-LIST)
        m.handoff = relay
        m.call(21252,VIDEO,CACHE,2)
        m.handoff = None
        require(len(applied)==1,"Expected one boundary")
        used = applied[0]
        complete(m,1,length,flag&~2,2,0,used+(24 if used&8 else 32))
        require(m.get(LIST,used)==g.get(LIST,used),"Finalizer changed draw payload")
        t["rejected" if flag&4 else "inserted"] += 1
        t["extra_bytes"] += used-length


def integration(programs,guests):
    rows = lookup(programs)
    results = {}
    for pin,blob in guests:
        g = Lists(pin,blob)
        m = Seal(programs[g.region],g.region,rows[g.region])
        t = Counter()
        handoff(m,g,t)
        t["linked_calls"] = g.calls
        t["stock_calls"] = sum(m.summary.values())
        results[m.reg+"-"+g.build] = dict(t)
    require(len(results)==6 and all(r==next(iter(results.values())) for r in results.values()),"Profile differences")
    return results


def main():
    from linked_model import profiles
    from verify_ports import images
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--linked",type=Path,required=True)
    a = parser.parse_args()
    print(json.dumps(integration(images(a.config),profiles(a.linked)),sort_keys=True))


if __name__=="__main__":
    main()
