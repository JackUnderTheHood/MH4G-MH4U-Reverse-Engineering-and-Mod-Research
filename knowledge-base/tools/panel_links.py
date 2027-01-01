"""Check every effective layout animation, direct binding and alternate range directory."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import struct

from entry_checks import recover
from layout_chain import RAW,FILE,DESC
from layout_members import REGIONS,stock,members,LAYOUT,HERE,word,decode
from native_index import require
from panel_probes import Panels,lookup,MAN,EXT,BODY,POOLS,words,SIG
from region_fixture import const,zero
from replay_native import u32

TYPE = 0x708e0028
KEY = HERE/"layout-animation.json"
CAP = 421


def parse(d,stats):
    """Strict effective-file profile. Unknown shapes require their own bounds check."""
    require(12<=len(d)<=0x20000 and d[:8]==b"lanl\x05\0\0\0","Animation header")
    n = word(d,8)
    cursor = 12+4*n
    require(cursor<=len(d),"Slot directory")
    rows = []
    relocate = {}
    stats["members"] += 1
    stats["slots"] += n
    for j in range(n):
        offset = 12+j*4
        pos = word(d,offset)
        if not pos:
            stats["empty_slots"] += 1
            rows.append(None)
            continue
        require(pos==cursor and pos+32<=len(d),"Program span")
        a,b,c,count,k,end,lo,hi = struct.unpack_from("<6I2i",d,pos)
        require(not b and count<=CAP and k<=120 and
                (lo==hi==-1 or 0<=lo<=hi<=end),"Program shape")
        rows.append((pos,a,count,c,k,end))
        relocate.update({offset:pos,pos:a,pos+8:c})
        cursor += 32
        stats["programs"] += 1
        stats["no_tracks"] += int(not count)
        stats["full_range"] += int(lo<0)
    active = [v for v in rows if v]
    for _,a,count,_,_,_ in active:
        require(a==cursor and a+count*16<=len(d),"Descriptor span")
        cursor += count*16
        stats["tracks"] += count
    for _,a,count,_,_,end in active:
        for p in range(a,a+count*16,16):
            f,q,owner,node = struct.unpack_from("<4I",d,p)
            size,mode = f>>16,(f>>4)&15
            require(0<size and q==cursor and q+16*size<=len(d) and owner and node and
                    mode<=3 and (f&15) in (0,2),"Key span or flags")
            relocate[p+4] = q
            stats["keys"] += size
            stats[f"mode_{mode}"] += 1
            prev = -1
            for j in range(size):
                at = struct.unpack_from("<f",d,q+16*j)[0]
                require((j or at==0) and prev<at<=end and at.is_integer(),"Key position")
                prev = at
            stats["early_tail"] += int(prev<end)
            cursor += size*16
    for _,a,count,c,k,_ in active:
        require(c==cursor and c+12*k<=len(d),"Alternate directory")
        for p in range(c,c+12*k,12):
            g,node,u,v = struct.unpack_from("<IIHH",d,p)
            require(g and node and (u<=v<count or count==u==v==0),"Alternate span")
            stats["ranges"] += 1
            if count:
                matches = all(struct.unpack_from("<II",d,a+16*j+8)==(g,node) for j in range(u,v+1))
                stats["identical" if matches else "alternate"] += 1
            else:
                stats["empty_program_range"] += 1
        cursor += k*12
    require(cursor==len(d),"Animation end")
    return rows,relocate


def addresses(images):
    complete = lookup(images)
    other = recover(images,{5571:(0,0x1a8)})
    for reg,r in complete.items():
        r.update(other[reg])
    return complete


def load_programs(m,body,relocate,valid=True):
    pc = m.r[24717]
    m.put(EXT,words(DESC)+bytes(100))
    m.put(FILE,u32(DESC))
    m.put(DESC+0x3c,u32(pc+12))
    m.put(DESC+0x48,u32(pc+16))
    m.put(DESC+0x34,u32(pc+20))
    m.put(RAW,bytes([0x55])*(len(body)+16))
    def allocate(t,service,n,alignment,tag):
        require(n==len(body) and alignment==16,"List allocation")
        return RAW
    def source(t,file,out,n,ctx):
        require((file,out,n)==(FILE,RAW,len(body)),"List read")
        t.uc.mem_write(RAW,body)
        return n
    services = {**m.services,pc+16:const(len(body)),pc+20:source,m.getraw:allocate}
    ok = m.call(5571,EXT,FILE,allow=((EXT+100,4),(RAW,len(body))),stubs=services)
    require(ok==int(valid) and m.word(EXT+100)==(RAW if valid else 0)
            and m.get(RAW+len(body),16)==bytes([0x55])*16,"List publication")
    if not valid:
        require(m.events[-1][0]==m.free and m.events[-1][2]==RAW,"List release")
        return
    projected = bytearray(body)
    for off,p in relocate.items():
        struct.pack_into("<I",projected,off,RAW+p)
    require(m.get(RAW,len(body))==projected,"List relocations")


def identify(path):
    lang = path.partition("/")[0]
    return lang if lang in ("eng","fre","ger","ita","spa") else ""


def lookup_groups(game):
    known = defaultdict(list)
    for path,label,_,d in members(game,{LAYOUT}):
        for group,nodes in decode(d)[0]:
            for node,tags in nodes.items():
                require(len(tags)==1,"Named node ambiguity")
                known[identify(path),group,node].append((path,tags[0]))
    return known


def bind(m,a,owners,descriptors):
    directory = m.word(MAN+0x154)
    m.put(directory,bytes(12))
    destinations = {}
    ptr = BODY
    require(len(owners)<=3,"Group budget")
    for i,(key,nodes) in enumerate(owners.items()):
        owner = m.address(0,i)
        m.put(directory+4*i,u32(owner))
        m.put(owner,words(key,0,ptr,0,0,MAN+0x104))
        for j,(node,tag) in enumerate(nodes.items()):
            kind = (0,1,None,2,3,4)[tag]
            m.put(ptr,words(node,0,0,0,kind,ptr+36 if j+1<len(nodes) else 0,0,0,0))
            destinations[key,node] = (owner,ptr)
            ptr += 36
    m.put(SIG,words(0,RAW+a)+bytes(40))
    m.run_entry(18876,SIG,MAN)
    require(m.word(POOLS[7]+12)==len(descriptors),"All direct links")
    next_item = m.word(SIG+8)
    for index,(q,g,k) in enumerate(descriptors):
        require(next_item and m.get(next_item+8,16)==words(*destinations[g,k],RAW+q,0),
                "Target or descriptor changed")
        next_item = m.word(next_item)
    require(not next_item,"Track tail")
    m.run_entry(18886,SIG)
    require(m.word(POOLS[7]+12)==0,"Track release")


def inspect(game,m,reg,rows_by_name):
    known = lookup_groups(game)
    stats = Counter()
    m.create((3,0,0,0,0,0,0,CAP,0,0))
    for path,label,_,d in members(game,{TYPE}):
        rows,patch = parse(d,stats)
        if stats["members"]==1:
            for at in (0,4):
                bad = bytearray(d)
                bad[at] ^= 1
                load_programs(m,bytes(bad),{},False)
        load_programs(m,d,patch)
        if reg!="jpn":
            name = western_name(path,label,reg)
            require(name not in rows_by_name,"Repeated animation identity")
            rows_by_name[name] = counts(d,rows)
        for j,row in enumerate(rows):
            address = m.run_entry(5570,EXT,j)
            require(address==(RAW+row[0] if row else 0),"Indexed program")
            if not row:
                continue
            pos,a,count,c,k,end = row
            descriptors = []
            owners = {}
            for name,begin,total,step,offset in (("direct",a,count,16,8),("range",c,k,12,0)):
                for q in range(begin,begin+total*step,step):
                    owner,node = struct.unpack_from("<II",d,q+offset)
                    matches = known.get((identify(path),owner,node),[])
                    local = sum(p==path for p,t in matches)
                    require(local<=1,"More than one match in the same archive")
                    prefix = name+"_"+("local" if local else "external" if matches else "absent")
                    stats[prefix] += 1
                    stats[name+"_multiple"] += int(len(matches)>1)
                    if name=="direct":
                        require(matches and len({t for p,t in matches})==1,"Missing direct target or conflicting type")
                        tag = matches[0][1]
                        owners.setdefault(owner,{})[node] = tag
                        descriptors.append((q,owner,node))
            bind(m,pos,owners,descriptors)
        require(not m.run_entry(5570,EXT,len(rows)),"One past last animation")
    return stats


def counts(d,rows):
    live = [r for r in rows if r]
    return (len(live),sum(n for p,a,n,c,k,t in live),
            sum(word(d,q)>>16 for p,a,n,c,k,t in live for q in range(a,a+n*16,16)),
            sum(k for p,a,n,c,k,t in live))


def western_name(path,label,reg):
    code = "us" if reg=="usa" else "eu"
    directory = "system/swkbd/archive_"+code+"/"
    if path.startswith(directory):
        path = "system/swkbd/region/"+path[len(directory):]
        suffix = b"ChangeDictionary"+code.upper().encode()
        if label.endswith(suffix):
            label = label[:-2]
    return path,label


def contrast(left,right):
    require(left.keys()==right.keys() and len(left)==727,"Western list coverage")
    changes = [k for k in left if left[k]!=right[k]]
    require(len(changes)==1,"Western count differences")
    k = changes[0]
    require(k[0]=="system/swkbd/region/Full.arc" and k[1].endswith(b"ChangeDictionary")
            and left[k]==(6,162,330,78) and right[k]==(6,282,574,78),"Dictionary control")


def survey(titles,images):
    out = {}
    catalog = {}
    for reg,r in addresses(images).items():
        m = Panels(images[reg],reg,r)
        m.budget,m.seconds = 500000,9
        catalog[reg] = {}
        out[reg] = inspect(stock(titles,reg),m,reg,catalog[reg])
    contrast(catalog['usa'],catalog['eur'])
    return out


def check():
    rows = json.loads(KEY.read_text(encoding="utf8"))
    require(set(rows)==set(REGIONS),"Animation regions")
    for reg,n,q,absent in zip(REGIONS,(163,727,727),(866,4102,4102),(50,274,250)):
        r = rows[reg]
        require(r["members"]==n and r["slots"]==q==r["empty_slots"]+r["programs"]
                and r["tracks"]==r["direct_local"]+r["direct_external"]==sum(r[f"mode_{i}"] for i in range(4))
                and r["ranges"]==r["identical"]+r["alternate"]+r["empty_program_range"]
                and r["ranges"]==r["range_local"]+r["range_external"]+r["range_absent"]
                and r["range_absent"]==absent and r["no_tracks"]==r["empty_program_range"]
                and 0<r["early_tail"]<r["tracks"]<r["keys"],"Layout animation totals")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--titles",required=True,type=Path)
    args = parser.parse_args()
    from verify_ports import images
    current = survey(args.titles,images(args.config))
    require(current==check(),"Layout animation profile changed")
    print(json.dumps(current,sort_keys=True))


if __name__=="__main__":
    main()
