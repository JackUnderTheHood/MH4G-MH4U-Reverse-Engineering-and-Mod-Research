"""Independent stock tests of result transfer, visibility, local control and camera target order."""

from itertools import product, permutations
import struct

from actor_probes import load_word
from binding_probes import tail
from control_probes import Controls, PLAYER, DATA, ZONE, CAM, TEST, MASK, real
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, u32, h16
from stock_flow import BASE, REGIONS

CHECK = (4672,11164,15854,18646,18863,18921,19092,20087,21369,21719,21732,21788,
         21812,21862,21865,25621)
SAVE = ARENA+0x50000
QUEST = ARENA+0x70000
MANAGER = ARENA+0x90000
DEFS = ARENA+0xa0000
CARD = ARENA+0xb0000
ACTOR = ARENA+0xc0000
BODY = ARENA+0xd0000
BOX = TEST+0x2000
OUT = TEST+0x3000
RESULT = TEST+0x4000


def lookup(images):
    sizes = {4672:0x28,15854:0xf4,18646:0x5c,18863:0x3c,18921:0x134,
             19092:0x70,20087:0x94,21369:0xb4,21719:0x58,21862:0xa8,
             21865:0x4c,25621:0x38,24319:0x60,18641:0x50,16499:0x30,11722:0x1c,19365:0x50}
    spans = {i:(0,n) for i,n in sizes.items()}
    spans.update({11150:(0x30,0x20),18670:(0x1c,0x30),21732:(4,0x3c),21788:(0x20,0xf4),21812:(0x18,0x3c)})
    found = recover(images,spans)
    for reg in REGIONS:
        r,im = found[reg],images[reg]
        order = r[11150]
        require(all(load_word(im,order+12+4*i)==order+36+12*i for i in range(6)),"Result action slots")
        r[11164] = tail(im,order+0x5c)
        require(im[r[11164]-BASE:r[11164]-BASE+0x34]==
                images["jpn"][found["jpn"][11164]-BASE:found["jpn"][11164]-BASE+0x34],
                "Unrecognized action setter")
        targets(im,r,((21812,0x2c,21785),(21812,0x48,21788),(21788,0x80,21719),
                      (21788,0xd0,21719),(21719,0x78,21732),(21862,0x50,11722),
                      (19092,0x3c,24319),(20087,0x88,20099),(11164,0x34,18892),
                      (4672,0x20,4655),(15854,0x40,13480),(21369,0x1c,13578),
                      (21369,0x2c,15936),(21369,0x64,13578),(21369,0x74,15936)))
        require(tail(im,r[21719]+0x94)==r[21732] and tail(im,r[15936]+0x18)==r[13480],
                "Save and species delegates")
        r[18947] = tail(im,r[18863]+0x3c)
        require(tail(im,r[25621]+0x38)==r[18947],"Group and tint updates disagree")
        r["receipt"] = tail(im,r[18646]+0x5c)
        literal = 0xb8 if reg=="jpn" else 0xb4
        r["best"] = 0xeaa0 if reg=="jpn" else 0xf2a8
        r["appraisal"] = 0xdc1c if reg=="jpn" else 0xe424
        for key,paths in {
            "items":((21862,0xa8),(11722,0x1c),(21719,0x9c),(18670,0x98)),
            "zone":((24319,0x60),(19092,0x70),("receipt",literal)),
            "quest":((18670,0x94),(18646,0x7c)),
            "list":((18646,0x78),("receipt",literal+4)),
            "manager":((21369,0xb4),(15854,0xf8),(15936,0x20)),
            "species":((13480,0x14),),"pad":((20087,0x94),),
        }.items():
            addresses = {load_word(im,r[i]+o) for i,o in paths}
            require(len(addresses)==1,"Inconsistent native root "+key)
            r[key] = addresses.pop()
        r["camera"] = load_word(im,r[19365]+0x58)
        r["char"] = 0x58 if reg=="jpn" else 0x5c
    return found

def cell(item,quantity):
    return struct.pack("<Hh",item,quantity)


