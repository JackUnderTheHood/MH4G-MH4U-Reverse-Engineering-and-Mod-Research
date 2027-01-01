"""Test selected resource readers on tiny synthetic streams, without a game service."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct

from native_index import records, require
from replay_native import ARENA, STACK, u32
from resource_types import Types, HERE, HEAP, INSTANCE, STREAM, TEMP, GUARD, SERVICE
from stock_flow import REGIONS, read_image

FONT_CONTEXT = ARENA+0x1C0000


class Stream(Types):
    def __init__(self,image,region):
        super().__init__(image,region)
        self.entries = {r["class_name"]:r for r in records(HERE/"dispatch.tsv") if r["region"] == region}
        self.put(HEAP,u32(HEAP+0x100))
        self.put(HEAP+0x124,u32(SERVICE))
        self.put(HEAP+0x120,u32(SERVICE+8))
        self.put(HEAP+0x138,u32(SERVICE+4))
        self.put(STREAM,u32(STREAM+0x100))
        for i in (0x28,0x34,0x48,0x4C,0x60):
            self.put(STREAM+0x100+i,u32(SERVICE+0x100+i))

    def create(self,name):
        self.record = r = self.entries[name]
        self.name = name
        self.size = int(r["size"])
        self.desc = int(r["descriptor"],16)
        self.reader = int(r["read"],16)
        self.delete = int(r["delete"],16)
        self.vt = int(r["vtable"],16)
        self.pos = 0
        self.live = {}
        self.freed = []
        self.transfers = []
        self.cursor = TEMP
        factory = int(r["factory"],16)
        table = self.literal(self.branch(factory+16)+4)
        for i in (0,1,6):
            self.bind(table+4*i,HEAP)
        self.bind(self.desc+28,int(r["type_id"],16))
        self.put(INSTANCE-16,GUARD+bytes(self.size)+GUARD)
        ptr = self.run("fresh",factory,self.desc,stubs={SERVICE:lambda *_:INSTANCE,SERVICE+8:self.allocate})
        require(ptr == INSTANCE and self.word(ptr) == self.vt and self.word(self.vt+44) == self.reader,
                "Reader fixture does not have the expected dispatch")
        self.check_guards(self.size)

    def allocate(self,_,heap,n,alignment,flags):
        require(heap == HEAP and n <= 0x40000 and 0 < alignment <= 0x1000 and
                not (alignment&(alignment-1)),"Unexpected scratch allocation")
        # The two empty model assets request empty arrays. Model that allocator with a null return.
        if n == 0 and self.name == "rModel":
            return 0
        p = (self.cursor+16+alignment-1)&-alignment
        require(p+n+16 < FONT_CONTEXT,"Scratch exhausted")
        self.put(p-16,GUARD+bytes(n)+GUARD)
        self.cursor = p+n+16
        self.live[p] = n
        return p

    def release(self,_,heap,p,c,d):
        require(heap == HEAP,"Unexpected arena")
        if p:
            if p != INSTANCE:
                require(p in self.live,"Unknown or repeated release")
                self.guard(p)
                del self.live[p]
            self.freed.append(p)
        return 0

    def guard(self,ptr):
        require(self.get(ptr-16,16) == self.get(ptr+self.live[ptr],16) == GUARD,"Scratch overwrite")

    def transfer(self,_,stream,dest,n,d):
        require(stream == STREAM and n <= 0x40000,"Unexpected input request")
        body = self.body[self.pos:self.pos+n]
        self.pos += len(body)
        if body:
            require(any(p <= dest and dest+n <= p+s for p,s in self.live.items()) or
                    STACK-0x2000 <= dest <= STACK-n or INSTANCE <= dest <= INSTANCE+self.size-n,
                    "Read destination escaped the fixture")
            self.put(dest,body)
        self.transfers.append((n,len(body)))
        return len(body)

    def seek(self,_,stream,delta,origin,other):
        require(stream == STREAM and origin in (0,1,2),"Unexpected seek")
        signed = delta if delta < 1<<31 else delta-(1<<32)
        self.pos = (0,self.pos,len(self.body))[origin]+signed
        return self.pos

    def services(self):
        return {SERVICE:self.allocate,SERVICE+4:self.release,SERVICE+8:self.allocate,SERVICE+0x134:self.transfer,
                SERVICE+0x128:lambda *_:self.pos,SERVICE+0x148:lambda *_:len(self.body),SERVICE+0x14C:self.seek,
                SERVICE+0x160:lambda *_:0}

    def read(self,body,extra=None):
        self.body = bytes(body)
        value = self.run("stream",self.reader,INSTANCE,STREAM,stubs={**self.services(),**(extra or {})})
        for p in self.live:
            self.guard(p)
        self.check_guards(self.size)
        return value

    def close(self,extra=None):
        self.run("delete",self.delete,INSTANCE,stubs={**self.services(),**(extra or {})})
        require(not self.live and self.freed[-1:] == [INSTANCE] and self.freed.count(INSTANCE) == 1,
                "Unbalanced resource teardown")
        self.check_guards(self.size)


def put(b,at,*values):
    struct.pack_into(f"<{len(values)}I",b,at,*values)


def motion(flags):
    data = bytearray(480)
    struct.pack_into("<4sHHI",data,0,b"LMT\0",67,1,16)
    put(data,16,80,1,8)
    put(data,16+48,flags,160)
    put(data,80,11,0,4,116)
    put(data,112,120)
    for i in range(4):
        put(data,160+72*i+64,1,448+8*i)
        put(data,448+8*i,0,8)
    return data


def message():
    data = bytearray(76)
    data[:4] = b"lmd\0"
    put(data,4,0x1010B,1,0,2,36,44,44,76)
    put(data,44,68,1,1,72,1,1)
    data[68] = 65
    data[72] = 66
    return data


def font():
    data = bytearray(80)
    data[:4] = b"lfd\0"
    put(data,4,3,2)
    put(data,20,0x2468A)
    put(data,28,40,80)
    put(data,40,65)
    put(data,60,66)
    return data


def quest():
    data = bytearray(0xD0)
    data[:8] = b"\xA0\0\0\0v005"
    put(data,40,160,164,168)
    put(data,192,9,1)
    return data


def gui_message():
    data = bytearray(40)
    data[:4] = b"GMD\0"
    put(data,4,0x10201,7,11,13,2,3,5,7,3)
    return data+b"toy\0"+struct.pack("<4I",23,0,27,0)+b"a\0bc\0d\0ef\0g\0"


def header(magic,version,n=512):
    return bytearray(magic+u32(version)+bytes(n-8))


def shader():
    data = header(b"MFX\0",0x640034)
    put(data,8,0xCEC1AA61,0,0,0,44,44,44,64)
    return data


def enemy_command(group=0):
    data = header(b"EMC\0",0x20120804)
    put(data,16+16*group,2,384)
    put(data,388,432)
    put(data,404,464)
    return data


def variant(data,at):
    out = bytearray(data)
    out[at] ^= 1
    return out


def minimal(m,name):
    """Construct small input records with no original model, animation or texture data."""
    extra = {}
    if name == "rQuestData":
        data = quest()
    elif name == "rLayoutFont":
        data = font()
        m.bind(m.literal(m.reader+0x214),FONT_CONTEXT)
        m.put(FONT_CONTEXT+0x338,u32(0x12121313))
    elif name == "rLayoutMessage":
        data = message()
        m.bind(m.literal(m.reader+0x9C),SERVICE+0x170)
        extra[SERVICE+0x170] = lambda *_:1
    elif name == "rMotionList":
        data = motion(0)
    elif name == "rGUIMessage":
        data = gui_message()
    elif name == "rLtShader":
        data = shader()
    elif name == "rEnemyCmd":
        data = enemy_command()
    elif name == "rModel":
        data = header(b"MOD\0",0xE6,132)
        put(data,44,128,128,128)
    else:
        magic,version = {
            "rArchive":(b"ARC\0",19), "rMaterial":(b"MRL\0",32), "rEnemyTuneData":(b"etd\0",1),
            "rEffectList":(b"EFL\0",0x30111104), "rLayout":(b"lyt\0",0x70C),
            "rMhMotionEffect":(b"MEF\0",9), "rChainCol":(b"CCL\0",525848),
            "rCnsTinyChain":(b"CTC\0",22), "rGUI":(b"GUI\0",0x2150C),
            "rGUIFont":(b"GFD\0",0x10905), "rGUIIconInfo":(b"GII\0",65536),
        }[name]
        data = header(magic,version)
        if name == "rMaterial":
            m.bind(m.literal(m.reader+0x78),FONT_CONTEXT)
            m.put(FONT_CONTEXT+0x202C,u32(0xCEC1AA61))
            put(data,16,0xCEC1AA61,28,28)
        if name == "rLayout":
            put(data,36,48,48,48)
            put(data,48,255)
        if name == "rEffectList":
            put(data,8,len(data)-48)
    return data,extra


def basic(m,name):
    if name == "rChainCol":
        fn = int(m.entries[name]["factory"],16)
        m.bind(m.literal(fn+104),FONT_CONTEXT)
    if name == "rModel":
        m.bind(m.literal(int(m.entries[name]["read"],16)+0x5F8),FONT_CONTEXT)
    outcomes = []
    for at in (None,0,4):
        m.create(name)
        data,extra = minimal(m,name)
        body = data if at is None else variant(data,at)
        result = m.read(body,extra)
        p = m.word(INSTANCE+100)
        outcomes.append((result,len(m.live),m.pos))
        require(result in (0,1),"Non-Boolean reader")
        if name == "rQuestData":
            require(m.word(INSTANCE+104) == len(body) and m.get(p,len(body)) == body,
                    "Quest buffer did not preserve the tested input")
        elif at is None:
            require(result == 1,"Expected header admission for "+name)
            if name == "rLayoutMessage":
                require(all(m.word(p+i) == p+mword for i,mword in
                            ((20,36),(24,44),(28,44),(32,76),(44,68),(56,72))),"Message pointer conversion")
            if name == "rLayoutFont":
                require(m.word(p+28) == p+40 and m.word(p+32) == p+80 and m.word(INSTANCE+116) == 0x68A
                        and m.word(INSTANCE+132) == 0x12121313,"Font header mapping")
            if name == "rGUIMessage":
                keys = m.word(INSTANCE+124)
                a = m.word(INSTANCE+132)
                b = m.word(INSTANCE+148)
                offsets = m.word(INSTANCE+152)
                require(m.word(INSTANCE+120) == 2 and m.word(INSTANCE+136) == 3 and
                        m.get(m.word(INSTANCE+140),4) == b"toy\0" and
                        m.get(keys,16) == struct.pack("<4I",23,a,27,a+2) and
                        m.get(offsets,12) == struct.pack("<3I",b,b+2,b+5),"GMD field mapping")
            if name == "rLtShader":
                require(m.transfers == [(44,44),(20,20),(448,448)] and m.word(INSTANCE+104) == p+40,
                        "MFX split")
        m.close()
    return outcomes


def exercise(m):
    # The same reader accepts a single byte without a quest header.
    for body in (b"",b"x"):
        m.create("rQuestData")
        require(m.read(body) == int(bool(body)),"Unexpected quest length gate")
        m.close()

    for flags in (0,1<<24,1<<25,3<<24):
        m.create("rMotionList")
        data = motion(flags)
        require(m.read(data) == 1,"No motion")
        p = m.word(INSTANCE+100)
        fixed = [8,16,68]
        if not flags & (1<<24):
            fixed.extend((92,112))
        if not flags & (1<<25):
            fixed.extend(160+i*72+68 for i in range(4))
        for at in fixed:
            put(data,at,p+struct.unpack_from("<I",data,at)[0])
        require(m.get(p,len(data)) == data,"Motion pointer coverage")
        m.close()

    for callback,version in ((0,0x1010A),(0,0x1010B),(1,0x1010A),(1,0x1010B)):
        m.create("rLayoutMessage")
        data,extra = minimal(m,"rLayoutMessage")
        put(data,4,version)
        if not callback:
            m.bind(m.literal(m.reader+0x9C),0)
        require(m.read(data,extra) == int(version == 0x1010A+callback),"Message version guard")
        m.close()

    for key in (0xCEC1AA61,0xCEC1AA60):
        m.create("rMaterial")
        data,_ = minimal(m,"rMaterial")
        put(data,16,key)
        require(m.read(data) == int(key == 0xCEC1AA61),"Material key comparison")
        m.close()

    for i in range(23):
        m.create("rEnemyCmd")
        require(m.read(enemy_command(i)) == 1,"Command group")
        p = m.word(INSTANCE+100)
        for j in range(23):
            index = m.word(INSTANCE+104+4*j)
            if i == j:
                require(m.live.get(index) == 12 and m.get(index,12) == struct.pack("<3I",p+432,p+464,0),
                        "Enemy command pointer array")
            else:
                require(not index,"Other groups changed")
        m.close()

    for provide in (False,True):
        m.create("rEnemyData")
        m.bind(m.literal(m.reader+0x2710),FONT_CONTEXT)
        m.put(FONT_CONTEXT,u32(FONT_CONTEXT+0x100))
        m.put(FONT_CONTEXT+0x138,u32(SERVICE+0x174))
        m.put(FONT_CONTEXT+0x148,u32(SERVICE+0x178))
        tune = int(m.entries["rEnemyTuneData"]["descriptor"],16)
        ref = FONT_CONTEXT+0x3000 if provide else 0
        m.put(FONT_CONTEXT+0x3064,u32(FONT_CONTEXT+0x3200))
        require(m.read(header(b"emd\0",1),{SERVICE+0x174:lambda *_:ref}) == 1,"EMD admission")
        require([(manager,key,mode) for target,manager,key,_,mode in m.events if target == SERVICE+0x174] ==
                [(FONT_CONTEXT,tune,1)],"Expected ETD request")
        require(m.word(INSTANCE+104) == ref and
                m.word(m.word(INSTANCE+100)+188) == (FONT_CONTEXT+0x3210 if provide else 0),
                "EMD optional tune link")
        m.close({SERVICE+0x178:lambda *_:0})
        require([ptr for target,_,ptr,_,_ in m.events if target == SERVICE+0x178] ==
                ([ref] if provide else []),"Unexpected manager release")


def resets(m):
    fields = {s.split(":")[0]:int(s.split(":")[1],16) for s in
              ("ccl:74 sis:8c emd:64 dtu:64 skst:64 hul:7c tex:d0 grs:9c mrl:64 sksg:64 "
               "ptex:d0 emc:64 etd:64 chn:74 dtt:68 dtm:7c geo2:6c sbc:c4 ctc:a0 dbp:64 "
               "mod:6c set:68 geog:7c sbch:6c lmd:64 lfx:64 lanl:64 skmt:64 arc:64 "
               "dsc:68 dte:0 lmt:64 rtex:d0 atk:64").split()}
    rows = []
    for name,r in m.entries.items():
        if not r["slot_3c"] or r["suffix"] not in fields:
            continue
        suffix = r["suffix"]
        off = fields[suffix]
        handler = int(r["slot_3c"],16)
        factory = int(r["factory"],16)
        if name in ("rChainCol","rChain"):
            m.bind(m.literal(factory+(104 if name == "rChainCol" else 108)),FONT_CONTEXT)
        if suffix == "mod":
            m.bind(m.literal(handler+8),FONT_CONTEXT)
        m.create(name)
        if suffix == "dsc":
            m.bind(m.literal(m.branch(factory+16)+4)+44,HEAP)
        service = m.services()
        if off:
            require(not m.word(INSTANCE+off),"Occupied fixture field")
            if suffix in ("tex","ptex","rtex"):
                m.put(INSTANCE+off,u32(TEMP))
                m.put(TEMP,u32(0)*2+u32(2))
            elif suffix in ("geo2","sbch"):
                m.put(INSTANCE+off,u32(TEMP))
                m.put(TEMP,u32(TEMP+256))
                m.put(TEMP+260,u32(SERVICE+0x190))
                service[SERVICE+0x190] = lambda *_:0
            else:
                slots = (100,112,116,120) if suffix == "dbp" else (off,)
                if suffix == "dbp":
                    m.put(INSTANCE+136,u32(1))
                for pos in slots:
                    m.put(INSTANCE+pos,u32(m.allocate(None,HEAP,512,16,0)))
        if suffix == "dbp":
            pointers = [m.word(INSTANCE+i) for i in slots]
        held = set(m.live)
        m.run("slot 3c",handler,INSTANCE,stubs=service)
        require(m.word(INSTANCE) == m.vt and not m.live and set(m.freed) == held,
                f"Unexpected reset at {name}, {len(m.freed)} of {len(held)} freed")
        if suffix in ("tex","ptex","rtex"):
            require(m.word(TEMP+8) == 1,"Reference should fall by one")
            method = "decrement"
        elif suffix in ("geo2","sbch"):
            require([a for pc,a,_,_,_ in m.events if pc == SERVICE+0x190] == [TEMP],"Child deletion")
            method = "child"
        else:
            method = "release"
            require(held,"Missing allocation")
        if suffix == "dbp":
            require(m.word(INSTANCE+136) == 0 and [m.word(INSTANCE+i) for i in slots] == pointers,
                    "Expected a cleared count and unchanged pointer bits")
        elif off:
            require(m.word(INSTANCE+off) == 0,f"Still bound {suffix}")
        fields_used = "+0x64,+0x70,+0x74,+0x78" if suffix == "dbp" else (f"+0x{off:X}" if off else "")
        after = "retained" if suffix == "dbp" else ("cleared" if off else "")
        rows.append((name,method,fields_used,len(held),after))
        m.close()
    for name in ("rGUI","rGUIFont","rGUIIconInfo","rGUIMessage"):
        if name not in m.entries:
            continue
        m.create(name)
        data,extra = minimal(m,name)
        require(m.read(data,extra) == 1,"GUI fixture not loaded")
        held = set(m.live)
        released = len(m.freed)
        m.run("slot 3c",int(m.record["slot_3c"],16),INSTANCE,stubs=m.services())
        require(held and set(m.freed[released:]) == held and not m.live and m.word(INSTANCE) == m.vt,
                "Loaded GUI reset")
        rows.append((name,"loaded","",len(held),""))
        m.close()
    require({r[0] for r in rows} == {k for k,v in m.entries.items() if v["slot_3c"]},"Missing slot test")
    return rows


def more():
    wide = {}
    for ext,magic,v in [
            ("skmt","skmt",1),("skst","skst",1),("sksg","sksg",1),("mss","MSS",0x20120123),
            ("sbc","SBC",0x77CF8DF8),("ipl","IPL",0x2003),("ips","IPS",0x2003),
            ("scd","SCD",19),("ses","SES",0x20120623),("lcm","LCM",0x1000004),("sdl","SDL",0x10015),
            ("stq","STRQ",34),("sbk","SNDB",11),("srq","SREQ",8),("sai","SAI",7),("lanl","lanl",5),
            ("ean","EAN",0x20100924),("cfl","CFL",1),("rev_ctr","REV",2),("evt","EVT",1),
            ("tex","TEX",0x200000A5),("sis","SIS",6),("sds","SDST",7),("scs","SCST",17),
            ("grw","GRW",0xD44),("gr2","PGRS",0x305000A),("ptex","PTX",0x2C000002)]:
        wide[ext] = header(magic.encode("ascii").ljust(4,b"\0"),v,2048)
    put(wide["skmt"],8,3,1,20)
    put(wide["skmt"],20,3,40,52,64,76)
    put(wide["skmt"],40,104,108,112)
    put(wide["skmt"],76,116,120,124)
    put(wide["skst"],8,1,16,56)
    put(wide["sksg"],8,1,16,2,0,28)
    put(wide["sdl"],8,0xE2316427,0,0,48,1)
    put(wide["stq"],16,24,24)
    put(wide["srq"],12,16)
    put(wide["sai"],12,20)
    put(wide["ean"],8,2032)
    put(wide["tex"],8,1+(8<<6)+(8<<19),0x10B01)
    wide["sbc"][3] = 255
    wide["mss"][16:1040] = b"\xff"*1024
    put(wide["sbc"],12,2)
    put(wide["sbc"],72,0x43485642,0x77B17B24)
    wide["gr2s"] = u32(8)+bytes(6880)
    wide["mca"] = header(b"MADP",5,128)
    put(wide["mca"],8,1,42,22050,0,41,0,0,0,0,128)
    # Do not substitute the native file service in these two stream-only probes.
    wide["moflex"] = bytes(16)
    wide["ase"] = header(b"XFS\0",0x3000F,24)
    for key,n in {"skmt":128,"skst":64,"sksg":32,"mss":1040,"sbc":136,"ipl":36,"ips":52,
                  "scd":40,"ses":16,"lcm":1032,"sdl":53,"stq":24,"sbk":20,"srq":16,"lanl":12,
                  "cfl":12,"rev_ctr":12,"evt":8,"tex":52,"sis":60,"sds":16,"scs":16,
                  "grw":26,"gr2":92}.items():
        wide[key] = wide[key][:n]
    return wide

def additional(m):
    names = {r["suffix"]:k for k,r in m.entries.items() if r["population"] != "registered"}
    rows = []
    for suffix,data in more().items():
        samples = (None,0,4) if suffix not in ("ase","moflex") else (None,)
        if suffix == "sbc":
            samples += (72,76)
        if suffix == "sdl":
            samples += (8,)
        for at in samples:
            m.create(names[suffix])
            extra = {}
            if suffix == "sdl":
                m.bind(m.literal(m.reader+0x84),FONT_CONTEXT)
                m.put(FONT_CONTEXT+0x618,u32(0xE2316427))
            elif suffix in ("mca","ase","moflex"):
                m.put(STREAM+0x114,u32(SERVICE+0x114))
                m.put(STREAM+0x118,u32(SERVICE+0x118))
                m.put(FONT_CONTEXT,u32(0)+u32(1)+bytes(32))
                extra = {SERVICE+0x114:lambda *_:FONT_CONTEXT,SERVICE+0x118:lambda *_:0}
            elif suffix in ("tex","ptex"):
                if suffix == "tex":
                    m.bind(m.literal(m.reader+0x444),FONT_CONTEXT)
                    # Keep the optional manager absent even after a different reader used one.
                    m.bind(m.literal(m.reader+0x12C),0)
                extra[SERVICE] = lambda *_:0
            out = m.read(data if at is None else variant(data,at),extra)
            requested = [(b,c) for pc,_,b,c,_ in m.events if pc == SERVICE]
            if suffix in ("tex","ptex"):
                require(requested == ([(140,16)] if at is None else []) and
                        not m.word(INSTANCE+0xD0),"Unexpected graphics object after null allocation")
            expected = at is None and suffix not in ("tex","moflex","ase")
            require(out == int(expected or (at == 4 and suffix == "gr2s")),"Extra probe outcome")
            case = "fixture" if at is None else "byte"+str(at)
            rows.append((m.name,case,out,len(m.live),m.pos))
            if at is None and suffix in ("skmt","skst","sksg","mca"):
                p = m.word(INSTANCE+100)
                if suffix == "mca":
                    require(p == 1 and m.word(INSTANCE+112) == 22050 and m.word(INSTANCE+124) == 128 and
                            m.word(INSTANCE+128) == 42 and m.word(INSTANCE+136) == 41 and
                            m.live[m.word(INSTANCE+152)] == 128,"MADP header")
                else:
                    changes = {"skmt":(16,24,28,32,36,40,44,48,76,80,84),"skst":(12,16),"sksg":(12,24)}
                    fixed = bytearray(data)
                    for i in changes[suffix]:
                        put(fixed,i,p+struct.unpack_from("<I",data,i)[0])
                    require(m.get(p,len(data)) == fixed,"Keyboard table offsets")
            m.close()
    return rows


def survey(region,image):
    m = Stream(image,region)
    results = []
    names = ["rArchive","rChainCol","rCnsTinyChain","rEffectList","rEnemyCmd","rEnemyTuneData",
             "rLayout","rLayoutFont","rLayoutMessage","rLtShader","rMaterial","rMhMotionEffect",
             "rModel","rMotionList","rQuestData"]
    if region != "jpn":
        names += ["rGUI","rGUIFont","rGUIIconInfo","rGUIMessage"]
    for name in sorted(names):
        out = basic(m,name)
        for which,(result,live,pos) in zip(("fixture","byte0","byte4"),out,strict=True):
            results.append((region,name,which,result,live,pos))
    results.extend((region,*r) for r in additional(m))
    exercise(m)
    require(m.summary["fresh"] == m.summary["stream"] == m.summary["delete"],"Case imbalance")
    clears = [(region,*r) for r in resets(m)]
    return results,clears,dict(m.summary)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region",required=True,choices=REGIONS)
    p.add_argument("--image",required=True,type=Path)
    a = p.parse_args()
    rows,clears,summary = survey(a.region,read_image(a.image,a.region))
    expected = [tuple(r.values()) for r in records(HERE/"streams.tsv") if r["region"] == a.region]
    require(expected == [tuple(map(str,r)) for r in rows],"Reader outcome differs")
    released = [tuple(r.values()) for r in records(HERE/"release.tsv") if r["region"] == a.region]
    require(released == [tuple(map(str,r)) for r in clears],"Release outcome differs")
    print(json.dumps({"region":a.region,"checks":summary}))


if __name__ == "__main__":
    main()
