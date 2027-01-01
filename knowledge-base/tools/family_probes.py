"""Recover enemy construction and five method slots from a stock factory in each title."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from actor_probes import jump, load_word
from entry_checks import recover
from native_index import ROOT, STRUCTURE, address, function_key, lines, records, require
from replay_native import Replay, ARENA, u32, h16
from stock_flow import BASE, REGIONS, TEXT_END, decode_arm

MAN = ARENA+0x10000
OBJ = ARENA+0x40000
STATE = OBJ+0xE30
KIND = ARENA+0x24000
ARGS = ARENA+0x25000
FREE = ARENA+0x28000
HERE = ROOT/"regional"
AI = ROOT/"data-tables/ai"
SLOTS = {0xB0:"action_executor_slot_b0",0xBC:"action_notify_slot_bc",0xC0:"update_slot_c0",
         0xCC:"query_slot_cc",0x108:"departure_slot_108"}


def old():
    japanese = {int(r[2],16):int(r[0][4:]) for r in lines(STRUCTURE,"inventory")}
    rows = list(records(AI/"species.tsv"))
    require([int(r["raw_id_hex"],16) for r in rows]==list(range(124)),"Selector coverage")
    return [(japanese[int(r["constructor"],16)],r) for r in rows]


def branch(image,pc):
    pair = decode_arm(pc,load_word(image,pc))
    require(pair and not pair[1],"Expected case branch")
    return pair[0]


def cases(image,entries,owners):
    factory = entries[13585]
    table = {}
    for kind,(idx,r) in enumerate(owners):
        start = load_word(image,factory+0x84+kind*4)
        require(0x274<=start-factory<=0x120C and start%4==0,"Invalid constructor case")
        target = branch(image,start+20)
        success = start+24 if target==factory+0x1224 else target
        ctor = jump(image,success+24)
        require(jump(image,ctor+20)==entries[16538],"Shared initialization missing")
        require(entries.setdefault(idx,ctor)==ctor,"Inconsistent constructor")
        table[kind] = (start,jump(image,start+8),ctor)
    require(len({v[0] for v in table.values()})==68 and len({v[2] for v in table.values()})==56,
            "Unexpected factory topology")
    return table


def lookup(images):
    owners = old()
    found = recover(images,{13585:(0,132),16538:(0,152)})
    for reg,row in found.items():
        cases(images[reg],row,owners)
        require(len(set(row.values()))==len(row)==58,"Ambiguous family assignment")
        if reg=="jpn":
            require(all(row[idx]==int(r["constructor"],16) for idx,r in owners),"Japanese case mismatch")
    return found


def fixture(image,reg,row):
    m = Replay(image,reg)
    owners = old()
    factory,shared = row[13585],row[16538]
    table = cases(image,row,owners)
    vec = load_word(image,table[20][2]+0x7C)
    require(vec==load_word(image,table[23][2]+0x114) and BASE+len(image)<=vec<0x02000000 and
            vec%4096<=4084,"Unknown default vector")
    m.uc.mem_map(vec&~4095,4096,m.lib.UC_PROT_READ)
    def at(k):
        return jump(image,factory+k)
    def keep(cpu,actor,*_):
        return actor
    def clear(*_):
        return 0
    def raw(t,n=4):
        return int.from_bytes(m.get(t,n),"little")
    hooks = {jump(image,shared+k):keep for k in (24,36,44)}
    hooks.update({jump(image,shared+k):clear for k in (104,128,140)})
    hooks.update({at(84):lambda *_:KIND,at(0x308):clear,at(0x340):clear,at(0x1248):clear})
    def reset(slot):
        m.put(MAN,bytes(0x180))
        m.put(MAN+24,u32(FREE)*slot)
        m.put(MAN+0x98,u32(slot))
        m.put(KIND,b"\x06")
        m.put(OBJ-16,b"\xA9"*16+bytes(0x10000)+b"\x5C"*16)
        m.put(STATE+0x57C,b"\xCC"*12)
    def check(kind,slot,token,vt,amount):
        require(m.word(OBJ)==vt and m.word(OBJ+0xE28)==STATE and raw(STATE+0x140,1)==1 and
                m.get(STATE+0x1C0,3)==bytes([kind,6,slot]) and raw(STATE+0x1C4,2)==token and
                m.get(STATE+0x57C,12)==bytes(12),"New actor state")
        require(m.get(OBJ-16,16)==b"\xA9"*16 and m.get(OBJ+amount,0x10000-amount)==bytes(0x10000-amount)
                and m.get(OBJ+0x10000,16)==b"\x5C"*16,"Allocation extent")
    return m,owners,table,hooks,reset,check


def exercise(image,reg,row):
    m,owners,table,hooks,reset,check = fixture(image,reg,row)
    factory,shared = row[13585],row[16538]
    output = {}
    shared_vt = load_word(image,shared+152)
    for slot in (0,15,31):
        reset(slot)
        require(m.run(16538,shared,OBJ,7,6,ARGS,stack=(65400,slot),stubs=hooks)==OBJ,"Shared result")
        check(7,slot,65400,shared_vt,0x10000)
    for kind,(idx,family) in enumerate(owners):
        case,allocator,ctor = table[kind]
        amount = int(family["allocation_bytes"])
        require(0x8D30<=amount<=0x10000,"Unbounded actor size")
        slot = kind%32
        token = 0xEA60+slot if kind%2 else 923
        arg = 65535 if kind%2 else token
        reset(slot)
        args = []
        def allocate(cpu,n,align,*_):
            args.append((n,align))
            return OBJ
        result = m.run(13585,factory,MAN,kind,ARGS,arg,stubs={**hooks,allocator:allocate})
        vt = m.word(OBJ)
        require(result==OBJ and case in m.trace and ctor in m.trace and shared in m.trace and
                args==[(amount,16)] and m.word(MAN+0x98)==slot+1 and m.word(MAN+24+4*slot)==OBJ,
                "Construction or publication")
        check(kind,slot,token,vt,amount)
        require(vt>=m.end and vt%4==0 and vt+388<=BASE+len(image) and
                output.setdefault(idx,vt)==vt,"Invalid derived table")
        if reg=="jpn":
            require(vt==int(family["vtable"],16) and
                    all(m.word(vt+off)==int(family[label],16) for off,label in SLOTS.items()),
                    "Historical species fields disagree")
        reset(slot)
        result = m.run(13585,factory,MAN,kind,ARGS,arg,stubs={**hooks,allocator:lambda *_:0})
        require(result==0 and ctor not in m.trace and m.word(MAN+24+4*slot)==0 and
                m.word(MAN+0x98)==slot,"Failed allocator published a pointer")
        reset(slot)
        require(m.run(idx,ctor,OBJ,kind,6,ARGS,stack=(token,slot),stubs=hooks)==OBJ,
                "Direct constructor return")
        check(kind,slot,token,vt,amount)
    for kind,slot in ((2,32),(124,0),(255,0)):
        reset(slot)
        require(m.run(13585,factory,MAN,kind,ARGS,0,stubs=hooks)==0 and m.word(MAN+0x98)==slot,
                "Out of range selector or full roster")
    require(m.summary.pop(13585)==251 and len(output)==len(set(output.values()))==56 and
            set(m.summary)==set(row)-{13585},"Incomplete family probes")
    return m.summary,output


FAMILIES = HERE/"enemy-families.tsv"
SLOT_FILE = HERE/"enemy-methods.tsv"
FAMILY_HEADER = ("family native_id selectors cases allocation_bytes constructor_jpn constructor_usa "
                 "constructor_eur table_jpn table_usa table_eur").split()
METHOD_HEADER = "jpn usa eur indexed_start references families labeled_slots".split()


def emit(head,rows):
    return ("\t".join(head)+"\n"+"".join("\t".join(map(str,row))+"\n" for row in rows)).encode()


def combine(methods):
    """Keep address relationships. Only five roles have reviewed offset labels."""
    targets = {}
    for family,off,label,jp,us,eu,idx in methods:
        rows,roles = targets.setdefault((jp,us,eu,idx),([],set()))
        rows.append(family[-3:])
        if label:
            roles.add(off)
    return [[*key,len(ids),";".join(sorted(set(ids))),";".join(sorted(tags))]
            for key,(ids,tags) in sorted(targets.items())]


def census(images):
    starts = lookup(images)
    owners = old()
    data = {reg:exercise(images[reg],reg,starts[reg]) for reg in REGIONS}
    require(data["jpn"][0]==data["usa"][0]==data["eur"][0],"Entry launch counts")
    index = {int(r[2],16):r[0] for r in lines(STRUCTURE,"inventory")}
    cases_by_region = [cases(images[r],starts[r],owners) for r in REGIONS]
    families,methods = [],[]
    for r in records(AI/"families.tsv"):
        paired = [(i,raw) for i,(k,raw) in enumerate(owners) if raw["family_id"]==r["family_id"]]
        idx = owners[paired[0][0]][0]
        sizes = {raw["allocation_bytes"] for _,raw in paired}
        members = [int(x,16) for x in r["raw_ids"].split(",")]
        require([i for i,_ in paired]==members and len(sizes)==1,"Inconsistent family")
        counts = [{x[sel][0] for sel in members} for x in cases_by_region]
        require(len({len(c) for c in counts})==1,"Regional case split")
        tables = [data[k][1][idx] for k in REGIONS]
        p = tables[0]-BASE
        require(hashlib.sha256(images["jpn"][p:p+388]).hexdigest()==r["span_sha256"],
                "Wrong Japanese table identity")
        families.append([r["family_id"],function_key(idx),r["raw_ids"],len(counts[0]),sizes.pop(),
                         *(address(starts[k][idx]) for k in REGIONS),*map(address,tables)])
        for off in range(0,388,4):
            cells = [load_word(images[k],t+off) for k,t in zip(REGIONS,tables)]
            if not any(cells):
                continue
            require(all(BASE<=p<end and p%4==0 for p,end in zip(cells,TEXT_END)),"Unexpected method")
            methods.append([r["family_id"],f"+0x{off:03X}",SLOTS.get(off,""),
                            *map(address,cells),index.get(cells[0],"")])
    entries = {i:(*(starts[r][i] for r in REGIONS),n) for i,n in data["jpn"][0].items()}
    return entries,{FAMILIES:emit(FAMILY_HEADER,families),SLOT_FILE:emit(METHOD_HEADER,combine(methods))}


def check():
    rows = list(records(FAMILIES))
    methods = list(records(SLOT_FILE))
    seen = {r["family"]:r for r in rows}
    known = list(records(AI/"families.tsv"))
    require([r["family"] for r in rows]==[r["family_id"] for r in known] and
            len(rows)==len(seen)==56 and sum(int(r["cases"]) for r in rows)==68,"Family coverage")
    starts = {r[0]:r[2] for r in lines(STRUCTURE,"inventory")}
    data = {r["native_id"]:r for r in records(HERE/"experiments.tsv") if r["case"]=="family"}
    for r,k in zip(rows,known):
        idx = r["native_id"]
        require(list(r)==FAMILY_HEADER and r["selectors"]==k["raw_ids"] and
                k["constructor"]==r["constructor_jpn"]==starts[idx] and k["vtable"]==r["table_jpn"] and
                all(r["constructor_"+c]==data[idx][c] for c in REGIONS),"Family and constructor")
    known_targets = {value:key for key,value in starts.items()}
    slots = {}
    require(len({(a,b,c) for a,b,c in ((r["table_jpn"],r["table_usa"],r["table_eur"]) for r in rows)})==56,
            "Repeated family tables")
    require(len(methods)==1273 and all(len({r[k] for r in methods})==1273 for k in REGIONS),
            "Method split or repeated target")
    for r in methods:
        ids = r["families"].split(";")
        require(list(r)==METHOD_HEADER and ids==sorted(set(ids)) and
                all("mh4.ai.family."+a in seen for a in ids) and int(r["references"])>=len(ids) and
                known_targets.get(r["jpn"],"")==r["indexed_start"],"Unexpected method reference")
        for value in filter(None,r["labeled_slots"].split(";")):
            off = int(value[1:],16)
            require(off in SLOTS,"Unreviewed method role")
            for i in ids:
                k = "mh4.ai.family."+i
                require((k,off) not in slots,"Ambiguous method label")
                slots[k,off] = r["jpn"]
    for idx,r in old():
        item = seen[r["family_id"]]
        require(item["native_id"]==function_key(idx) and item["allocation_bytes"]==r["allocation_bytes"] and
                r["raw_id_hex"] in item["selectors"].split(",") and
                all(slots.get((r["family_id"],off))==r[key] for off,key in SLOTS.items()),
                "Mismatch with the reviewed Japanese selector record")
    exact = sum(int(r["references"]) for r in methods if r["indexed_start"])
    require(sum(int(r["references"]) for r in methods)==4760 and exact==1323 and
            len(slots)==280 and all((k,off) in slots for k in seen for off in SLOTS),
            "Missing family method")
    return dict(families=len(rows),methods=4760,distinct=len(methods),exact=exact)


def survey(images):
    starts,files = census(images)
    for file,wanted in files.items():
        require(file.read_bytes()==wanted,"Method slot survey changed")
    return starts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path)
    args = p.parse_args()
    if args.config:
        from verify_ports import images
        survey(images(args.config))
    print(json.dumps(dict(replayed=bool(args.config),**check()),sort_keys=True))


if __name__=="__main__":
    main()
