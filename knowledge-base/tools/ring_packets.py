"""Test the six linked GP policies against generated CPU lists. No GPU submission."""
from __future__ import annotations

import argparse
import json
import struct
from collections import Counter
from itertools import product
from pathlib import Path

from linked_model import Guest, HEAP, profiles, require, u32

SCOPE, BLOCKS, CLAIMS, TARGETS = (HEAP+i for i in (0,64,512,2048))
OWNER, CONTEXT, LIST = HEAP+0x4000, HEAP+0x8000, HEAP+0x9040
ROUTES = {"jpn": (0x010EC750,0x01038E18),
          "usa": (0x0110CEB0,0x01058558), "eur": (0x0110CEB0,0x01058558)}
ROLES = (2,4,1,3,0)
BASE = (0x40,0x83,0xDA,0xF1,0xFC,0x101)
OTHER = (0xC3,0x2B0,0x80,0xF8,0xF9,0xFA,0xFB,0x100,0x104,0x105,0x107,0x229)
INDICES = (65,246,288,209,121)
RGB = (253,227,187,228,253)
CORRECTED = (255,229,188,229,255)
FIVE = (31,OWNER,5)
CANARY = b"\x67"*32


def words(*values):
    return struct.pack("<%dI"%len(values),*values)


def packet(reg,value,mask=15):
    return [value,(mask<<16)|reg]


def scene(roles,alpha=135,change=None,late=False,unit=1):
    """Independent fixtures, one indexed terminal per claimed 26-word block."""
    stream,starts,ends = [],{},{}
    for role in roles:
        state = dict(zip(BASE+OTHER,(0,0x11000026,1,0x200,0,0x16160000 if role==1 else 0x76760000,
                         0x81000000+RGB[role]*0x10101,0x50,unit,0x0EED0FDF,0x200,0x10009,
                         (alpha<<24)|0xABCDEF,0xE40100,0,0,0xF51,0),strict=True))
        if change:
            state.update({k:v for k,v in change.items() if k!=0x25F})
        for reg in sorted(state,key=lambda r:r!=0x229):
            val = state[reg]
            if val is not None:
                stream.extend(packet(reg,val))
        starts[role] = len(stream)
        terminal = 24 if late else 14
        block = packet(0,0,0)*13
        block[terminal-6:terminal+2] = (packet(0x25F,(change or {}).get(0x25F,1))+packet(0x228,INDICES[role])+
                                         packet(0x245,0,1)+packet(0x22F,1))
        ends[role] = len(stream)+terminal
        stream.extend(block)
        stream[ends[role]+2:ends[role]+4] = packet(0x245,1,1)
    stream.extend(packet(0,0,0)*4)
    return stream,starts,ends


def decode(stream):
    """Read one word per command in these test lists, applying individual byte enables."""
    state,draws = {},[]
    require(len(stream)%2==0,"Command size")
    for value,tag in zip(stream[::2],stream[1::2]):
        require(tag>>20==0,"Fixture includes a multiword packet")
        reg = tag&65535
        mask = sum(255<<(i*8) for i in range(4) if tag&(1<<(16+i)))
        if mask:
            state[reg] = (state.get(reg,0)&~mask)|(value&mask)
        if reg==0x22F:
            require(value==1 and mask==0xFFFFFFFF,"Indexed terminal")
            draws.append(state.copy())
    return state,draws


