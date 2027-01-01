"""Compare effective EFL populations without exporting member names or payloads."""
from __future__ import annotations

import argparse
from collections import Counter,defaultdict
import hashlib
from itertools import combinations
import json
from pathlib import Path

from effect_lists import CLASSES,EFL,parse
from layout_members import stock,members,half
from native_index import ROOT,records,require
from resource_survey import DIRECTORY
from stock_flow import REGIONS

OUT = ROOT/"formats/effect-populations.json"


def positions(game,reg):
    classes = {int(r["type_id"],16):r["class_name"] for r in records(ROOT/"formats/dispatch.tsv")
               if r["class_name"] in CLASSES and r["region"]==reg}
    require(set(classes.values())==set(CLASSES),"Class table")
    files = defaultdict(list)
    for fs in (game.base,game.update):
        with fs.path.open("rb") as f:
            for path,(off,size) in fs.entries.items():
                if not path.lower().endswith(".arc") or fs is game.base and path in game.update.entries:
                    continue
                f.seek(off)
                hdr = f.read(12)
                require(len(hdr)==12 and hdr[:4]==b"ARC\0" and half(hdr,4)==19,"Unsupported archive")
                n = half(hdr,6)
                require(12+n*DIRECTORY.size<=size,"Short archive")
                toc = f.read(n*DIRECTORY.size)
                require(len(toc)==n*DIRECTORY.size,"Short directory")
                for i,(name,kind,_,_,_) in enumerate(DIRECTORY.iter_unpack(toc)):
                    if kind in classes:
                        files[classes[kind],name.partition(b"\0")[0]].append((path,i))
    return files


def collect(game,reg):
    pos = positions(game,reg)
    pairs,occurrences,seen = set(),Counter(),defaultdict(set)
    local = defaultdict(Counter)
    for p,name,k,body in members(game,{EFL}):
        digest = hashlib.sha256(body).digest()
        pairs.add((name,digest))
        seen[name].add(digest)
        r = parse(body)
        ids = [idx for path,idx in pos["rEffectList",name] if path==p]
        occurrence = occurrences[p,name]
        require(occurrence<len(ids),"Missing directory entry")
        index = ids[occurrence]
        occurrences[p,name] += 1
        for row in r.rows:
            for slot,kind,key in row.requests:
                entries = pos.get((kind,key),())
                here = [j for path,j in entries if path==p]
                relation = ("before" if any(j<index for j in here) else "later" if here else
                            "elsewhere" if entries else "unlisted")
                local[kind][relation] += 1
    stats = dict(occurrences=sum(occurrences.values()),names=len(seen),bodies=len(set(h for n,h in pairs)),
                 pairs=len(pairs),variable_names=sum(len(d)>1 for d in seen.values()),
                 repeated_occurrences=sum(occurrences.values())-len(pairs),
                 typed_requests=dict(local))
    return pairs,stats


def compare(allsets):
    out = {}
    for a,b in combinations(REGIONS,2):
        left,right = allsets[a],allsets[b]
        la = {n for n,h in left}
        lb = {n for n,h in right}
        changed = {n for n,h in left^right if n in la and n in lb}
        out[a+"-"+b] = dict(common_names=len(la&lb),left_only_names=len(la-lb),right_only_names=len(lb-la),
                           shared_pairs=len(left&right),left_only_pairs=len(left-right),
                           right_only_pairs=len(right-left),different_body_sets=len(changed))
    return out


def survey(titles):
    sets,regions = {},{}
    for g in REGIONS:
        sets[g],regions[g] = collect(stock(titles,g),g)
    return {"regions":regions,"comparisons":compare(sets)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path,required=True)
    out = survey(p.parse_args().titles)
    require(out==json.loads(OUT.read_text(encoding="utf-8")),"EFL population changed")
    print(json.dumps(out,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
