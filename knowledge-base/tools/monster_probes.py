"""Resolve the enemy program chain and test its resource, cursor and request paths on ARM11."""
from __future__ import annotations

import itertools

from actor_probes import load_word, jump
from entry_checks import recover, targets
from native_index import ROOT, records, require
from replay_native import Replay, ARENA, u32, h16
from stock_flow import REGIONS, BASE, decode_arm

O = ARENA+0x1000
S = ARENA+0x5000
MAN = ARENA+0x11000
CELLS = ARENA+0x16000
ROW = ARENA+0x18000
RECORD = ARENA+0x1A000
COMMAND = ARENA+0x1C000
DEFAULT = ARENA+0x1D000
SERVICE = ARENA+0x20000
WORK = ARENA+0x23000
PAYLOAD = ARENA+0x26000
EMD = ARENA+0x2A000
RESULT = MAN+0x9C
FETCH = BASE+0x10


def lookup(images):
    starts = recover(images,{13398:(0,0x330),13428:(0,0x50),13497:(0,0x108),
                             13583:(0,0xB8),15847:(0,0x38),16112:(0,0x210),
                             16164:(0,0x68),16182:(0,0x50),16292:(0,0xAC),16515:(0,0x84)})
    for reg,row in starts.items():
        image = images[reg]
        targets(image,row,[(13583,12,13428),(13583,0x8C,13398),(16112,36,13428),
                           (15847,44,13480),(16182,0x7C,15847),(16182,0xB8,16292)])
        pc = row[16182]+0x15C
        require(decode_arm(pc,load_word(image,pc))==(row[16292],False),"Alternate entry tail")
        require(load_word(image,row[13497]+0x118)==load_word(image,row[13480]+20) and
                load_word(image,row[16112]+0x314)==load_word(image,row[15847]+0x3C),
                "Independent global references changed")
    return starts


def lengths():
    return {int(r["opcode"],16):tuple(int(r[k]) for k in
            ("operand_bytes_mode0","operand_bytes_mode1","operand_bytes_other"))
            for r in records(ROOT/"data-tables/ai/opcodes.tsv") if r["opcode"]!="0xFF"}


def resource_pointers(image,row):
    """The species, EMD name and command resource key tables have distinct identities."""
    def read(p):
        require(BASE<=p<=BASE+len(image)-4,"Key outside this image")
        return load_word(image,p)

    bundles = read(row[13398]+0x330)
    names = read(row[13497]+0x108)
    require(not read(names) and not read(bundles),"Selector zero has no load record")
    for index in range(1,124):
        bundle = read(bundles+4*index)
        sub = read(bundle+32)
        yield index,read(read(names+4*index)),read(sub+12)


