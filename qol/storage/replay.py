"""Compile selected owner routines with synthetic state and run bounded ARM checks."""

import argparse
from pathlib import Path
import struct
import subprocess
import sys

import prepare as source
from prepare import require


def between(text, start, end):
    a = text.index(start)
    return text[a:text.index(end, a)]


def fixture():
    body = source.storage()
    files, _ = source.Sources().resolve("r2v128-jpn")
    menu = files["source/menu.cpp"].decode().replace("\r\n", "\n")
    # Use the actual layouts, validity checks and accessors. Only session and native
    # storage are fixtures. No game binary, system calls or player files are used.
    return "\n".join((
        "using Byte=unsigned char; using Word=unsigned; using Half=unsigned short;",
        between(menu, "struct Header {", "struct Book {"),
        between(menu, "static Word hashData(const Header*", "static bool nameMatches("),
        "constexpr Word base=0; template<class T> T& At(Byte* p,Word n) { return *reinterpret_cast<T*>(p+n); }",
        "namespace Storage {",
        between(body, "constexpr Word legacy=", "static Record data,probe;"),
        "static Record data; static unsigned selected=1;",
        between(body, "static unsigned count(Byte* c)", "// VBX2"),
        between(body, "static bool valid(Record& v)", "static void clear(unsigned i)"),
        "static bool session; static bool linked(Byte*) {return session;}",
        "namespace Gear {",
        between(body, "constexpr unsigned size=3000", "static Bank bank,check;"),
        between(body, "static unsigned countOf(Byte* c)", "static Cell* at("),
        between(body, "static bool valid(const Bank& b)", "static void inverse()"),
        "}}",
        "static struct {Look equipment[40]; Word presetTone[40][5];} cache;",
        "static Byte* preset(Byte* p,unsigned i) { return p+i*86; }",
        (source.HERE/"sets/slot_access.inc").read_text(encoding="utf8"),
        r'''
// The freestanding validator clears its duplicate-index bitmap with this routine.
extern "C" void* memset(void* p,int v,unsigned n) {
    auto* b=static_cast<volatile Byte*>(p);
    for(unsigned i=0;i<n;++i)b[i]=Byte(v);
    return p;
}
extern "C" unsigned check(unsigned action, Byte* p, unsigned i, unsigned mode) {
    using namespace Storage;
    if(action==0)return count(p)*10000+Gear::countOf(p);
    if(action==1)return valid(*reinterpret_cast<Record*>(p));
    if(action==2)return Gear::valid(*reinterpret_cast<Gear::Bank*>(p));
    session=mode;
    auto* row=gearRow(p,i);
    if(!row)return 0;
    if(i<40)return row==p+86*i && &gearLook(i)==cache.equipment+i &&
        gearTone(i)==cache.presetTone[i] ? 1:99;
    return row==data.rows[i-40] && &gearLook(i)==data.gear+i &&
        gearTone(i)==data.dyes[i] ? 2:99;
}
'''))


def page(gear, length, slot=1, revision=8):
    block = bytearray(59248 if gear else 18216)
    struct.pack_into("<4sII", block, 0, b"VEQ1" if gear else b"VBX2", revision, slot)
    struct.pack_into("<II", block, 40, 17, length)
    if gear:
        struct.pack_into("<3000H", block, 48, *range(3000))
    return block


def seal(block):
    h = 2166136261
    for value in block[:36]+block[40:]:
        h = ((h ^ value) * 16777619) & 0xffffffff
    struct.pack_into("<I", block, 36, h)
    return block


def run(arm, out):
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
    from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
    require(__debug__ and not out.resolve().is_relative_to(source.ROOT), "Use assertions and a new external path")
    out.mkdir()
    def tool(name):
        return str(arm/("arm-none-eabi-"+name+(".exe" if sys.platform=="win32" else "")))
    (out/"fixture.cpp").write_text(fixture(),encoding="utf8")
    subprocess.run([tool("g++"),"-march=armv6k","-marm","-mfloat-abi=soft","-Os","-ffreestanding",
                    "-fno-exceptions","-fno-rtti","-nostdlib","-Wl,-Ttext=0x100000,-e,check",
                    "fixture.cpp","-o","fixture.elf"],cwd=out,check=True)
    subprocess.run([tool("objcopy"),"-O","binary","fixture.elf","fixture.bin"],cwd=out,check=True)
    symbols = subprocess.check_output([tool("nm"),"fixture.elf"],cwd=out,text=True)
    entry, = [int(l.split()[0],16) for l in symbols.splitlines() if l.endswith(" T check")]
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x100000,0x100000)
    cpu.mem_write(0x100000,(out/"fixture.bin").read_bytes())
    start, end = 0x180000, 0x1ff000
    def test(action, data, expected, i=0, mode=0):
        cpu.mem_write(start,bytes(data))
        for reg,val in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_SP,UC_ARM_REG_LR),
                           (action,start,i,mode,end-16,end)):
            cpu.reg_write(reg,val)
        cpu.emu_start(entry,end,count=2000000)
        require(cpu.reg_read(UC_ARM_REG_PC)==end and cpu.reg_read(UC_ARM_REG_R0)==expected,
                f"Unexpected result {action}/{i}/{mode} expected {expected}")
    for flags, items, equipment in ((0,1200,1100),(64,1300,1300),(128,1300,1300),(192,1400,1500)):
        buf=bytearray(0xf224)
        struct.pack_into("<I",buf,0xf220,flags)
        test(0,buf,items*10000+equipment)
        test(1,seal(page(False,items)),1)
        test(2,seal(page(True,equipment)),1)
    for kind,limit in ((False,1200),(True,1100)):
        for invalid in (page(kind,limit,slot=0),page(kind,limit,revision=0),page(kind,limit+1)):
            test(1+kind,seal(invalid),0)
        corrupted=seal(page(kind,limit))
        corrupted[-1]^=1
        test(1+kind,corrupted,0)
    for index in (0,3000):
        buf=page(True,1100)
        struct.pack_into("<H",buf,48+2999*2,index)
        test(2,seal(buf),0)
    buf=page(True,1300)
    buf[6048]=1
    test(2,seal(buf),0)
    for i in (0,39,40,98,99,119,120):
        for linked in (0,1):
            test(3,b"\0",1 if i<40 else 2 if i<120 and linked else 0,i,linked)
    print("PASS 4 unlock combinations, 8 valid and 11 invalid journal pages, 14 set selectors.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm-bin",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    run(args.arm_bin.resolve(),args.out.resolve())
