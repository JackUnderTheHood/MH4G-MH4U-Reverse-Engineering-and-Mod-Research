"""Validate stock enemy room graphs and the signed hop rule, using private titles on request."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import struct

import ecology_probes as eco
import enemy_parameters as ep
from native_index import require, records
from replay_native import ARENA, u32
from stock_flow import REGIONS
from verify_ports import images

BODY = ARENA+0xD0000
OUT = ep.PREFIX/"enemy-routes.json"
SUMMARY = ep.PREFIX/"enemy-routes.tsv"
HEADER = "parameter graphs rows allowed_scenes allowed_rooms signed_exceptions competing_hops".split()


def scenes(data,offset,refs):
    at = ep.pointer(data,refs,offset,8,True,192)
    found = {}
    while at:
        ep.bounds(data,at,8)
        tag = data[at]
        if tag==255:
            require(not ep.word(data,at+4),"Scene marker has an address")
            break
        require(tag not in found,"Repeated room graph")
        found[tag] = ep.pointer(data,refs,at+4,1,False,192)
        at += 8
    return found


def graphs(data,extent,refs):
    output = {}
    for tag,at in scenes(data,0x38,refs).items():
        require(tag!=13 and tag<len(extent) and 0<extent[tag]<=21,"Unknown room extent")
        n = extent[tag]
        rows = output[tag] = {}
        for room in range(n):
            cell = at+4*room
            address = ep.pointer(data,refs,cell,n,True,192)
            if address:
                r = struct.unpack_from("<"+"b"*n,data,address)
                require(r[room]==0 and all(-1<=v<=4 for v in r),"Unexpected room row")
                rows[room] = (address,r)
        require(rows and all(v==-1 or k in rows for _,r in rows.values() for k,v in enumerate(r)),
                "Dangling graph reference")
    return output


def destinations(data,extent,refs):
    output = {}
    for tag,p in scenes(data,0x3C,refs).items():
        end = data.find(b"\xFF",p)
        require(tag<len(extent) and end>=p,"Missing room list terminator")
        rooms = data[p:end]
        require(len(rooms)==len(set(rooms)) and all(k<extent[tag] for k in rooms),"Room list")
        output[tag] = tuple(rooms)
    return output


def choices(graph,here,goal):
    r = graph[here][1]
    if r[goal]==-1:
        return (255,)
    if r[goal]<=1:
        return (goal,)
    neighbors = [k for k,v in enumerate(r) if v==1]
    if not neighbors:
        return (255,)
    best = min(graph[k][1][goal] for k in neighbors)
    return tuple(k for k in neighbors if graph[k][1][goal]==best)


def inspect(pairs,image,reg,entries):
    reader = ep.MemberStream(image,reg)
    m,invoke,call,lit,request,clear,reset = eco.setup(image,reg,entries)
    reset()
    extent = m.get(lit(24179,0x90),22)
    counts = Counter()
    rows = []
    for i,(d,t) in pairs.items():
        refs = {}
        graph = graphs(d,extent,refs)
        allowed = destinations(d,extent,refs)
        ep.relocate(reader,"rEnemyData",d,refs)
        counts["relocations"] += len(refs)
        counts["graphs"] += len(graph)
        counts["allowed_scenes"] += len(allowed)
        counts["allowed_rooms"] += sum(map(len,allowed.values()))
        require(len(t)>=152 and len(d)<=0x40000,"Unexpected member size")
        extra, = struct.unpack_from("<f",t,0x94)
        require(math.isfinite(extra) and extra in (0,2),"Departure decrement scale")
        counts["extra_two"] += extra==2
        m.put(BODY,d)
        for cell,off in refs.items():
            m.put(BODY+cell,u32(BODY+off if off else 0))
        negative = competing = 0
        for tag,items in graph.items():
            m.put(eco.CTX+0xC8C,u32(tag))
            p = BODY+scenes(d,0x38,{})[tag]
            counts["rows"] += len(items)
            for here,(_,r) in items.items():
                for goal,distance in enumerate(r):
                    targets = choices(items,here,goal)
                    counts["cells"] += 1
                    counts["distance_"+str(distance)] += 1
                    if distance>=0:
                        counts["asymmetric_reachable"] += items[goal][1][here]!=distance
                    if distance>=2:
                        require(targets[0]!=255,"Graph has no neighbor")
                        best = items[targets[0]][1][goal]
                        negative += best==-1
                        counts["non_decreasing_by_one"] += best!=distance-1
                        counts["ties_of_"+str(len(targets))] += 1
                        competing += len(targets)>1
                    for seed in range(len(targets)):
                        value = m.run(13567,entries[13567],0,p,here,goal,stack=(seed,1))
                        require(value==targets[seed] and entries[24179] in m.trace,
                                f"Signed hop mismatch in {i} scene {tag} at {here} to {goal}")
                        counts["runs"] += 1
        rows.append([i,len(graph),sum(map(len,graph.values())),len(allowed),
                     sum(map(len,allowed.values())),negative,competing])
        counts["signed_exceptions"] += negative
    require(len(rows)==110 and m.summary=={13567:counts["runs"]},"Incomplete graph survey")
    return rows,dict(counts)


def survey(titles,programs):
    starts = eco.lookup(programs)
    first = ep.paired(titles,"jpn")
    checks = {}
    for reg in REGIONS:
        pairs = first if reg=="jpn" else ep.paired(titles,reg)
        require(pairs==first,"Different regional parameters")
        rows,checks[reg] = inspect(pairs,programs[reg],reg,starts[reg])
        if reg=="jpn":
            original = rows
        require(original==rows and checks[reg]==checks["jpn"],"Graph evidence differs")
    return {SUMMARY:ep.render(HEADER,rows),OUT:(json.dumps(checks,sort_keys=True,indent=2)+"\n").encode()}


def check():
    values = json.loads(OUT.read_text(encoding="utf8"))
    rows = list(records(SUMMARY))
    keys = [r["parameter"] for r in records(ep.PREFIX/"enemy-parameters.tsv")]
    require(set(values)==set(REGIONS) and all(v==values["jpn"] for v in values.values()),"Regional graph totals")
    require(len(rows)==110 and all(list(r)==HEADER for r in rows) and [r["parameter"] for r in rows]==keys,
            "Graph keys")
    counts = values["jpn"]
    require(all(sum(int(r[k]) for r in rows)==counts[k] for k in HEADER[1:-1]) and
            sum(int(r["competing_hops"]) for r in rows)==counts["ties_of_2"]+counts["ties_of_3"],
            "Graph row totals")
    require(counts["cells"]==sum(counts["distance_"+str(i)] for i in range(-1,5)) and
            counts["runs"]==counts["cells"]+counts["ties_of_2"]+2*counts["ties_of_3"] and
            counts["rows"]==counts["distance_0"],"Hop totals")
    return values


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path)
    p.add_argument("--config",type=Path)
    a = p.parse_args()
    require(bool(a.titles)==bool(a.config),"Supply both stock inputs or neither")
    values = check()
    if a.titles:
        for path,expected in survey(a.titles,images(a.config)).items():
            require(path.read_bytes()==expected,"Graph survey changed")
    print(json.dumps(dict(verified_files=bool(a.titles),regional=values),sort_keys=True))


if __name__=="__main__":
    main()
