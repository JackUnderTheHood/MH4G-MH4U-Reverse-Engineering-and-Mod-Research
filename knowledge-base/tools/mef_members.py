"""Read MEF v9 and compare the five status paths with stock files. Return counts only."""
from __future__ import annotations

import argparse
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import re
import struct

from effect_probes import Effects,KINDS,label,lookup,resource_key
from enemy_parameters import EMD,ETD,number
from resource_survey import archive
from layout_members import members,stock,half,word
from native_index import ROOT,require
from resource_types import INSTANCE
from stock_flow import REGIONS
from verify_ports import images

MEF = 0x148B6F89
EFL = 0x6D5AE854
OUT = ROOT/"formats/motion-effects.json"


def parse(data):
    require(12<=len(data) and data[:4]==b"MEF\0" and data[4]==9,"MEF revision")
    count = word(data,8)
    require(count<=0x7FFF and len(data)==12+72*count,"MEF size")
    result = {}
    for i in range(count):
        p = 12+72*i
        kind,key,g,v,j = struct.unpack_from("<B4H",data,p+3)
        require(key<0x8000 and key not in result,"Unrecognized key or duplicate")
        result[key] = (p,kind,g,v,j)
    return result


def poison_rows(game):
    for path,name,kind,body in members(game,{MEF}):
        row = parse(body).get(1002)
        if row:
            p,kind,group,v,joint = row
            pos = struct.unpack_from("<3f",body,p+24)
            require((kind,group,v)==(1,8,0) and joint<256 and all(map(math.isfinite,pos)),"Poison profile")
            yield path,body,p,joint,pos


def counts(game,m):
    count = Counter()
    requests = Counter()
    samples = defaultdict(set)
    joints = set()
    cases = {}
    for path,name,kind,data in members(game,{MEF}):
        book = parse(data)
        count["members"] += 1
        count["empty"] += not book
        count["rows"] += len(book)
        count["map_words"] += max(book,default=0)+1
        cells = m.member(data)
        require(book.keys()==cells.keys(),"Request keys")
        for key in (*book,65535):
            require(m.invoke(5460,INSTANCE,key)==cells.get(key,0),"Lookup result")
            count["lookup_calls"] += 1
        for key,(kind,group,v,slot) in KINDS.items():
            if key not in book:
                continue
            start,k,g,b,joint = book[key]
            require((kind,group,v)==(k,g,b),"Unrecognized status key")
            if key==1002:
                owner = re.fullmatch(r"data/em([0-9]{3})\.arc",path)
                require(owner and path not in cases and joint<256,"Poison archive owner")
                offset = struct.unpack_from("<3f",data,start+24)
                require(all(map(math.isfinite,offset)),"Nonfinite local coordinates")
                joints.add(joint)
                count["poison_nonzero_offset"] += any(offset)
                cases[path] = data
            got = m.emit(key,stubs={m.row[13386]:lambda *_:0})
            require(got==[m.resource(kind,slot)] and resource_key(m,got[0])==label(kind,group,v),
                    "Requested effect resource")
            requests[str(key)] += 1
        m.close()
        require(m.trace.count(m.row[5459])==len(book),"Unbalanced effect records")
    count["poison_joint_keys"] = len(joints)
    count["poison_archives"] = len(cases)
    count["poison_unique_bodies"] = len(set(cases.values()))
    pairs = {t:set() for t in (EMD,ETD)}
    for name,typ,*_,body in archive(game.get("data/em_data.arc")):
        if typ in pairs:
            pairs[typ].add(number(name,b""))
    require(pairs[EMD]==pairs[ETD] and len(pairs[EMD])==110,"Pair set")
    ids = {int(p[-7:-4]) for p in cases}
    count["archive_ids_outside_pair_set"] = len(ids-pairs[ETD])
    count["pair_ids_outside_archive_set"] = len(pairs[ETD]-ids)
    named = {label(k,g,v):key for key,(k,g,v,_) in KINDS.items()}
    for path,name,kind,data in members(game,{EFL}):
        if name not in named:
            continue
        count["named_members"] += 1
        require(len(data)>=48 and data[:3]==b"EFL" and word(data,4)==0x30111104
                and word(data,8)==len(data)-48 and half(data,18)<=half(data,16),"EFL header")
        samples[named[name]].add(data)
    require(set(samples)==KINDS.keys() and all(len(s)==1 for s in samples.values()),"Missing or changed effect")
    count["named_unique"] = len(set.union(*samples.values()))
    count["unique_poison_file_rows"] = sum(len(parse(x)) for x in set(cases.values()))
    return dict(totals=dict(count),requests=dict(requests)),cases,samples


def survey(titles,programs):
    rows = lookup(programs)
    result = {}
    first = None
    for reg in REGIONS:
        m = Effects(programs[reg],reg,rows[reg])
        summary,cases,samples = counts(stock(titles,reg),m)
        require(not first or first==(cases,samples),"Regional status member difference")
        first = cases,samples
        result[reg] = summary
    return (json.dumps(result,indent=2,sort_keys=True)+"\n").encode()


def check():
    result = json.loads(OUT.read_text(encoding="utf8"))
    require(set(result)==set(REGIONS),"Missing region")
    for region,report in result.items():
        n = report["totals"]
        require((n["members"],n["empty"],n["rows"],n["named_members"])==
                ((365,1,7562,9) if region=="jpn" else (405,1,8090,45)) and
                n["lookup_calls"]==n["members"]+n["rows"] and n["poison_archives"]==110
                and n["poison_unique_bodies"]==68 and n["poison_joint_keys"]==10
                and n["named_unique"]==5 and n["archive_ids_outside_pair_set"]==7
                and n["pair_ids_outside_archive_set"]==7 and report["requests"]==
                {"1002":110,"1003":110,"1004":110,"1006":109,"1011":2},"MEF totals")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path)
    p.add_argument("--config",type=Path)
    a = p.parse_args()
    require(bool(a.titles)==bool(a.config),"Use both inputs together")
    results = check()
    if a.titles:
        require(survey(a.titles,images(a.config))==OUT.read_bytes(),"Status directory census")
    print(json.dumps(dict(stock_replayed=bool(a.titles),summary=results),sort_keys=True))


if __name__=="__main__":
    main()