def verify(stream,result,roles,extras):
    end,old = decode(stream)
    final,draws = decode(result)
    require(end==final and len(draws)==len(roles)+len(extras),"Effective state or draw count")
    for role,previous in zip(roles,old,strict=True):
        active = draws.pop(0)
        test = dict(previous)
        test.update(zip(BASE,(2 if role==4 else 0,
                        0x21000026 if test.get(0x80,1)&1 else 0x20101106,
                        1 if role in (0,3) else 0x10001,0,int(role in (0,2,3)),0x76760000),strict=True))
        test[0xC3] = 0x81000000+CORRECTED[role]*0x10101
        if role in (0,3):
            test[0x2B0] = 0x40
        require(test==active and active[0x228]==INDICES[role],"Unexpected base draw")
        if role in extras:
            test[0x101] = 0x10160000
            test[0xFB] = (((previous[0xFB]>>24)+2)//4<<24)|(previous[0xFB]&0xFFFFFF)
            require(test==draws.pop(0),"Emission or byte mask")


class Lists(Guest):
    def __init__(self,pin,data):
        super().__init__(pin,data)
        self.root,self.cursor = ROUTES[self.region]
        self.page(self.root+0x9C,writable=True)
        self.page(self.cursor,8,writable=True)
        self.submit = self.sym("14BSubmitPendingE")
        self.resolve = self.sym("13GpBNativeList7ResolveE",code=True)
        self.expand = self.sym("13ExpandPendingE")
        self.scope = self.sym("13BScopeCurrentE")
        self.delegate(self.find("svcQueryMemory",local=False),self.mapping)
        self.put(SCOPE,words(*FIVE))
        self.limit = None

    def sym(self,token,code=False):
        return self.find(lambda n:token in n and (not code or "_ZN" in n))

    def mapping(self,g,info,page,ptr,unused):
        require(g is self and HEAP<=ptr<HEAP+0x400000,"Synthetic page only")
        size = (self.limit-LIST) if ptr==LIST and self.limit is not None else 0x10000
        self.put(info,words(ptr,size,3,0))
        self.put(page,u32(0))
        return 0

    def prepare(self,roles,stream,starts,room=160):
        raw = words(*stream)
        end = LIST+len(raw)
        limit = end+4*room
        self.put(self.root+0x9C,u32(CONTEXT))
        self.put(CONTEXT,words(0,LIST-64,limit-LIST+64,0,0,64,limit,4,1,0,0,0,0,0))
        self.put(self.cursor,words(end,limit))
        self.put(LIST-32,CANARY+raw+b"\xAF"*1024)
        self.put(limit,bytes(112))
        self.put(limit+12,u32(4))
        self.put(limit+28+12,u32(2))
        self.put(BLOCKS,words(*(LIST+starts[r]*4 if r in roles else 0 for r in range(5))))
        for i,r in enumerate(sorted(roles)):
            pos = starts[r]
            self.put(CLAIMS+124*i,words(*FIVE,LIST+pos*4,r,*stream[pos:pos+26]))
        return end,limit

    def seal(self,roles,stream,starts,room=160,expected=1,mutate=None):
        initial,limit = self.prepare(roles,stream,starts,room)
        mask = sum(1<<r for r in roles)
        if mutate:
            mutate(self,initial,limit)
        old = self.get(LIST-32,limit-LIST+32+112)
        before = self.word(self.cursor)
        actual = self.run(self.submit,SCOPE,BLOCKS,mask,limit=200000)
        require(actual==expected,f"Seal code {actual}, expected {expected}")
        end = self.word(self.cursor)
        if expected!=1:
            require(before==end and self.get(LIST-32,len(old))==old,"Rejected list changed")
            return []
        require(initial<end<=limit-32 and self.word(self.cursor+4)==limit and
                self.get(LIST-32,32)==CANARY and self.get(end,limit-end+112)==old[end-LIST+32:],
                "Pending cursor, headroom or job")
        return list(struct.unpack("<%dI"%((end-LIST)//4),self.get(LIST,end-LIST)))


def order_and_masks(g,t):
    from itertools import permutations
    for roles in permutations(ROLES):
        stream,starts,_ = scene(roles)
        verify(stream,g.seal(roles,stream,starts),roles,{2,4})
        t["permutations"] += 1
    stream,starts,ends = scene(ROLES)
    def exercise(seq,prefix,expected=1):
        return g.seal(ROLES,prefix+seq,{r:x+len(prefix) for r,x in starts.items()},expected=expected)
    for reg in (0x10,0x23C,0x23D):
        exercise(stream,packet(reg,1),9)
        exercise(stream,[0,0x801F0000|reg-1,1,0],9)
        t["list_refused"] += 2
    for header in (0x100F0000,0x200F0000,0x400F0000,0x0FF00000):
        changed = stream[:]
        changed[-1] = header
        exercise(changed,[],9)
        t["list_refused"] += 1
    for reg in (*BASE,0xFB):
        pos = stream.index(0xF0000|reg)-1
        old = stream[pos]
        for mask in range(16):
            changed = stream[:]
            changed[pos+1] = reg|mask<<16
            if mask!=15:
                if reg in BASE:
                    exercise(changed,[],9)
                    t["incomplete_base"] += 1
                else:
                    result = exercise(changed,[])
                    require(len(result)==len(stream)+136,"Single emission survivor")
                    _,draws = decode(result)
                    require([s[0x228] for s in draws]==[288,121,121,246,209,65],"Role-specific admission")
                    t["single_extra"] += 1
            prefix = packet(reg,old,mask^15)
            verify(prefix+changed,exercise(changed,prefix),ROLES,{2,4})
            t["complementary"] += 1
    for pos in (ends[2]+2,ends[4]+2):
        changed = list(stream)
        changed[pos] = 0
        result = exercise(changed,[])
        require(len(result)==len(stream)+136,"Lost post-draw check")
        t["single_extra"] += 1


def opening(g,t):
    gp = g.sym("9gpEnabledE")
    trace = g.sym("fiveEventTraceE")
    globals_ = [g.sym(part) for part in ("sustainGenerationE","nativeOwnerE","nativePassesE")]
    for p,v in zip(globals_,(31,OWNER,1)):
        g.put(p,u32(v))
    families = {1:(11,28),2:(52,10,53,56),4:(6,27,13,18,37,57,58,61,64,76)}
    known = {op<<16|0x400:bit for bit,codes in families.items() for op in codes}
    for action,flags,value in product((*known,0x60000,0x9E0000,0x9F0000,0xA00000,0xD0401),
                                       (0,1,16,19,0x2000,0x2010,0x2013),range(8)):
        g.put(gp,u32(value))
        g.put(trace+32,words(action,flags))
        window = (action==0x60000 and flags&0x2010==16 or
                  action in (0x9E0000,0x9F0000,0xA00000) and flags&16)
        eligible = bool(value&4 and (window or value&known.get(action,0)))
        require(g.run(g.scope,SCOPE)==eligible,"Presentation gate")
        t["scope"] += 1
        t["eligible"] += int(eligible)
    g.put(gp,u32(7))
    g.put(trace+32,words(0xB0400,0))
    for i,p in enumerate((*globals_,SCOPE,SCOPE+4,SCOPE+8)):
        saved = g.get(p,4)
        g.put(p,u32(0 if i==2 or i==5 else 100))
        require(g.run(g.scope,SCOPE)==int(i==5),"Scope identity layer")
        g.put(p,saved)
        t["identity"] += 1


def lists(g,t):
    for mask,late,unit in product(range(1,32),(False,True),(0,1)):
        roles = [r for r in ROLES if mask&(1<<r)]
        stream,starts,ends = scene(roles,late=late,unit=unit)
        count = len(roles)
        g.prepare(roles,stream,starts)
        require(g.run(g.resolve,LIST,len(stream),LIST,SCOPE,stack=(CLAIMS,count,TARGETS),
                      limit=200000)==1,"Direct resolution")
        t["resolve"] += 1
        for k,role in enumerate(roles):
            p = TARGETS+88*k
            require(g.word(p)==ends[role] and g.word(p+4)==role and
                    g.word(p+84)==(34 if role in (2,4) else 0),"Resolved order or alpha")
        extras = set(roles)&{2,4}
        for room in (126,128,142,144,158,160,162):
            expected = 6 if room<128 else 1
            result = g.seal(roles,stream,starts,room,expected)
            t["capacity"] += 1
            if result:
                use = extras if room>=24*count+8+16*len(extras) else set()
                verify(stream,result,roles,use)
                t["positive"] += 1
                t["additional"] += len(use)
    for alpha in range(256):
        stream,starts,_ = scene(ROLES,alpha)
        result = g.seal(ROLES,stream,starts)
        verify(stream,result,ROLES,{2,4} if alpha>=2 else set())
        t["alpha"] += 1
    for reg,bad in ((0xF8,0),(0xF9,1),(0xFA,0),(0x100,0),(0x104,1),(0x105,1),
                    (0x107,0),(0x229,1),(0x25F,0)):
        for value in ([bad,None] if reg!=0x25F else [bad]):
            stream,starts,_ = scene(ROLES,change={reg:value})
            result = g.seal(ROLES,stream,starts)
            verify(stream,result,ROLES,set())
            t["emission_gate"] += 1
    for reg in BASE:
        for value in (0xA0,None):
            stream,starts,_ = scene(ROLES,change={reg:value})
            g.seal(ROLES,stream,starts,expected=9)
            t["base_refused"] += 1
    for value in (0xA0,0x20101106):
        stream,starts,_ = scene(ROLES,change={0x83:value},unit=0)
        verify(stream,g.seal(ROLES,stream,starts),ROLES,{2,4})
        t["disabled_sampler"] += 1
    stream,starts,_ = scene(ROLES)
    for room,extras in ((127,None),(128,set()),(159,set()),(160,{2,4})):
        g.limit = LIST+4*(len(stream)+room)
        result = g.seal(ROLES,stream,starts,expected=7 if extras is None else 1)
        if result:
            verify(stream,result,ROLES,extras)
        t["mapping"] += 1
    g.limit = None


def guards(g,t):
    stream,starts,ends = scene(ROLES)
    for code,addr,val in ((5,g.root+0x9C,0),(6,CONTEXT+48,4),(6,CONTEXT+52,100),
                          (6,CONTEXT+20,65),(6,g.cursor,LIST-8),(7,CONTEXT+24,LIST),
                          (7,CONTEXT+32,4),(8,BLOCKS,LIST-8),(8,BLOCKS+4,LIST+4),
                          (9,LIST+4*ends[0],0),(9,LIST+4*(ends[1]-4),999)):
        g.seal(ROLES,stream,starts,expected=code,mutate=lambda m,a,b:m.put(addr,u32(val)))
        t["submit_refused"] += 1
    g.seal(ROLES,stream,starts,expected=9,mutate=lambda m,a,b:m.put(b+40,u32(4)))
    t["submit_refused"] += 1
    for idx in range(6+26):
        g.prepare(ROLES,stream,starts)
        offsets = (0,4,8,12,16,124+16)
        p = CLAIMS+(offsets[idx] if idx<6 else 20+(idx-6)*4)
        g.put(p,u32(g.word(p)^1))
        old = g.get(LIST,2048)
        require(g.run(g.expand,LIST,len(stream),len(stream)+160,LIST,
                      stack=(SCOPE,CLAIMS,5,0,0,0),limit=200000)==0 and
                g.get(LIST,2048)==old,"Claim mismatch")
        t["claim_refused"] += 1
    for args in ((5,1,0,0),(5,0,1,0),(5,0,0,4),(0,0,0,0),(6,0,0,0)):
        g.prepare(ROLES,stream,starts)
        old = g.get(LIST,2048)
        require(not g.run(g.expand,LIST,len(stream),len(stream)+160,LIST,
                          stack=(SCOPE,CLAIMS,*args)) and g.get(LIST,2048)==old,"List chain")
        t["publication_refused"] += 1


def survey(guests):
    results = {}
    for pin,blob in guests:
        g = Lists(pin,blob)
        t = Counter()
        opening(g,t)
        lists(g,t)
        guards(g,t)
        order_and_masks(g,t)
        t["linked_calls"] = g.calls
        results[g.region+"-"+g.build] = dict(t)
    require(len(results)==6 and all(r==next(iter(results.values())) for r in results.values()),"Profile differences")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--linked",type=Path,required=True)
    a = parser.parse_args()
    print(json.dumps(survey(profiles(a.linked)),sort_keys=True))


if __name__=="__main__":
    main()
