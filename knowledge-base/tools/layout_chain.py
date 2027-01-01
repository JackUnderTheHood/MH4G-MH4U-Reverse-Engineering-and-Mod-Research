"""Check stock LYT nodes against the regional reader and HUD pool allocator, offline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from actor_probes import load_word
from entry_checks import recover
from hudpool_probes import (Pool,EXT,HOST,MAN,LIMIT,HEAP,POOLS,words,u32,lookup)
from layout_members import (stock,members,LAYOUT,HERE,LENGTHS,REGIONS,word,half,decode)
from native_index import require
from region_fixture import const,zero
from replay_native import ARENA

RAW = ARENA+0x20000
BOUND = 0x28000
FILE = HOST+0x100
TEXTURES = HOST+0x200
DESC = HOST+0x300
KEY = HERE/"layout-capacity.json"


def points(images):
    starts = lookup(images)
    extra = recover(images,{18998:(0,0x208)})
    for reg,r in starts.items():
        r.update(extra[reg])
        r["textures"] = load_word(images[reg],r[18998]+0x298)
    return starts


def audit(data,totals):
    require(len(data)<=BOUND,"Layout length")
    groups,kinds = decode(data)
    fields = struct.unpack_from("<10I",data,8)
    n,slots,glyphs,images,wide,labels,boxes,texture,table,index = fields
    require(48<=texture and texture+slots*8<=table<index and
            index+4*n==len(data) and not any(data[index:]),"Layout sections")
    require((n,glyphs,images,wide,labels,boxes)==(kinds[2],kinds[1]+kinds[3],kinds[0],kinds[5],
                                               kinds[3],kinds[4]),"Header capacities")
    require(slots<=64 and sum(kinds.values())<=1200,"Probe limits")
    totals["files"] += 1
    totals["nodes"] += sum(kinds.values())
    totals["headers"] += glyphs
    totals["groups"] += n
    totals["textures"] += slots
    totals["text"] += labels
    totals["with_text"] += int(labels>0)
    patch = {p:word(data,p)+RAW for p in (36,40,44)}
    for k in range(slots):
        off = texture+k*8
        s = word(data,off+4)
        require(not s or (s<len(data) and data.find(b"\0",s)>s),"Texture name")
        patch[off] = 0
        patch[off+4] = RAW+s if s else 0
        totals["null_textures"] += int(not s)
    count = 0
    p,depth = table,-1
    sequence = []
    while p<=index-4 and word(data,p)!=255:
        tag,layer,code,name = struct.unpack_from("<4I",data,p)
        require(tag<6 and p+LENGTHS[tag]<=index and 0<=layer<=5 and
                (tag==2)==(layer==0) and layer<=depth+1,"Layer stack")
        depth = layer
        sequence.append((tag,layer,code,p))
        if not name:
            require(tag==code==0,"Empty name controls")
            totals["unnamed"] += 1
        else:
            patch[p+12] = RAW+name
        if tag==2:
            patch[index+4*count] = RAW+p
            count += 1
        if tag==3:
            ref,a,b = struct.unpack_from("<3I",data,p+20)
            if ref:
                require(ref%2==0 and a==b>0 and ref+2*b+2<=len(data) and
                        half(data,ref+2*b)==0 and all(half(data,ref+2*j) for j in range(b)),
                        "Nonempty label length")
                patch[p+20] = RAW+ref
                totals["units"] += b
                totals["max_units"] = max(totals["max_units"],b)
            else:
                require(a==b==0,"Empty label")
                totals["empty_text"] += 1
        if tag==5:
            require((word(data,p+120)&15)<6,"Template selection")
        p += LENGTHS[tag]
    require(p<=index-4 and word(data,p)==255 and count==len(groups),"Node end")
    return sequence,patch,(n,len(sequence)-n+labels,images,wide,glyphs,labels,boxes,0)


def reader(m,payload,expected,valid=True):
    r = m.r
    m.put(EXT,bytes(104))
    m.put(FILE,words(DESC))
    m.put(TEXTURES,words(DESC+96))
    m.put(DESC+0x48,u32(r[24717]+16))
    m.put(DESC+0x34,u32(r[24717]+20))
    m.put(DESC+96+0x38,u32(r[24717]+24))
    m.put(RAW,bytes([0xa5])*(len(payload)+32))
    def copy(t,file,dest,n,arg):
        require((file,dest,n)==(FILE,RAW,len(payload)),"Read request")
        t.uc.mem_write(dest,payload)
        return n
    def alloc(t,service,size,align,tag):
        require(size==len(payload) and align==16,"Loader allocation")
        return RAW
    hooks = {**m.services,r[24717]+16:const(len(payload)),r[24717]+20:copy,
             r[24717]+24:zero,m.getraw:alloc}
    res = m.call(18998,EXT,FILE,stubs=hooks,allow=((RAW,len(payload)),(EXT+100,4)))
    require(res==int(valid) and m.word(EXT+100)==(RAW if valid else 0)
            and m.get(RAW+len(payload),32)==bytes([0xa5])*32,"Read result and end")
    if valid:
        copyback = bytearray(payload)
        for offset,value in expected.items():
            struct.pack_into("<I",copyback,offset,value)
        require(m.get(RAW,len(payload))==copyback,"Relocated image")
    else:
        require(m.events[-1][0]==m.free and m.events[-1][2]==RAW,"Reject and release")


def build(m,d,totals):
    sequence,patch,sizes = audit(d,totals)
    m.start()
    reader(m,d,patch)
    m.run_entry(19191,MAN)
    m.put(MAN+0x128,u32(EXT))
    m.run_entry(19177,MAN)
    require(tuple(m.word(p+8) for p in POOLS)==sizes and
            tuple(m.word(p+12) for p in POOLS)==sizes,"Pool use against predicted capacity")
    totals["links"] += sizes[1]
    totals["peak_bytes"] = max(totals["peak_bytes"],m.pos-HEAP)
    totals["peak_steps"] = max(totals["peak_steps"],len(m.trace))
    # Generate the runtime links from the external tag order, including text companions.
    pos = [0]*8
    def take(kind):
        slot = pos[kind]
        pos[kind] += 1
        return m.address(kind,slot)
    directory = m.word(MAN+0x154)
    levels = {}
    owners = []
    tails = {}
    nodes = {}
    for tag,depth,code,p in sequence:
        if tag==2:
            owner = m.word(directory+pos[0]*4)
            require(owner==take(0) and m.get(owner,8)==words(code,patch[p+12]),"Owner identity")
            owners.append(owner)
            levels = {0:owner}
            continue
        for t in ([3,1] if tag==3 else [tag]):
            ptr = take(1)
            kind = (2,4,0,5,6,3)[t]
            slot = pos[kind]
            item = take(kind)
            parent = levels[depth-1]
            levels[depth] = ptr
            if t==tag:
                require(m.get(ptr,8)==words(code,patch.get(p+12,0)),"Node identity")
            else:
                require(m.word(label)==item,"Text companion")
            require(m.word(ptr+8)==item and half(m.get(ptr+16,2),0)==
                    ((depth<<8)|(0,1,255,2,3,4)[t]),"Node record")
            prior = tails.get(parent,0)
            nodes[ptr] = [0,prior,parent if depth>1 else 0,0]
            if prior:
                nodes[prior][0] = ptr
            elif depth==1:
                require(m.word(owner+8)==ptr,"First child")
            else:
                nodes[parent][-1] = ptr
            tails[parent] = ptr
            if t==3:
                label = item
                count = word(d,p+28)
                layers = 1+((word(d,p+120)>>24)&15).bit_count()
                totals[f"span_{layers}"] += 1
                totals["requested"] += count*layers
                require(m.get(item+108,12)==words(count,0,count*layers),
                        "Length without expansion")
            if t==1:
                require(m.word(item+36)>>1==slot,"Group index")
            if t in (0,5):
                require(m.word(item+88)>>8==slot+sizes[2]*(t==5),"Quad index")
            if t==5:
                require(m.word(item+120)>>8==slot,"Secondary index")
                selector = word(d,p+120)&15
                for lane in (0x40,0x44):
                    stream = m.word(m.word(MAN+lane)+16)
                    require(m.get(stream+slot*132,132)==bytes([0x20+selector])*132,
                            "Extended record prototype")
    require(tuple(pos)==sizes and all(m.get(k+20,16)==words(*v) for k,v in nodes.items()),
            "All link directions")
    require(all(k in tails or not m.word(k+8) for k in owners),"Empty group")
    m.run_entry(19178,MAN)
    require(all(m.get(p,20)==bytes(20) for p in POOLS),"Retire backing")


def reject(m,d):
    for off in (0,4):
        bad = bytearray(d)
        bad[off] ^= 1
        m.start()
        reader(m,bytes(bad),{},False)


def survey(titles,images):
    starts = points(images)
    doc = {}
    for reg in REGIONS:
        m = Pool(images[reg],reg,starts[reg])
        m.budget,m.seconds = 500000,9
        m.globals(textures=TEXTURES)
        totals = Counter()
        for i,(_,_,_,d) in enumerate(members(stock(titles,reg),{LAYOUT})):
            if not i:
                reject(m,d)
            build(m,d,totals)
        doc[reg] = totals
    return doc


def check():
    doc = json.loads(KEY.read_text(encoding="utf8"))
    summary = json.loads((HERE/"layout-members.json").read_text(encoding="utf8"))
    require(set(doc)==set(REGIONS),"Regional evidence")
    for reg,missing,empty in zip(REGIONS,(2107,10535,10535),(4,11,19)):
        record = summary[reg]["records"]
        r = doc[reg]
        require(r["files"]==summary[reg]["layout_members"] and r["nodes"]==sum(record.values())
                and r["groups"]==record["2"] and r["headers"]==record["1"]+record["3"]
                and r["text"]==record["3"]==sum(r.get(f"span_{j}",0) for j in range(1,6))
                and r["links"]==r["nodes"]-r["groups"]+r["text"]
                and r["unnamed"]==missing and r["empty_text"]==empty
                and r["text"]-empty==(5972 if reg=="jpn" else 28854)
                and 0<r["units"]<=r["requested"]<=5*r["units"]
                and 0<r["peak_bytes"]<=LIMIT-HEAP and 0<r["peak_steps"]<=500000,
                "Layout chain totals")
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--titles",type=Path,required=True)
    args = parser.parse_args()
    from verify_ports import images
    actual = survey(args.titles,images(args.config))
    require(actual==check(),"Different regional layout results")
    print(json.dumps(actual,sort_keys=True))


if __name__=="__main__":
    main()