def exercise(image,reg,row):
    m = Replay(image,reg)

    def invoke(i,*args,stubs=None):
        return m.run(i,row[i],*args,stubs=stubs)

    def pointer(i,offset):
        return load_word(image,row[i]+offset)

    def call(i,offset):
        return jump(image,row[i]+offset)

    def service(*args):
        return 0

    def actor(index):
        m.put(O,bytes(0x1000))
        m.put(O+0xE28,u32(S))
        m.put(S,bytes(0x8000))
        m.put(S+0x1C0,bytes([index]))

    sizes = lengths()
    require(set(sizes)==set(range(146)),"Opcode domain")
    for opcode,mode in itertools.product(range(256),(0,1,2,255)):
        expected = sizes[opcode][min(2,mode)] if opcode<146 else 255
        require(invoke(16164,opcode,mode)==expected,"Operand length")

    # Supply a synthetic service. Its only positive lookups are EMD and EMC.
    m.put(SERVICE,u32(SERVICE+0x100))
    m.put(SERVICE+0x138,u32(FETCH))
    m.bind(pointer(13398,0x334),SERVICE)
    m.bind(pointer(13398,0x350),WORK)
    m.bind(pointer(13583,0xB8),SERVICE)
    m.bind(pointer(16112,0x314),MAN)
    m.bind(pointer(16112,0x338),0)
    m.bind(pointer(13480,20),CELLS)
    require(pointer(13398,0x334)==pointer(13497,0x10C),"Lookup service")
    cmd_type = pointer(13398,0x364)
    emd_type = pointer(13497,0x110)
    kinds = {r["class_name"]:int(r["descriptor"],16) for r in records(ROOT/"formats/dispatch.tsv")
             if r["region"]==reg}
    require(cmd_type==kinds["rEnemyCmd"] and emd_type==kinds["rEnemyData"],"Resource types")
    m.put(EMD+0x64,u32(RECORD-8))
    m.put(RECORD+16,u32(DEFAULT))

    def fetch(cpu,owner,kind,addr,mode):
        require(owner==SERVICE and mode==1,"Lookup service ABI")
        if kind==cmd_type:
            require(addr==cmd,"Wrong EMC key")
            return COMMAND
        if kind==emd_type:
            require(addr==name,"Wrong EMD key")
            return EMD
        return 0

    stubs = {FETCH:fetch,call(13583,0xA4):service}
    # Build one record per species on the fast allocation path. Cancel unrelated requests.
    for index,name,cmd in resource_pointers(image,row):
        m.put(MAN,bytes(0x1500))
        m.put(CELLS+4*index,u32(ROW))
        m.put(ROW,bytes(12))
        m.put(MAN+0x13A8,u32(0)+u32(2))
        m.put(MAN+0x13B4,u32(WORK+0x10000))
        require(invoke(13497,MAN,index,0,stubs=stubs)==1 and m.word(ROW)==RECORD and
                m.word(MAN+0x13A8)==1 and m.word(WORK+0x10000)==EMD,"EMD publication")
        require(invoke(13480,0,index,1)==RECORD,"Record member zero")
        require(invoke(13398,MAN,RESULT,index,stubs=stubs)==1 and m.word(RESULT+0x5C)==COMMAND
                and m.get(RESULT+1,3)==bytes([2])+h16(index),"EMC record")
        require(sum(e[2]==cmd_type for e in m.events)==1,"Command resource request count")
        require(invoke(13428,MAN,index)==RESULT,"Lookup by selector")

    def reset():
        m.put(MAN,bytes(0x1500))
        m.put(CELLS+4*index,u32(ROW))
        m.put(ROW,u32(RECORD)+bytes(8))
        actor(index)

    require(invoke(13398,MAN,0,1,stubs=stubs)==0 and not m.events,"Missing destination")
    require(invoke(13398,MAN,RESULT,0,stubs=stubs)==0 and not m.events,"Zero descriptor")
    for occupied in range(7):
        reset()
        for slot in range(occupied):
            m.put(RESULT+slot*104+1,bytes([1])+h16(10+slot))
        require(invoke(13583,MAN,index,stubs=stubs)==int(occupied<6),"Slot capacity")
        if occupied<6:
            first = RESULT+104*occupied
            require(m.word(first+0x5C)==COMMAND and m.get(first+1,3)==bytes([2])+h16(index),
                    "First available resource slot")
            require(invoke(13583,MAN,index,stubs=stubs)==1 and not m.events,"Repeat publication")
        else:
            require(not m.events,"Full table performed a lookup")
    reset()
    m.put(RESULT+1,bytes([1])+h16(0xFFFF))
    require(invoke(13428,MAN,0xFFFFFFFF)==RESULT and not invoke(13428,MAN,0xFFFF),
            "Signed slot key")
    for candidate in (0,EMD):
        reset()
        m.put(MAN+0x13AC,u32(2))
        m.put(MAN+0x13B4,u32(WORK+0x10000))
        m.put(EMD+0x64,u32(0))
        m.put(ROW+4,u32(DEFAULT))
        require(invoke(13497,MAN,index,1,stubs={FETCH:lambda *_:candidate})==int(bool(candidate)),
                "Handle rejected or missing")
        require(m.word(ROW+4)==(0 if candidate else DEFAULT) and m.word(ROW)==RECORD,
                "Null payload or missing handle")

    # Only the three resource fields under test are live. Stub the unrelated two-slot setup.
    override = {call(16112,k):service for k in (0x200,0x218)}
    for slot,have,previous in itertools.product((0,5,6),(0,1),(0,1)):
        reset()
        target = RESULT+slot*104
        m.put(target+1,bytes([2])+h16(index))
        m.put(target+0x50,u32(11)+u32(12)+u32(13)+u32(COMMAND if have else 0))
        m.put(S+0x584,u32(77 if previous else 0))
        invoke(16112,O,stubs=override)
        applied = slot<6
        expected = COMMAND if have and applied else (77 if previous else 0)
        require(m.word(S+0x584)==expected and m.word(S+0x57C)==(11 if applied else 0) and
                m.word(S+0x580)==(13 if applied else 0),"Override copy or stale handle")

    for table in (0,DEFAULT):
        for current in (0,COMMAND):
            reset()
            m.put(RECORD+16,u32(table))
            m.put(S+0x584,u32(current))
            require(invoke(15847,O)==(COMMAND+0x68 if current else table),"Script table root")

    for group,entry,other,kind in itertools.product(range(23),(0,1,2),(0,1),range(3)):
        reset()
        m.put(S+0xB04,u32(DEFAULT if kind else 0))
        m.put(DEFAULT+4*group,u32(PAYLOAD if kind==2 else 0))
        m.put(PAYLOAD,u32(12)+u32(17)+u32(0))
        m.put(S+0xB08,b"\x71"*16)
        m.put(S+0xBC0,b"\x18"*8)
        before = bytearray(m.get(S+0xB08,0xC0))
        if kind==2:
            pos = 0xB8 if other else 0
            before[pos:pos+6] = u32((12,17,0)[entry])+bytes([group,entry])
            before[pos+(7 if other else 12)] = 0
        require(invoke(16292,O,group,entry,other)==int(kind==2) and
                m.get(S+0xB08,0xC0)==before,"Commit, sentinel or missing directory")

    init_stubs = {call(16182,k):service for k in (12,40,56,72,80,92,100,0x12C)}
    def view(*args):
        return RECORD
    init_stubs[call(16182,12)] = view
    for root,main,alternate in itertools.product((0,1,2),(0,1),(0,1)):
        reset()
        dest = COMMAND+0x68 if root==2 else DEFAULT
        m.put(S+0x584,u32(COMMAND if root==2 else 0))
        m.put(RECORD+16,u32(DEFAULT if root==1 else 0))
        m.put(dest,bytes(92))
        m.put(dest,u32(PAYLOAD if main else 0))
        m.put(dest+60,u32(PAYLOAD+4 if alternate else 0))
        m.put(PAYLOAD,u32(17)+u32(33))
        invoke(16182,O,0,stubs=init_stubs)
        require(row[16182]+0x70 in m.trace and m.word(S+0xB04)==(dest if root else 0) and
                m.word(S+0xB08)==(17 if root and main else 0) and
                m.word(S+0xBC0)==(33 if root and alternate else 0) and
                m.get(S+0xB0C,2)==bytes(2) and m.get(S+0xBC4,2)==bytes([15,0]),"Initializer")

    m.bind(pointer(16515,0x84),WORK)
    def accept(cpu,actor_ptr,group,number,reason):
        require((actor_ptr,group,number,reason)==(O,7,18,5) and
                cpu.word(cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP))==0xFFFFFFFE,
                "Request handoff and signed argument")
    for action,gate in itertools.product((10,11,12),(0,1,2,255)):
        reset()
        m.put(WORK+0x2F,b"\xfe")
        m.put(S+0x1CA,bytes([action]))
        m.put(S+0x1D9,bytes([gate]))
        invoke(16515,O,7,18,stubs={call(16515,0x74):accept})
        submit = action!=11 and gate==1
        defer = action!=11 and gate!=1
        require(len(m.events)==int(submit) and m.get(S+0x1D8,2)==bytes([int(submit),gate]) and
                m.get(S+0x1CF,3)==(bytes([1,7,18]) if defer else bytes(3)),"Deferred request")
    require(set(m.summary)==row.keys(),"Missing monster entry")
    return m.summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Monster replay disagreement")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
