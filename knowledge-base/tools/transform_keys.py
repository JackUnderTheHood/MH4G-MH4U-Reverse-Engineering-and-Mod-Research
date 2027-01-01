"""Compare bounded EFL transform tracks to the stock interval, curve and local composition routines."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import struct

from effect_lists import parse,EFL
from keyframes_probes import Curves, lookup, at, descriptor, compose, SEED, DATA, OUT, SPEC, VT
from layout_members import members,stock,half,word,HERE
from native_index import require
from pose_probes import near

LEDGER = HERE/"transform-keys.json"
NAMES = ("scale","translation","rotation")


def tracks(payload,base):
    """Strict observed forms only. All three offsets use this descriptor as origin."""
    require(0<=base<=len(payload)-112,"Short EFL transform")
    refs = [half(payload,base+104+2*k) for k in range(3)]
    require(sum(bool(x) for x in refs)<=1,"Multiple channels outside this stock profile")
    for k,off in enumerate(refs):
        if not off:
            continue
        p = base+off
        require(off==112 and p+4<=len(payload),"Transform reference shape")
        control = word(payload,p)
        n,mode,wrap = control&255,control>>27&7,control>>30&1
        require(n in ((2,3,4,7),(2,3,6),(3,9,11,12))[k] and mode in (0,1) and control==(n|0x01000200|mode<<27|wrap<<30)
                and p+4+n*28<=len(payload),"Transform key header")
        times,values = [],[]
        for j in range(n):
            t,x,a,y,b,z,c = struct.unpack_from("<I6f",payload,p+4+j*28)
            require(t<=130 and (not j or times[-1]<t) and a==b==c==0
                    and all(math.isfinite(v) for v in (x,y,z)),"Transform key profile")
            times.append(t)
            values.append((x,y,z))
        require(not wrap or (mode==1 and not times[0]),"Unobserved wrap origin")
        yield k,times,values,mode,wrap,payload[base:p+4+n*28]


def inspect(game,m):
    counts = Counter()
    for path,name,_,data in members(game,{EFL}):
        payload = data[48:]
        asset = parse(data)
        counts["lists"] += 1
        counts["transforms"] += len(asset.transforms)
        used = {row.transform for row in asset.rows}
        for index,p in enumerate(asset.transforms):
            for k,times,values,mode,wrap,body in tracks(payload,p):
                counts[NAMES[k]] += 1
                counts["tracks"] += 1
                counts["referenced"] += index in used
                counts["key_rows"] += len(times)
                counts["delayed"] += times[0]>0
                counts["wrap"] += wrap
                counts["curve" if mode else "linear"] += 1
                counts["max_time"] = max(counts["max_time"],times[-1])
                descriptor(m,16<<k)
                m.put(DATA,body)
                for t in range(times[-1]+2):
                    v,status = at(values,times,t,mode,wrap)
                    tol = max(1,max(abs(x) for row in values for x in row))*1.e-6
                    m.call(18830,OUT,len(times),DATA+116,wrap,stack=(mode,t,SPEC,VT),
                           allow=((OUT,16),(VT,4)))
                    require(m.word(VT)==status and near(m.v(),(*v,0),tol),"Transform interval or value")
                    expected = [SEED,(-8,-4,1),(0,0,0)]
                    expected[k] = v
                    compose(m,t,*expected,tol=max(tol*4,.00001))
                    counts["ticks"] += 1
                    counts["status_"+str(status)] += 1
    require(counts["ticks"]==m.summary[18830]==m.summary[2992]>0,"Transform replay coverage")
    return dict(sorted(counts.items()))


def survey(titles,images):
    return {reg:inspect(stock(titles,reg),Curves(images[reg],reg,r)) for reg,r in lookup(images).items()}


def check():
    data = json.loads(LEDGER.read_text(encoding="utf8"))
    other = json.loads((HERE/"effect-lists.json").read_text(encoding="utf8"))
    require(set(data)==set(other)=={"jpn","usa","eur"},"Effect list regions")
    for reg,v in data.items():
        ref = other[reg]["totals"]
        require(all(v[k]==ref[k] for k in ("lists","transforms")) and
                v["linear"]+v["curve"]==v["tracks"]==sum(v[k] for k in NAMES) and
                v["ticks"]==sum(v["status_"+str(n)] for n in range(4)) and
                v["tracks"]==v["referenced"]>0 and v["tracks"]*2<=v["key_rows"]<=v["tracks"]*12 and
                v["tracks"]>=v["curve"]>=v["wrap"] and v["max_time"]<=130,"Transform totals")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--titles",type=Path,required=True)
    args = parser.parse_args()
    from verify_ports import images
    now = survey(args.titles,images(args.config))
    require(now==check(),"Stock transform cases changed")
    print(json.dumps(now,sort_keys=True))


if __name__=="__main__":
    main()