def receipt(m):
    r = m.r
    dest = QUEST+r["best"]
    m.bind(r["quest"],QUEST)
    keys = struct.unpack("<44H",m.get(r["list"],88))
    require(keys[-1]==0 and 0 not in keys[:-1] and len(set(keys))==44,"Receipt keys")
    for idx,item in enumerate(keys[:-1]):
        for enabled,mode,current in product((0,1),(0,1,5,6),(keys[0],item,keys[42],0xffff)):
            m.put(ZONE+0x2b,[mode])
            m.put(RESULT+0x1568,(enabled<<idx).to_bytes(8,"little"))
            m.put(dest-4,u32(MASK)+u32(current)+u32(MASK))
            rank = keys.index(current) if current in keys else 43
            change = enabled and mode in (1,5) and idx<rank
            m.call(18646,RESULT,item,writes={(dest,4)} if change else ())
            require((r["receipt"] in m.trace)==bool(enabled) and
                    m.get(dest-4,12)==u32(MASK)+u32(item if change else current)+u32(MASK),
                    "Receipt priority or overwrite")
    for other in (0,65535):
        m.call(18646,RESULT,other)
        require(r["receipt"] not in m.trace,"Missing ID entered receipt")


def ownership(m):
    r = m.r
    m.put(ZONE+0x2b,[0])
    m.put(ZONE+0x2f,[0])
    for deny,limit,pattern in product((0,1,2),(-1,0,1,2,3,4),product((0,1,2),repeat=4)):
        m.put(ZONE+0x5a,[deny])
        m.put(MANAGER+0xaa8,u32(limit&MASK))
        want = 0
        for idx,state in enumerate(pattern):
            ptr = PLAYER+idx*0x1000
            body = DATA+idx*0x800
            m.put(MANAGER+0xa98+4*idx,u32(ptr if state else 0))
            m.put(ptr+0xe30,u32(body))
            m.put(body+0x33,[2-state])
            if deny!=1 and idx<limit and state==2 and not want:
                want = ptr
        require(m.call(19092,MANAGER)==want,"Local owner search")


def camera(m):
    r = m.r
    m.bind(r["manager"],MANAGER)
    m.bind(r["species"],DEFS)
    m.put(ACTOR+0xe28,u32(BODY))
    for key in range(256):
        m.put(DEFS+4*key,u32(DEFS+0x1000+4*key))
        m.put(DEFS+0x1000+4*key,u32(CARD+0x100*key))
        m.put(CARD+0x100*key,u32(key&1))
        m.put(CARD+0x100*key+0x74,real(100))
        m.put(BODY+0x1c0,[key])
        for visible in (0,1):
            m.put(BODY+0x7eec,[visible])
            permitted = visible or key not in (24,79,83,103,110,111)
            require(m.call(15854,ACTOR)==permitted,"Species target rule")
    for category,y,exact,lock in product((3,4,5),(89,90,91),(0,1,2),(0,1,255)):
        m.put(BODY+0x180,real(y))
        m.put(BODY+0x1dd,[exact])
        m.put(BODY+0x1c8,[category])
        m.put(BODY+0x556,[lock])
        want = exact!=1 and not lock and (category!=4 or y>=90)
        require(m.call(15854,ACTOR)==want,"Size or exclusion rule")
        require((r[13480] in m.trace)==(exact!=1 and category==4),"Reference scale lookup")
    for pattern in product((0,1,2),repeat=4):
        slots = [0]*32
        expected = []
        for j,(where,key) in enumerate(zip((0,1,12,31),pattern)):
            if not key:
                continue
            actor = ACTOR+0x1000*j
            body = BODY+0x8000*j
            slots[where] = actor
            m.put(actor+0xe28,u32(body))
            m.put(body+0x1c0,[key])
            if key==1:
                expected.append(actor)
        m.put(MANAGER+0x18,struct.pack("<32I",*slots))
        for n in (0,1,2,3,4,255):
            value = expected[n] if n<len(expected) else 0
            require(m.call(21369,CAM,n)==value,"Camera roster order")


