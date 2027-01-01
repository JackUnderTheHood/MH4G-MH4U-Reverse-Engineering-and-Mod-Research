"""Check glyph directories, page references, duplicate choices and native leaves with local inputs."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from io import StringIO
from pathlib import Path
import struct
from types import SimpleNamespace

from glyph_probes import (Font,FONT,HEAD,PAGE,ROWS,LAYOUT,TEXT,leaf,words,pack,lookup)
from layout_members import HERE,members,stock
from native_index import require
from pose_probes import near,floats
from replay_native import ARENA,STACK,RETURN,u32
from stock_flow import REGIONS,BASE

LFD,TEX = 0x3516C3D2,0x241F5DEB
FILE = HERE/"font-coverage.tsv"
COLUMNS = ("region layer language use rows pages width height tex_format matched missing "
           "unique_repeated different_repeated selected_early selected_late outside window_escape "
           "advance_min advance_max default_present lookup_calls leaf_calls").split()


def parse(d):
    require(d[:8]==b"lfd\0\x03\0\0\0" and len(d)>=40,"Unsupported font")
    n,pages,tail,em,recip,start,at,stop = struct.unpack_from("<IIIIfIII",d,8)
    require(start==40 and 1<=n<65536 and 0<pages<=64 and
            at==40+n*20 and at+36*pages<stop and stop+4*tail==len(d) and abs(recip*em-1)<1e-6,
            "Font directory")
    entries = list(struct.iter_unpack("<5I",d[40:at]))
    keys = [e[0] for e in entries]
    require(keys==sorted(keys) and 32<=keys[0] and keys[-1]<65536 and
            all(not 0xD800<=k<=0xDFFF for k in keys),"Font keys")
    names = []
    for j in range(pages):
        ref = struct.unpack_from("<I",d,at+36*j+4)[0]
        require(at+36*pages<=ref<stop,"Page name offset")
        end = d.index(b"\0",ref,stop)
        require(0<end-ref<=64,"Page name")
        names.append(d[ref:end])
    return entries,names


def dimensions(tex):
    _,ver,shape = struct.unpack_from("<III",tex)
    width,height = (shape>>6)&8191,shape>>19
    require(tex[:4]==b"TEX\0" and ver&4095==0xA5 and shape&63==1 and tex[12]==1 and
            tex[13]==14 and tex[16:20]==bytes(4) and width*height==2*(len(tex)-20),"Font page")
    return width,height,tex[13]


def get_fonts(game,base=False):
    if base:
        game = SimpleNamespace(base=game.base,update=SimpleNamespace(path=game.update.path,entries={}))
    files = [(p,n,d) for p,n,_,d in members(game,{LFD}) if not base or b"end_font" not in n]
    prepared = {(p,n):parse(d) for p,n,d in files}
    require(len(prepared)==len(files),"Duplicate font name in one archive")
    targets = {(p,n) for (p,_),(_,names) in prepared.items() for n in names}
    found = {}
    for p,n,_,d in members(game,{TEX}):
        if (p,n) in targets:
            require((p,n) not in found,"Repeated page key")
            found[p,n] = dimensions(d)
    require(found.keys()==targets,"Missing local page")
    for p,n,d in sorted(files):
        records,names = prepared[p,n]
        sizes = {found[p,name] for name in names}
        require(len(sizes)==1,"Page dimensions differ")
        use = "main" if b"end_font" not in n else "credits"+n[-1:].decode("ascii")
        yield p.split("/")[0] if p[:5]!="data/" else "jpn",use,d,records,names,sizes.pop()


def key_map(records):
    """Find duplicate winners by traversing the implicit balanced search tree once."""
    pending = [(0,len(records)-1)]
    found = {}
    while pending:
        first,last = pending.pop()
        mid = (first+last)//2
        key = records[mid][0]
        found.setdefault(key,mid)
        if first<mid:
            pending.append((first,mid-1))
        if mid<last:
            pending.append((mid+1,last))
    return found


def bmp(image,pc,records,winners):
    """The entire bounded lookup leaf is register-only apart from the table and stack."""
    import unicorn as u
    import unicorn.arm_const as a
    c = u.Uc(u.UC_ARCH_ARM,u.UC_MODE_ARM)
    c.ctl_set_cpu_model(a.UC_CPU_ARM_11MPCORE)
    code = image[pc-BASE:pc-BASE+144]
    require(len(code)==144 and 0<len(records)*20<0x150000,"Isolated lookup extent")
    rx = u.UC_PROT_READ|u.UC_PROT_EXEC
    c.mem_map(pc&~4095,8192,rx)
    c.mem_write(pc,code)
    c.mem_map(RETURN,4096,rx)
    c.mem_map(ARENA,0x1D0000,u.UC_PROT_READ)
    c.mem_map(STACK-4096,4096,u.UC_PROT_READ|u.UC_PROT_WRITE)
    c.mem_write(FONT+100,u32(HEAD))
    c.mem_write(HEAD+8,u32(len(records)))
    c.mem_write(HEAD+28,u32(ROWS))
    c.mem_write(ROWS,b"".join(words(*r) for r in records))
    c.reg_write(a.UC_ARM_REG_CPSR,0x13)
    c.reg_write(a.UC_ARM_REG_SP,STACK)
    c.reg_write(a.UC_ARM_REG_LR,RETURN)
    for key in range(65536):
        c.reg_write(a.UC_ARM_REG_R0,FONT)
        c.reg_write(a.UC_ARM_REG_R1,key)
        c.emu_start(pc,RETURN,count=512)
        expected = ROWS+20*winners[key] if key in winners else FONT+104
        require(c.reg_read(a.UC_ARM_REG_PC)==RETURN and c.reg_read(a.UC_ARM_REG_R0)==expected
                and c.reg_read(a.UC_ARM_REG_SP)==STACK,"Native character lookup")
    return 65536


def leaves(m,d,records,winners,names,width,height):
    """Populate a controlled loaded view without asking for real textures or a graphics service."""
    m.setup()
    m.put(HEAD,d[:28]+words(ROWS,PAGE))
    m.put(ROWS,d[40:40+20*len(records)])
    for page in range(len(names)):
        m.put(PAGE+36*page,bytes(12)+pack(1/width,1/height,1,1,1,1))
    keys = sorted(winners)
    total = 0
    m.budget = 80000
    for i in range(0,len(keys),64):
        batch = keys[i:i+64]
        m.prepare(batch)
        require(m.call(18905,LAYOUT,TEXT,len(batch))==1 and m.word(LAYOUT+88)==len(batch),"Leaf count")
        for j,key in enumerate(batch):
            _,p,q,s,_ = records[winners[key]]
            uv = ((p>>8&4095)/width,(p>>20)/height,(q&4095)/width,(q>>12&4095)/height)
            require(m.word(leaf(j)+4)==0x82000000|(p&255) and near(floats(m.get(leaf(j)+48,16)),uv),
                    "Character page or UV window")
        total += 1
    return total


def inspect(m,reg,layer,item,image):
    language,use,d,records,names,(w,h,fmt) = item
    winners = key_map(records)
    counts = Counter(row[0] for row in records)
    repeats = {k:[i for i,r in enumerate(records) if r[0]==k] for k,n in counts.items() if n>1}
    require(all(len(v)==2 for v in repeats.values()),"Unexpected repeated key group")
    distinct = sum(records[a]!=records[b] for a,b in repeats.values())
    early = sum(winners[k]==indices[0] for k,indices in repeats.items())
    outside = escape = 0
    for _,pos,size,_,_ in records:
        x,y = pos>>8&4095,pos>>20
        require(pos&255<len(names),"Unexpected page number")
        outside += int(x>=w or y>=h)
        escape += int(x+(size&4095)>w or y+(size>>12&4095)>h)
    steps = [r[3]&4095 for r in records]
    calls = bmp(image,m.r[23228],records,winners)
    draws = leaves(m,d,records,winners,names,w,h)
    row = [reg,layer,language,use,len(records),len(names),w,h,fmt,len(winners),65536-len(winners),
           len(repeats),distinct,early,len(repeats)-early,outside,escape,min(steps),max(steps),
           int(0xFF1F in winners),calls,draws]
    return row


def survey(titles,images):
    data = lookup(images)
    rows = []
    for reg in REGIONS:
        m = Font(images[reg],reg,data[reg])
        game = stock(titles,reg)
        for layer in (("base","effective") if reg=="jpn" else ("effective",)):
            for item in get_fonts(game,layer=="base"):
                rows.append(inspect(m,reg,layer,item,images[reg]))
    out = StringIO()
    emit = csv.writer(out,delimiter="\t",lineterminator="\n")
    emit.writerow(COLUMNS)
    emit.writerows(sorted(rows))
    return out.getvalue()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--titles",type=Path,required=True)
    cli.add_argument("--config",type=Path,required=True)
    args = cli.parse_args()
    from verify_ports import images
    require(survey(args.titles,images(args.config)).encode()==FILE.read_bytes(),"Font coverage changed")
    print("Verified all listed font directories and native character lookups.")


if __name__=="__main__":
    main()
