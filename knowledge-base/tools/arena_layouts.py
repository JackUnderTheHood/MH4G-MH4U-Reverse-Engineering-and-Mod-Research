"""Validate both map choices and the native Arena desk against the effective language archives."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from layout_chain import audit,reader,RAW,TEXTURES
from layout_members import REGIONS,stock,members,LAYOUT,HERE,word
from native_index import require
from replay_native import ARENA,u32
from panel_probes import Panels,lookup,identities,check_desk,MAN,EXT,FACADE,POOLS,words
from layout_chain import points


KEY = HERE/"arena-layouts.json"
MAPS = ("v00a00","v05a01")
ARCHIVES = ("core_lobby","core_lobby",None,None,"core_common","core_common")
CODES = (408,409,495,496,24,36)
BUFFER = ARENA+0x80000
CAP = 0x50000
RESOURCE = ARENA+0xf1000


class Desk(Panels):
    def alloc(self,t,src,size,align,tag):
        if tag!=89:
            return super().alloc(t,src,size,align,tag)
        p = self.cursor
        self.cursor += (size+31)&~15
        require(self.cursor<=BUFFER+CAP,"Extra streams")
        return p


def combine(m,files):
    counts = [0]*10
    expected = {}
    labels = {}
    for i,d in enumerate(files):
        seq,patch,sizes = audit(d,Counter())
        for k,v in zip((0,None,2,3,1,4,5,7),sizes):
            if k is not None:
                counts[k] += v
        for j,(_,depth,key,pos) in enumerate(t for t in seq if t[0]==2):
            require(not depth and key not in expected,"Repeated group key")
            expected[key] = (i,j)
        labels[i] = patch
    ids = identities(m)
    require(expected.keys()=={k for k,_,_ in ids},"Desk roster")
    m.cursor = BUFFER
    m.put(BUFFER,bytes(CAP))
    m.create(counts)
    m.put(FACADE,bytes(0x300))
    m.put(FACADE+256,u32(MAN))
    dest = RESOURCE
    # Compare the native loader first. Keep six coexisting address ranges for the binder.
    for i,d in enumerate(files):
        patch = labels[i]
        reader(m,d,patch)
        copy = bytearray(m.get(RAW,len(d)))
        for off,value in patch.items():
            require(word(copy,off)==value and (not value or RAW<=value<RAW+len(d)),
                    "Relocation source")
            if value:
                struct.pack_into("<I",copy,off,dest+(value-RAW))
        require(dest+len(d)<=MAN,"Retained files")
        m.put(dest,bytes(copy))
        m.put(EXT+256*(1+i)+100,u32(dest))
        dest += (len(d)+15)&~15
    owners = []
    for slot,(key,off,order) in enumerate(ids):
        i,j = expected[key]
        m.run_entry(19179,MAN,slot,EXT+256*(1+i),j)
        owner = m.word(m.word(MAN+0x154)+4*slot)
        require(owner and m.word(owner)==key,"Original tag 2 binding")
        owners.append(owner)
    require(all(m.word(p+12)==m.word(p+8) for p in POOLS),"Loaded capacity")
    check_desk(m,owners)
    n = m.word(POOLS[1]+12)
    m.run_entry(19178,MAN)
    require(all(m.get(p,20)==bytes(20) for p in POOLS),"Release after binding")
    return n


def collect(game,reg,m,variants):
    from layout_members import decode
    languages = ("",) if reg=="jpn" else ("eng","fre","ger","ita","spa")
    select = {}
    for lang in languages:
        for i,(source,code) in enumerate(zip(ARCHIVES,CODES)):
            base = "common" if source=="core_common" else "lobby"
            for zone in ((None,) if source else MAPS):
                archive = source or zone+("" if reg=="jpn" else "_map")
                prefix = lang+"/" if lang else ""
                path = prefix+"data/"+archive+".arc"
                label = (prefix+f"lyt/{base}/ui{code:03}").replace("/",chr(92)).encode()
                select[path,label] = (lang,i,zone)
    found = {}
    hit = Counter()
    known = {k for k,_,_ in identities(m)}
    for path,label,kind,data in members(game,{LAYOUT}):
        groups,_ = decode(data)
        relevant = known.intersection(k for k,_ in groups)
        if not relevant:
            continue
        require((path,label) in select,"Unexpected location")
        triplet = select.pop((path,label))
        found[triplet] = data
        hit.update(relevant)
        if triplet[1]==0:
            primary = identities(m)[0][0]
            rows = Counter()
            group = None
            for t,depth,key,p in audit(data,Counter())[0]:
                if t==2:
                    group = key
                rows[(group==primary,group,key,t,depth)] += 1
            variants.append((reg,triplet[0],word(data,12),rows))
    require(not select and Counter(hit.values())=={len(languages):19,2*len(languages):14},
            "Locale and map coverage")
    res = {}
    for lang in languages:
        for zone in MAPS:
            files = [found[lang,i,None if a else zone] for i,a in enumerate(ARCHIVES)]
            res[lang or "jpn",zone] = combine(m,files)
    return {"members":len(found),"occurrences":sum(hit.values()),"owners":len(res)*33,
            "links":{(lang+"_"+zone):n for (lang,zone),n in res.items()}}


def survey(titles,images):
    starts = lookup(images)
    extra = points(images)
    out = {}
    variants = []
    for reg in REGIONS:
        r = starts[reg]
        r.update(extra[reg])
        m = Desk(images[reg],reg,r)
        m.budget,m.seconds = 500000,9
        m.globals(textures=TEXTURES)
        out[reg] = collect(stock(titles,reg),reg,m,variants)
    _,_,slots,japan = next(r for r in variants if r[0]=="jpn")
    west = [row for reg,lang,textures,row in variants if reg!="jpn" and textures==slots+1]
    require(len(variants)==11 and slots==7 and len(west)==10,"Title texture slots")
    extra = west[0]-japan
    require(len(extra)==sum(extra.values())==8 and all(flag and tag==0 and depth==3
                for flag,group,key,tag,depth in extra) and all(r==japan+extra for r in west),
            "Unexpected ui408 regional delta")
    return out


def check():
    data = json.loads(KEY.read_text(encoding="utf8"))
    for reg,k in zip(REGIONS,(1,5,5)):
        row = data[reg]
        require(row["members"]==8*k and row["occurrences"]==47*k and row["owners"]==66*k and
                len(row["links"])==2*k and set(row["links"].values())=={1891 if k==1 else 1899},
                "Arena desk totals")
    require(data["usa"]==data["eur"],"Western desk coverage")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--titles",required=True,type=Path)
    args = parser.parse_args()
    from verify_ports import images
    current = survey(args.titles,images(args.config))
    require(current==check(),"Desk results changed")
    print(json.dumps(current,sort_keys=True))


if __name__=="__main__":
    main()