def marks(m):
    r = m.r
    char = SAVE+r["char"]
    flags,extra,seen = char+0xc9b4,char+0xdc88,char+0xf220
    table = m.word(r[21732]+0xb0)
    links = {}
    for i in range(107):
        key,bit = struct.unpack("<Hh",m.get(table+i*4,4))
        if not key:
            break
        if key!=65535 and bit>=0:
            links.setdefault(key,bit)
    require(i==106 and not key and links.get(6)==9,"Save flag crosswalk")
    require(links.get(898)==(None if r["char"]==0x58 else 0),"Western secondary flag")
    for key in sorted(set(links)|{0,1,31,32,33,898,0x31e,0x41a,1500}):
        for old in (0,0xa55a2c3c):
            addr = flags+4*(key//32)
            m.put(addr,u32(old))
            m.put(extra,bytes(16))
            more = links.get(key)
            dests = {(addr,4)}
            if more is not None:
                dests.add((extra+4*(more//32),4))
            m.call(21732,SAVE,key,writes=dests)
            require(m.word(addr)==old|1<<(key%32) and
                    int.from_bytes(m.get(extra,16),"little")== (0 if more is None else 1<<more),
                    "Save flags or secondary link")
    for item,prior in product((1,6,7,31,32,690,960,1935),(0,1)):
        m.put(seen,bytes(244))
        m.put(flags,bytes(256))
        m.put(flags+0x80,u32(prior<<26))
        writes = {(seen+4*(item//32),4)}
        special = 0x31e if item==690 else 0x41a if item==960 and not prior else 0
        if special:
            writes.add((flags+4*(special//32),4))
        m.call(21719,SAVE,char,item,writes=writes)
        require(int.from_bytes(m.get(seen,244),"little")==1<<item and
                m.trace.count(r[21732])==bool(special),"Item history update")
        expect = (prior<<1050) | (1<<special if special else 0)
        require(int.from_bytes(m.get(flags,256),"little")==expect,"Linked save update")

def simulate(rows,item,amount):
    slots = list(rows)
    last = 0
    marked = False
    for match in (item,0):
        for i,(key,qty) in enumerate(slots):
            if key!=match:
                continue
            base = qty if key else 0
            if base>=99:
                continue
            add = min(99-base,amount)
            amount -= add
            slots[i] = (item,base+add)
            last = i
            if not key or not amount:
                marked = True
            if not amount:
                return slots,last,amount,marked
    return slots,last,amount,marked


def box(m):
    r = m.r
    char = SAVE+r["char"]
    history = char+0xf220
    for item,key,n in product((1,87),(1,87),(0,1,2,11)):
        for qty in (-1,0,1,98,99,100):
            rows = [(key,qty),(0,1),(key,3)]+[(0,0)]*8
            m.put(BOX,b"".join(cell(*row) for row in rows))
            room = 0
            for k,q in rows[:n]:
                if k==item and item==87:
                    room = 0
                    break
                room += 99 if not k else 99-q if k==item else 0
                if room>=1000:
                    room = 999
                    break
            require(m.call(21862,SAVE,item,BOX,n)==room&MASK,"Room per item")
            require(m.call(21865,SAVE,item,BOX,n)==(qty&MASK if item==key and n else 0),"First count")
    for invalid in (0,0x790):
        require(m.call(21812,SAVE,invalid,1,0)==0 and m.call(21862,SAVE,invalid,0,100)==0,
                "Invalid deposit item")
    cases = [(0,73),(1,98),(1,99),(2,7)]
    for row,amount in product(product(cases,repeat=3),(1,2,99,100,321)):
        slots,last,left,marked = simulate(row,1,amount)
        m.put(BOX-4,u32(MASK)+b"".join(cell(*c) for c in row)+u32(MASK))
        m.put(OUT,u32(MASK))
        m.put(history,u32(0))
        dests = {(OUT,2),(history,4)}|{(BOX+n,2) for n in range(0,12,2)}
        got = m.call(21788,SAVE,BOX,3,1,stack=(amount,OUT),writes=dests)
        require((got,m.word(OUT),m.word(history))==(left,0xffff0000|last,2*marked) and
                m.get(BOX-4,20)==u32(MASK)+b"".join(cell(*c) for c in slots)+u32(MASK),
                "Two-pass fill and remainder")
    start = char+0x15e
    for mask,nth in product((0,64,128,192),(-1,0,1)):
        count = 1200+100*((mask>>6&1)+(mask>>7&1))
        where = start+(count+nth)*4
        m.put(start,cell(2,99)*1402)
        m.put(where,u32(0))
        m.put(OUT,u32(MASK))
        m.put(history,u32(mask))
        allowed = nth<0
        dests = {(OUT,2),(history,4),(where,2),(where+2,2)}
        got = m.call(21812,SAVE,1,4,OUT,writes=dests)
        require(m.r[21785] in m.trace and m.r[21788] in m.trace and got==(0 if allowed else 4)
                and m.get(where,4)==(cell(1,4) if allowed else u32(0))
                and m.word(OUT)==0xffff0000+(count-1 if allowed else 0),"Last real box slot")

def menu(m):
    r = m.r
    m.bind(r["pad"],DATA)
    for total in range(1,6):
        for row,wrap,key,second in product(range(total),(0,1),(0,1,2,3),(0,1,2,4)):
            m.put(TEST,bytes([row])+bytes([0xab])*3)
            m.put(DATA+0x348,u32(key))
            m.put(DATA+0x35c,u32(second))
            combined = key|second
            shift = -1 if combined&1 else 1 if combined&2 else 0
            goal = row+shift
            if not 0<=goal<total:
                goal = goal%total if wrap else row
            got = m.call(20087,TEST,total,wrap,writes={(TEST,1)},stubs={r[20099]:lambda *_:0})
            require(m.word(TEST)==0xababab00|goal and got==int(row!=goal)
                    and [a[1] for a in m.events]==([5] if got else []),"Cursor or move sound")
    m.put(TEST,u32(DATA)+u32(PLAYER))
    for index,result in product((0,1,2,255,MASK),(0,22)):
        got = m.call(11164,TEST,index,4,stubs={r[18892]:lambda *_:result})
        if index<2:
            arg = m.word(m.word(r[11164]+0x40)+4*index)
            require(got==result and m.events==[(r[18892],m.word(r[11164]+0x44),PLAYER,DATA,arg)],"Label")
        else:
            require(got==0 and not m.events,"Rejected label")
    for ptr,arg in product((0,PLAYER),(0,3,31,MASK)):
        m.put(TEST+0x88,u32(ptr))
        m.call(4672,TEST,arg,stubs={r[4655]:lambda *_:None})
        require(m.events==([(r[4655],TEST,0,ptr,arg)] if ptr else []),"Result cue")


def layers(m):
    # Highest rank comes first. A new equal-rank layer goes before older peers.
    parent = TEST+0x600
    nodes = [TEST+0x100*i for i in range(4)]
    allowed = {(parent+0x1c,4),(parent+0x20,4)}
    allowed |= {(p+off,4) for p in nodes for off in (0x44,0x48,0x4c)}
    for order in permutations(range(4)):
        m.put(parent,bytes(0x60))
        rank = dict(zip(nodes,(0,3,9,3)))
        for p in nodes:
            m.put(p,bytes(0x60))
            m.put(p+0x14,u32(parent))
            m.put(p+0x44,u32(rank[p]<<18|7))
        queue = []
        for i,on in [(i,1) for i in order]+[(i,0) for i in (1,2,0,3)]:
            p = nodes[i]
            if on:
                queue.insert(0,p)
                queue.sort(key=lambda node:-rank[node])
            else:
                queue.remove(p)
            m.call(18921,p,on,writes=allowed)
            m.call(18921,p,on)
            require(m.word(parent+0x20)==(queue or [0])[0] and m.word(parent+0x1c)==(queue or [0])[-1],
                    "Layer endpoints")
            chain = [0]+queue+[0]
            for node in nodes:
                k = chain.index(node) if node in queue else 0
                left,right = (chain[k-1],chain[k+1]) if k else (0,0)
                require(m.get(node+0x44,12)==u32(rank[node]<<18|7|int(bool(k))<<10)+u32(left)+u32(right),
                        "Visibility bit or neighbors")
    record,link,model,extra,child,dirty,color = (TEST+0x800+0x100*i for i in range(7))
    m.put(record,u32(parent)+u32(link))
    m.put(link+8,u32(model))
    m.put(link+0x14,u32(extra))
    m.put(extra+8,u32(child))
    for value,old,active in product((0,1,7,MASK),(0,0xfffffffe,7),(0,dirty)):
        m.put(link+12,u32(active))
        m.put(model+0x24,u32(old))
        stubs = {m.r[18947]:lambda *_:0}
        for index,expected in ((25621,link),(18863,extra)):
            m.put(dirty+0x12,[0])
            m.put(extra+12,u32(active))
            if index==25621:
                m.call(index,record,value,writes={(model+0x24,4),(dirty+0x12,1)},stubs=stubs)
                require(m.word(model+0x24)==(old&~1|int(bool(value))),"Group bit")
            else:
                m.put(color,u32(value))
                m.call(index,record,color,writes={(model+0x38,4),(child+0x18,4),(dirty+0x12,1)},stubs=stubs)
                require(m.word(model+0x38)==m.word(child+0x18)==value,"Mirrored tint")
            require(m.get(dirty+0x12,1)==bytes([3 if active else 0]) and
                    [a[1:3] for a in m.events]==([] if active else [(parent,expected)]),"Refresh route")


def survey(images):
    rs = lookup(images)
    counts = []
    for g,r in rs.items():
        m = Controls(images[g],g,r)
        m.budget,m.seconds = 130000,4
        for part in (receipt,ownership,camera,marks,box,menu,layers):
            part(m)
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2] and set(counts[0])==set(CHECK),"Uneven reward tests")
    return {i:(*(rs[g][i] for g in REGIONS),counts[0][i]) for i in CHECK}
