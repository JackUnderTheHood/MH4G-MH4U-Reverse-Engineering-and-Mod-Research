"""Check single-thread effect scheduling and recursive ownership without OS services."""

from itertools import product

from actor_probes import load_word
from binding_probes import tail
from control_probes import Controls, TEST, MASK
from entry_checks import recover, targets
from native_index import require
from replay_native import u32
from stock_flow import REGIONS


def lookup(images):
    found = recover(images,{12558:(0,0xa0),316:(0,0x38),463:(0,0x24),24319:(0,0x60),19365:(0,0x50)})
    for reg,r in found.items():
        im = images[reg]
        targets(im,r,((12558,0x24,316),(12558,0x94,318),(316,0x1c,463)))
        r["leave"] = tail(im,r[318]+0x18)
        r["global"] = load_word(im,r[12558]+0xa0)
        r["scheduler"] = load_word(im,r[12558]+0xa4)
        r["zone"] = load_word(im,r[24319]+0x60)
        r["camera"] = load_word(im,r[19365]+0x58)
    return found

def ownership(m):
    owner = m.a.UC_ARM_REG_C13_C0_3
    p = TEST+4
    for thread,depth in product((TEST+0x1000,TEST+0x2100),range(1,9)):
        m.uc.reg_write(owner,thread)
        m.put(TEST,u32(0x3232)+u32(1)+bytes(8)+u32(0x6767))
        for i in range(depth*2):
            enter = i<depth
            n = i+1 if enter else 2*depth-i-1
            m.call(316 if enter else 318,p,writes={(p,4),(p+4,4),(p+8,4)})
            expected = u32(MASK if n else 1)+u32(thread if n else 0)+u32(n)
            require(m.get(TEST,20)==u32(0x3232)+expected+u32(0x6767),"Unbalanced recursive owner")
            require((m.r[463] in m.trace)==(i==0) and (m.r["leave"] in m.trace)==(n==0),
                    "Acquisition or final release")
    for n in (1,2,5,99):
        m.put(TEST,u32(n))
        m.call(463,TEST,writes={(TEST,4)})
        require(m.word(TEST)==(-n&MASK),"Uncontended acquire")


def membership(m):
    obj = TEST+0x2000
    m.bind(m.r["scheduler"],TEST)
    m.put(TEST,bytes(0x620))
    m.uc.reg_write(m.a.UC_ARM_REG_C13_C0_3,TEST+0x4000)
    for local,global_lock,num,slot,depth,wanted in product(
            (0,1),(0,1),(0,1,2,8),(0,1,7),(0,1,3),(0,1,2,3)):
        m.bind(m.r["global"],global_lock)
        m.put(TEST+4,u32(1)+bytes(8)+u32(local))
        m.put(TEST+0x614,u32(num))
        m.put(TEST+0x20,bytes(24*8))
        m.put(TEST+0x20+24*slot,u32(obj if depth else 0))
        for j in range(3):
            m.put(obj+0x40*j+12,u32(obj+0x40*(j+1) if j+1<depth else 0))
        guard = local or global_lock
        got = m.call(12558,TEST,obj+0x40*wanted,
                     writes={(TEST+4*k,4) for k in (1,2,3)} if guard else ())
        require(got==int(slot<num and wanted<depth) and m.get(TEST+4,12)==u32(1)+bytes(8),
                "List membership or final ownership")
        require(m.trace.count(m.r[316])==guard==m.trace.count(m.r[318]),"Lock coverage")


def survey(images):
    rs = lookup(images)
    counts = []
    for g,r in rs.items():
        m = Controls(images[g],g,r)
        ownership(m)
        membership(m)
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2] and set(counts[0])=={316,318,463,12558},
            "Uneven scheduler tests")
    return {i:(*(rs[g][i] for g in REGIONS),counts[0][i]) for i in counts[0]}
