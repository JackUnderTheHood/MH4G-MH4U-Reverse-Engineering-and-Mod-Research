"""Derive common resource and stream helpers from regional class paths and synthetic I/O."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import zlib

from native_index import address, records, require
from resource_types import HEAP, TEMP, INSTANCE, STREAM, HERE, GUARD, u32
from resource_streams import Stream, FONT_CONTEXT, minimal, shader
from stock_flow import REGIONS, read_image


def calls(m):
    result = []
    for pc,dest in zip(m.trace,m.trace[1:]):
        if dest != pc+4 and 0x100000 <= pc < m.end and dest < m.end:
            word = m.word(pc)
            if (word>>24)&15 == 11 or word&0x0FFFFFF0 == 0x012FFF30:
                result.append(dest)
    return result


def common(m):
    row = m.entries["rLtShader"]
    m.registrar = m.branch(int(row["registration"],16))
    m.run("register",int(row["initializer"],16))
    install,step = calls(m)
    require(install == m.registrar and m.word(int(row["descriptor"],16)+28) == int(row["type_id"],16),
            "Type installation")
    m.create("rLtShader")
    select,base = calls(m)
    require(m.read(shader()) == 1 and calls(m) == [select],"Shader selector")
    m.close()
    reset,again,drop,last = calls(m)
    require(again == last == select and reset == int(row["slot_3c"],16),"Shader cleanup chain")

    for s in (b"",b"AB",b"rLtShader",b"example123",b"\xfe\x80\x7f"):
        m.put(TEMP,s+b"\0x")
        for seed in (0xFFFFFFFF,0x11223344):
            require(m.run("byte recurrence",step,TEMP,seed) == (~zlib.crc32(s,~seed&0xFFFFFFFF)&0xFFFFFFFF),
                    "Seed or terminator mismatch")

    pool = m.literal(select+4)
    for i in (0,1,2,6,23,32,63):
        m.bind(pool+i*4,HEAP+i*16)
        m.put(TEMP+24,u32(0xE0054243 | (i<<23)))
        require(m.run("six bit selector",select,TEMP) == HEAP+i*16,"Wrong selector")
    for i in (0,1,6):
        m.bind(pool+i*4,HEAP)

    for b in (0,0xAB):
        m.put(TEMP-16,GUARD+bytes([b])*100+GUARD)
        require(m.run("base resource",base,TEMP) == TEMP,"Base return")
        vt = m.word(TEMP)
        require(m.word(vt) == drop and m.word(TEMP+4) == 0x5253 and
                m.get(TEMP+8,64) == bytes([0])+bytes([b])*63 and
                m.get(TEMP+72,28) == struct.pack("<7I",1,0,0x200,0,0,0,0xFFFFFFFF),"Shell fields")
        before = m.get(TEMP+8,92)
        m.run("base cleanup",drop,TEMP)
        require(m.word(TEMP) == vt and m.word(TEMP+4) == 0 and m.get(TEMP+8,92) == before
                and m.get(TEMP-16,16) == m.get(TEMP+100,16) == GUARD,"Base cleanup")
    return dict(register=install,update_name=step,select_heap=select,init_resource=base,drop_resource=drop)


def derive(m):
    m.create("rCnsTinyChain")
    data,extra = minimal(m,m.name)
    require(m.read(data,extra) == 1,"No chain reader")
    reset,make,read,copy,*tail,close = calls(m)
    require(reset == int(m.record["slot_3c"],16) and tail == [read,copy]*3,"Chain stream path")
    m.close()
    row = m.entries["rModel"]
    m.bind(m.literal(int(row["read"],16)+0x5F8),FONT_CONTEXT)
    m.create("rModel")
    data,extra = minimal(m,m.name)
    require(m.read(data,extra) == 1,"No model reader")
    route = calls(m)
    require(route[:3] == [make,read,copy] and route[-1] == close,"Model stream path")
    a = route.index(read,3)
    tell,skip = route[a-2:a]
    require(route[a+1:a+5] == [copy,tell,skip,read],"Model section skips")
    m.close()
    return dict(open_buffer=make,copy_buffer=read,copy_bytes=copy,close_buffer=close,
                tell_buffer=tell,skip_buffer=skip)


def buffers(m,f):
    handle = INSTANCE
    data = bytes(range(1,113))
    service = m.services()
    def execute(label,*args):
        return m.run(label,f[label],handle,*args,stubs=service)

    def begin(source=data):
        m.body = source
        m.pos = 0
        m.cursor = TEMP
        m.freed = []
        m.live = {}
        m.transfers = []
        m.put(handle-16,GUARD+bytes(24)+GUARD)
        require(execute("open_buffer",STREAM,16) == handle,"Expected wrapper")
        scratch = m.word(handle+8)
        require(m.live == {scratch:16} and scratch%128 == 0 and m.get(handle+4,20)
                == struct.pack("<5I",STREAM,scratch,0,0,16),"Buffer fields")
        return m.word(handle)

    def end(pos):
        require(execute("tell_buffer") == pos,"Logical position")
        require(execute("close_buffer") == handle and not m.live and m.pos == pos and
                m.get(handle-16,16) == m.get(handle+24,16) == GUARD,"Seek back unread bytes")

    table = begin()
    require(m.word(table) == f["close_buffer"],"Expected buffer destructor")
    labels = ["half_z","word_1","pair_1","half_s","word_2","pair_2","float32","float64"]
    for i,label in enumerate(labels):
        f[label] = m.word(table+8+4*i)
    out = m.allocate(None,HEAP,32,16,0)
    pos = 0
    for n in (4,3,13,20,16):
        require(execute("copy_buffer",out,n) == n and m.get(out,n) == data[pos:pos+n],"Byte slice")
        pos += n
        require(execute("tell_buffer") == pos,"Read position")
    m.release(None,HEAP,out,0,0)
    execute("skip_buffer",21)
    refills = calls(m)
    require(refills and len(set(refills)) == 1,"Expected only refills")
    f["refill"] = refills[0]
    end(pos+21)

    # Read past the amount cached, but always supply a complete scalar.
    for i,label in enumerate(labels):
        size = (2,4,8,2,4,8,4,8)[i]
        raw = bytes.fromhex("12 F3 A5 42 38 2C 29 C1")[:size]
        value = int.from_bytes(raw,"little",signed=(label == "half_s")) & ((1<<64)-1 if size == 8 else 0xFFFFFFFF)
        begin(raw*9)
        for n in range(9):
            result = execute(label)
            if label.startswith("float"):
                result = m.uc.reg_read(m.a.UC_ARM_REG_S0 if size == 4 else m.a.UC_ARM_REG_D0)
            elif size == 8:
                result |= m.uc.reg_read(m.regs[1])<<32
            require(result == value and all(pc == f["refill"] for pc in calls(m)),f"Scalar path {label}")
        end(size*9)
    begin()
    require(execute("refill") == 1 and m.get(m.word(handle+8),16) == data[:16],"Refill")
    execute("skip_buffer",13)
    require(execute("refill") == 1 and m.get(m.word(handle+8),16) == data[13:29],"Sliding window")
    end(13)
    begin(b"")
    require(execute("refill") == 0,"Empty input")
    end(0)


def copies(m,pc):
    source = bytes((3+7*i)&255 for i in range(1072))
    dest = bytes([0xF0])*1072
    for src in range(4):
        for dst in range(4):
            for n in (0,1,2,3,4,5,7,8,15,16,17,31,32,33,63,64,65,127,259,1025):
                m.put(TEMP,source)
                m.put(TEMP+2048,dest)
                off = 16+dst
                m.run("separate byte copy",pc,TEMP+2048+off,TEMP+16+src,n)
                require(m.get(TEMP+2048,len(dest)) == dest[:off]+source[16+src:16+src+n]+dest[off+n:]
                        and m.get(TEMP,len(source)) == source,"Copy extent or alignment")


def survey(region,image):
    m = Stream(image,region)
    entries = common(m)
    entries.update(derive(m))
    buffers(m,entries)
    copies(m,entries["copy_bytes"])
    return {k:address(v) for k,v in entries.items()},dict(m.summary)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region",required=True,choices=REGIONS)
    p.add_argument("--image",required=True,type=Path)
    a = p.parse_args()
    entries,runs = survey(a.region,read_image(a.image,a.region))
    require(entries == {r["operation"]:r[a.region] for r in records(HERE/"helpers.tsv")},"Helper mismatch")
    print(json.dumps({"region":a.region,"checks":runs}))


if __name__ == "__main__":
    main()
