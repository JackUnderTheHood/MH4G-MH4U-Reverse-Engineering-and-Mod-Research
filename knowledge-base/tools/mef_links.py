"""Join the effective monster motion effects by two stock requests and replay the resolved keys."""
from __future__ import annotations

import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import re

from binding_probes import Context,CTX,PRIMARY,SECOND,populate,lookup
from enemy_damage import parse as parameters
from enemy_parameters import paired
from layout_members import members,stock
from mef_members import MEF,parse
from native_index import require,ROOT,records
from replay_native import u32
from stock_flow import REGIONS,BASE
from verify_ports import images

OUT = ROOT/"formats/enemy-effects.tsv"
HEADER = "selector parameter command first second primary_rows secondary_rows poison_tuning blast_tuning bubble action1004 condition1006 alternate1011"
ALT = re.compile(rb"effect\\mef\\em\\em(\d{3})_([01])")


def describe(b):
    return {key:b[start:start+72] for key,(start,*_) in parse(b).items()}


def identify(name,slot):
    hit = ALT.fullmatch(name)
    require(hit and int(hit[2])==slot,"Unexpected monster effect key")
    return int(hit[1])


def resource(image,addr):
    pos = addr-BASE
    require(0<=pos<len(image)-64,"Resource key range")
    key,term,_ = image[pos:pos+64].partition(b"\0")
    require(term and key,"Unterminated key")
    return key


def selected():
    result = {}
    for r in records(OUT.with_name("enemy-keys.tsv")):
        if r["requested"]=="1":
            n = int(r["archive"])
            require(n not in result,"Repeated species")
            result[n] = (int(r["parameter"]),int(r["command"]))
    require(sorted(result)==list(range(1,124)),"Species range")
    return result


def resolve(by_name,path,key):
    bodies = by_name.get(key,{})
    require(path in bodies and len(set(bodies.values()))==1,"Missing or ambiguous resource by name")
    return describe(bodies[path])


def replay(m,refs):
    visits = []
    def sink(cpu,ctx,p,key,_):
        require(ctx==CTX,"Request context")
        visits.append((p,key))
        return 0
    m.put(CTX+0x4C,b"\xff"*16)
    m.put(CTX+0x2C,u32(1)+u32(0xFFFFFFFF))
    for h,book in zip((PRIMARY,SECOND),refs):
        if not book:
            continue
        for k,p in populate(m,h,book).items():
            require((2000<=k<9000)==(h==SECOND),"Key in wrong motion bank")
            visits.clear()
            m.put(CTX+0x24,u32(1))
            m.invoke(5409,CTX,0,k,more={m.row[5410]:sink})
            require(visits==[(p,k)],"Different bank, row or gate")
    m.clear()


def scan(titles,r,im,addresses):
    book = defaultdict(dict)
    for path,key,kind,data in members(stock(titles,r),{MEF}):
        if ALT.fullmatch(key):
            require(path not in book[key],"Duplicate name in the same archive")
            book[key][path] = data
    table = {k:parameters(*v) for k,v in paired(titles,r).items()}
    m = Context(im,r,addresses)
    rows = []
    content = {}
    for i,(pid,command) in sorted(selected().items()):
        names = m.bind_species(i)
        refs = []
        ids = []
        for j,addr in enumerate(names):
            if addr:
                key = resource(im,addr)
                ids.append(identify(key,j))
                items = resolve(book,f"data/em{i:03}.arc",key)
                require(items,"Empty bound bank")
                refs.append(items)
                content[i,j] = items
            else:
                ids.append("")
                refs.append({})
        q = table[pid]
        flags = [int(bool(q.poison)),int(bool(q.blast))]
        for k in (1002,1004,1006,1011):
            flags.append(int(k in refs[0]))
        require((1002 in refs[0])==(1003 in refs[0]),"Distinct poison and companion status counts")
        rows.append([i,pid,command,*ids,*map(len,refs),*flags])
        replay(m,refs)
    return rows,content


def survey(titles,programs):
    addresses = lookup(programs)
    first = None
    for r in REGIONS:
        result = scan(titles,r,programs[r],addresses[r])
        require(not first or first==result,"Regions disagree on enemy MEF binding")
        first = result
    rows = ["\t".join(HEADER.split())]+["\t".join(map(str,row)) for row in first[0]]
    return ("\n".join(rows)+"\n").encode()


def check():
    want = selected()
    c = Counter()
    notes = []
    rows = list(records(OUT))
    require(len(rows)==len(want) and list(rows[0])==HEADER.split(),"Effect table structure")
    for r,(i,(p,k)) in zip(rows,sorted(want.items())):
        require(list(map(int,(r["selector"],r["parameter"],r["command"])))==[i,p,k],"Key mismatch")
        for key,col in (("first","primary_rows"),("second","secondary_rows")):
            n = int(r[col])
            require(0<=n<=128 and bool(r[key])==bool(n),"Inconsistent bank size")
            c[col] += n
            if n:
                c[key] += 1
                c[key+"_remapped"] += int(r[key])!=i
        for key in HEADER.split()[7:]:
            require(r[key] in ("0","1"),"Activity marker")
            c[key] += int(r[key])
        if r["poison_tuning"]!=r["bubble"]:
            notes.append(i)
    require(notes==[30] and dict(c)==dict(first=116,second=34,first_remapped=44,second_remapped=10,
            primary_rows=5579,secondary_rows=637,poison_tuning=109,blast_tuning=116,bubble=110,
            action1004=110,condition1006=109,alternate1011=2),"Changed binding profile")
    return dict(c)


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--titles",type=Path)
    arg.add_argument("--config",type=Path)
    args = arg.parse_args()
    require(bool(args.titles)==bool(args.config),"Provide both private inputs or neither")
    counts = check()
    if args.titles:
        require(survey(args.titles,images(args.config))==OUT.read_bytes(),"Changed table")
    print(json.dumps(dict(stock_replayed=bool(args.titles),counts=counts),sort_keys=True))


if __name__=="__main__":
    main()
