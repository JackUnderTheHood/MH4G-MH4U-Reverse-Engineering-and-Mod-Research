"""Exercise stock motion layers on invented clocks, event intervals and empty track sets."""
from __future__ import annotations

import itertools
import struct

from actor_probes import load_word, jump
from entry_checks import recover, targets
from native_index import require
from replay_native import Replay, ARENA, u32, h16
from stock_flow import REGIONS, decode_arm

OWNER = ARENA+0x1000
LAYER = OWNER+0x240
STRIDE = 0x130
SERVICE = ARENA+0x6000
SLOTS = ARENA+0x8000
TABLE = ARENA+0xC000
HEAP = ARENA+0x10000


def f(value):
    return struct.pack("<f",value)


def lookup(images):
    starts = recover(images,{16549:(0,0x11C),16550:(0,0xFC),16551:(0,0x180),16565:(0,0xF8)})
    for reg,row in starts.items():
        img = images[reg]
        targets(img,row,[(16549,0x40,16551),(16549,0x110,16565)])
        tail = row[16549]+0x11C
        pair = decode_arm(tail,load_word(img,tail))
        require(pair and not pair[1] and pair[0]==row[16551]+0x794,
                "Lost the internal clock target")
    return starts


def exercise(img,reg,row):
    m = Replay(img,reg)
    u = m.lib
    internal = row[16551]+0x794
    ident = load_word(img,row[16551]+0x78C)
    origin = load_word(img,row[16551]+0x790)
    pool = load_word(img,row[16550]+0xFC)
    # Zero-track inputs. Supply constants for the branch that processes empty bindings.
    pages = {n&~4095 for loc in (ident,origin,pool) for n in (loc,loc+32)}
    for page in pages:
        require(m.end<page<0x02000000,"Unexpected global data page")
        m.uc.mem_map(page,4096,u.UC_PROT_READ)
    m.uc.mem_write(ident,struct.pack("<4f",0,0,0,1))
    m.uc.mem_write(origin,bytes(16))
    m.uc.mem_write(pool+28,u32(19))

    def invoke(num,*args,stubs=None):
        return m.run(num,row[num],OWNER,*args,stubs=stubs)

    def reset(n=1,step=2,kind=0,owner=True):
        m.put(OWNER,bytes(0x1900))
        m.put(OWNER+0xF0,u32(SERVICE if owner else 0))
        m.put(OWNER+0x234,u32(n)+u32(kind))
        m.put(OWNER+0x14,f(step))

    def setup(i,start,rate,mode=4,tag=0x595,flags=0):
        base = LAYER+i*STRIDE
        m.put(base+4,h16(tag)+h16(flags))
        m.put(base+12,u32(mode))
        m.put(base+0x4C,b"".join(map(f,(start,-9,90,0,rate,0,-17,-18))))
        m.put(base+0x108,struct.pack("<4I",128,256,384,512))
        return base

    # Four event banks. Only bank zero has 100 synthetic single-position intervals.
    m.put(SLOTS+0x40,u32(100)+u32(TABLE))
    m.put(TABLE,b"".join(u32(1<<(k%32))+u32(1) for k in range(100)))
    writes = []

    def old_then_new(uc,access,pc,amount,word,_):
        writes.append((pc-LAYER,amount,word&0xFFFFFFFF))
    m.uc.hook_add(u.UC_HOOK_MEM_WRITE,old_then_new,begin=LAYER+0x4C,end=LAYER+0x53)
    cases = [(12,2,4,14,0x6000),(12,1,4,13,0x2000),(12,0,4,12,0x1000),
             (12,-1,4,11,0x1C00),(12,-2,4,10,0x1E00),(2,-4,4,0,7),
             (12.5,0.25,4,12.75,0x1000),(12.5,2.5,4,15,0xE000),
             (89,2,4,90,0x2000000),(89,3,0,2,0x2000007),(88,2,0,0,0x2000001),
             (12,2,16,12,128)]
    for start,step,mode,now,events in cases:
        reset(step=step)
        setup(0,start,1,mode)
        m.put(LAYER+0xF8,u32(SLOTS))
        writes.clear()
        invoke(16549)
        require(m.trace.index(row[16565]) < m.trace.index(internal) and row[16551] not in m.trace,
                "Hooked the wrong owner of the clock loop")
        require(writes[0]==(0x50,4,int.from_bytes(f(start),"little")) and
                ([v[0] for v in writes[:2]]==[0x50,0x4C] if mode!=16 else len(writes)==1),
                "Unexpected order of cursor stores")
        require(m.get(LAYER+0x4C,8)==f(now)+f(start) and m.get(LAYER+0x18,4)==f(step),
                "New and old clocks were interchanged")
        require(m.word(LAYER+0x108)==events and m.word(LAYER+0x118)==(0 if mode==16 else 128),
                "Interval mask changed")

    for n,enable in itertools.product((0,1,2,3),(0,1)):
        reset(n=n,owner=enable)
        for i in range(4):
            setup(i,10+i,0.5*(i+1))
        invoke(16549)
        for i in range(4):
            applied = enable and i<n
            target = f(10+i+(i+1 if applied else 0))+f(10+i if applied else -9)
            require(m.get(LAYER+STRIDE*i+0x4C,8)==target,"Count or stride overrun")
    for tag in (0xFFFF,0x595):
        reset()
        setup(0,12,1,tag=tag)
        invoke(16549)
        require(m.get(LAYER+0x4C,8)==(f(12)+f(-9) if tag==65535 else f(14)+f(12)),
                "Empty motion tick")

    for begin,step,speed,tag in itertools.product((0,9,89),(-2,0,2),(0.5,1,2),(0x595,0xFFFF)):
        reset(step=step,kind=0x20000000)
        setup(0,begin,speed,tag=tag)
        invoke(16565)
        end = max(0,min(90,begin+step*speed))
        require(m.get(LAYER+0x64,8)==(f(begin)+f(end) if tag!=65535 else f(-17)+f(-18))
                and m.get(LAYER+0x4C,8)==f(begin)+f(-9),"Pose preparation overwrote the playback pair")

    for count,flags,tag in itertools.product((0,1,2),(0,2),(0x595,0xFFFF)):
        reset(n=count)
        for i in range(2):
            setup(i,12,1,tag=tag,flags=flags)
        invoke(16551)
        for i in range(2):
            require(m.word(LAYER+i*STRIDE+6)&2==(0 if i<count else flags),"Binding request")
        require(bool(m.word(OWNER+0x238)&0x20000000)==bool(count and flags and tag!=65535)
                and internal not in m.trace,"Motion binding branch")

    # Only service calls are replaced. The measured logic decides how much to request.
    service = jump(img,row[16550]+0x44)
    require(service==jump(img,row[16550]+0xA0),"Two allocator services")
    allocate,release = row[16551],row[16565]
    m.put(SERVICE,u32(SERVICE+0x100))
    m.put(SERVICE+0x124,u32(allocate))
    m.put(SERVICE+0x138,u32(release))

    for old,new,tracks,present in itertools.product((0,1,2),(0,1,2,3),(0,2),(0,1)):
        reset(n=old,owner=present)
        m.put(OWNER+0x220,u32(tracks))
        for i in range(old):
            m.put(LAYER+i*STRIDE+0x128,u32(HEAP+0x100*i))
        requests = []

        def reserve(machine,instance,size,align,hint):
            require((instance,size,align,hint)==(SERVICE,52*tracks,16,19),"Track allocation")
            ptr = HEAP+0x1000+0x100*len(requests)
            requests.append(ptr)
            machine.put(ptr-4,b"\xDA"*(size+8))
            return ptr

        invoke(16550,new,stubs={service:lambda *_:SERVICE,release:lambda *_:0,allocate:reserve})
        acted = bool(old!=new and tracks and present)
        require(m.word(OWNER+0x234)==new and len(requests)==(new if acted else 0) and
                [e[2] for e in m.events if e[0]==release]==
                ([HEAP+0x100*i for i in range(old)] if acted else []),"Reset or release")
        for i,ptr in enumerate(requests):
            require(m.word(LAYER+i*STRIDE+0x128)==ptr and m.word(LAYER+i*STRIDE+6)&2 and
                    m.get(ptr-4,52*tracks+8)==b"\xDA"*4+bytes(52*tracks)+b"\xDA"*4,"Track memory extent")
    require(set(m.summary)==row.keys(),"Missing layer probe")
    return m.summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Layer count disagreement")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
