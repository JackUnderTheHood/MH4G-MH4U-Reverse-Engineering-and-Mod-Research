"""Measure request tables and sound-bank metadata. No sample data is read or exported."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from layout_members import members, stock
from native_index import ROOT, require
from resource_survey import REGIONS, half, word

REQUEST = 0x2618DE3F
BANK = 0x14B5C8E6
TABLE = ROOT/"formats/sound-links.tsv"


def request_rows(d):
    require(len(d)>=16 and d[:4]==b"SREQ" and word(d,4)==8,"Request header")
    end = word(d,12)
    require(end==16+92*word(d,8)<=len(d),"Request span")
    for p in range(16,end,92):
        link = word(d,p+84)
        key = None
        if link!=0xffffffff:
            slot = end+4*link
            require(slot+4<=len(d),"Request slot")
            start = word(d,slot)
            require(slot+4<=start<len(d),"Request reference")
            stop = d.find(b"\0",start)
            require(stop>=start,"Unterminated bank name")
            key = d[start:stop]
        yield (half(d,p),word(d,p+8),half(d,p+28),key,half(d,p+30),d[p+2],d[p+3],word(d,p+88))


def bank_rows(d):
    require(len(d)>=20 and d[:4]==b"SNDB" and word(d,4)==11,"Bank header")
    start = 20+12*word(d,8)
    end = len(d)-8*word(d,16)
    require(start<=end and 81*word(d,12)<=end-start,"Bank span")
    items = []
    p = start
    for _ in range(word(d,12)):
        stop = d.find(b"\0",p,end)
        require(stop>=p and stop+81<=end,"Bank source")
        q = stop-3
        items.append((stop-p,d[q+10],d[q+12],d[q+19],d[q+21],d[q+22],d[q+32],d[q+33],
                      half(d,q+70),half(d,q+72)))
        p = stop+81
    require(p==end,"Trailing bank data")
    for p in range(20,start,12):
        bits,first = word(d,p),word(d,p+4)
        count = (bits>>17)&1023
        require(first+count<=len(items),"Sample range")
        yield bits&65535,first,count,word(d,p+8),bits>>31,tuple(items[first:first+count])


def selection(groups,key,selector,velocity):
    if key>=32768:
        return ()
    for k,_,_,_,_,items in groups:
        if k==key:
            return tuple(i for i,(_,flag,_,_,lo,hi,a,b,_,_) in enumerate(items)
                         if not flag&1 and (selector==255 or lo<=selector<=hi) and a<=min(127,velocity)<=b)
    return ()


def cyclic(rows):
    links = {i:j for i,mode,j,*_ in rows if mode}
    hits = 0
    for origin in links:
        cur,seen = origin,set()
        while cur in links and links[cur]!=65535 and links[cur]!=cur:
            if cur in seen:
                hits += 1
                break
            seen.add(cur)
            cur = links[cur]
    return hits


def analyze(game,visit=None):
    c = Counter()
    banks = defaultdict(set)
    names = defaultdict(set)
    requests = []
    for path,label,kind,d in members(game,(REQUEST,BANK)):
        if kind==REQUEST:
            c["tables"] += 1
            rows = list(request_rows(d))
            ids = {row[0] for row in rows}
            c["duplicates"] += len(rows)-len(ids)
            c["reserved"] += 65535 in ids
            c["reaches_cycle"] += cyclic(rows)
            c["max_id"] = max(c["max_id"],max(ids,default=0))
            c["request_rows"] += len(rows)
            for j,mode,link,key,bank,selector,velocity,stored in rows:
                c["mode_"+str(mode)] += 1
                c["next"] += link!=65535
                c["self"] += link==j
                c["next_missing"] += link!=65535 and link not in ids
                c["large_next"] += 32768<=link<65535
                c["without_bank"] += key is None
                c["initial_slot"] += stored!=0
                c["initial_unbound"] += stored!=0 and key is None
                if mode==1:
                    c["unbound_one"] += key is None
                    c["clamped"] += velocity>127
                    requests.append((path,key,bank,selector,velocity))
            continue
        c["banks"] += 1
        groups = tuple(bank_rows(d))
        c["groups"] += len(groups)
        c["repeated_keys"] += len(groups)-len({row[0] for row in groups})
        cursor = 0
        for k,first,n,weight,skip,items in groups:
            c["not_packed"] += cursor!=first
            cursor = first+n
            c["weighted"] += weight!=0
            c["avoid_last"] += skip
            c["weight_matches"] += weight==sum(x[2] for x in items)
            c["additive_overruns"] += first+weight>word(d,12)
            c["all_rows"] += n
            c["paired_marks"] += sum(x[1]&1 for x in items)
            bound = 0
            for size,mask,w,chain,lo,hi,a,b,left,right in items:
                c["longest_name"] = max(size,c["longest_name"])
                c["empty"] += size==0
                c["chain"] += chain!=0
                c["reversed"] += lo>hi or a>b
                if w:
                    c["nonzero"] += 1
                    c["contiguous"] += left==bound and right==bound+w-1
                bound += w
        c["excess"] += cursor!=word(d,12)
        c["samples"] += word(d,12)
        c["tail"] += word(d,16)
        banks[path,label].add(groups)
        names[label].add(groups)
    c["bank_keys"] = len(names)
    for attr in ("missing","ambiguous","single","multiple","empty_set","missing_group","external"):
        c[attr] += 0
    for path,key,bank,selector,velocity in requests:
        if key is None:
            continue
        near = banks.get((path,key))
        choices = near or names.get(key)
        if not choices:
            c["missing"] += 1
            continue
        c["same" if near else "external"] += 1
        if len(choices)>1:
            c["ambiguous"] += 1
            continue
        groups, = choices
        if not any(g[0]==bank and bank<=32767 for g in groups):
            c["missing_group"] += 1
            continue
        hits = selection(groups,bank,selector,velocity)
        if visit is not None:
            visit(groups,bank,selector,velocity,hits)
        c["single" if len(hits)==1 else "multiple" if hits else "empty_set"] += 1
    return c


def render(results):
    lines = ["region\tmetric\tvalue"]
    for reg in REGIONS:
        for key,n in sorted(results[reg].items()):
            lines.append(f"{reg}\t{key}\t{n}")
    return "\n".join(lines)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--titles",type=Path,required=True)
    parser.add_argument("--json",action="store_true",help="Print totals instead of comparing")
    args = parser.parse_args()
    results = {reg:analyze(stock(args.titles,reg)) for reg in REGIONS}
    if args.json:
        print(json.dumps(results,sort_keys=True))
    else:
        require(render(results)==TABLE.read_text(encoding="utf8"),"Sound joins changed")
        print("Checked all effective regional request and bank metadata.")


if __name__=="__main__":
    main()
