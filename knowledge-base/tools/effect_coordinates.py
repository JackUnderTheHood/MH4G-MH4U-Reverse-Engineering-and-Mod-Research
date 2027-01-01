"""Check both coordinate lanes on all applicable stock model effect descriptors."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from coordinates_probes import Coordinates, OFFSET, lookup, OWNER, STATE, DATA, packed
from effect_lists import EFL, parse
from layout_members import HERE, stock, members, word
from native_index import require
from replay_native import u32

LEDGER = HERE/"effect-coordinates.json"


def single(v):
    return struct.unpack("<f",struct.pack("<f",v))[0]


def linear(a,b,t):
    u = single(t)
    return single(single(a*single(1-u))+single(b*u))


def channel(data,d,off,add):
    if not off:
        require(add==0,"Unexpected inactive axis mode")
        return None
    pos = d+off
    require(d+316<=pos<=len(data)-4,"Missing axis timeline")
    hdr = word(data,pos)
    n,style = hdr&255,hdr>>24
    require(n in (2,3,4) and pos+4+12*n<=len(data) and style in (0,24,64) and
            add==int(style==64),"Axis mode")
    points = list(struct.iter_unpack("<Iff",data[pos+4:pos+4+12*n]))
    at = [p[0] for p in points]
    require(at==sorted(set(at)) and at[-1]<=128 and (not add or not at[0]) and
            all(not slope for _,_,slope in points),"Unsupported axis keys")
    return style,[(t,y) for t,y,_ in points]


def sample(t,line):
    style,points = line
    if style==64:
        t %= points[-1][0]
    if t<=points[0][0]:
        return points[0][1]
    for (start,v),(end,w) in zip(points,points[1:]):
        if start<=t<end:
            if style==64 and end==points[-1][0]:
                w = points[0][1]
            return v if style==24 else linear(v,w,(t-start)/(end-start))
    return points[-1][1]


def adjust(buffers):
    if min(buffers)>2:
        return [single(q-2) for q in buffers]
    if max(buffers)<-2:
        return [single(q+2) for q in buffers]
    return buffers


def update(pairs,steps,mul,curves,t,d):
    result = []
    for j,values in enumerate(pairs):
        a,b = values
        x = [a,b]
        if curves[j]:
            v = sample(t,curves[j])
            if curves[j][0]==64:
                x[d] = single(x[d^1]+v)
                x = adjust(x)
            else:
                x[d] = v
        elif steps[j]:
            x[d] = single(x[d^1]+steps[j])
            steps[j] = single(steps[j]*mul)
            x = adjust(x)
        result.append(x)
    return result


def track(m,data,d,start,counts,serial):
    p = d+start
    require(d+316<=p<=len(data)-64,"Short axis source")
    terms = struct.unpack_from("<9f",data,p)
    offsets = struct.unpack_from("<4I",data,p+48)
    curves = [channel(data,d,offsets[j],offsets[j+2]) for j in (0,1)]
    end = 0
    for line in curves:
        if line:
            counts[{0:"linear",24:"held",64:"looping"}[line[0]]] += 1
            end = max(end,line[1][-1][0])
    m.put(OWNER+0xcc,u32(OFFSET))
    seed = (serial*199+4093)%4096
    m.put(OWNER+0x48,u32(seed))
    m.put(DATA,data[d:])
    m.put(STATE,bytes(OFFSET+32))
    m.call(6304,OWNER,STATE,allow=((OWNER+0x48,4),(STATE+16,4),(STATE+0xfc,8),(STATE+OFFSET,32)))
    flags = 0
    pairs = []
    steps = []
    def draw(j):
        nonlocal seed
        seed += 1
        v = m.samples[seed%4096]
        return v if j is None else single(terms[j]+single(v*terms[j+1]))
    for j,line in enumerate(curves):
        if line:
            step = draw(None)
            v = draw(j*2) if line[0]==64 else sample(0,line)
            flags |= 0x20000000<<j
            if line[0]==24:
                flags |= 16
        else:
            v = draw(j*2)
            step = draw(4+j*2)
            if step:
                flags |= 0x800<<j
        pairs.append([v,v])
        steps.append(step)
    require(m.word(STATE+16)==flags and m.word(OWNER+0x48)==seed and m.word(STATE+0xfc)==OFFSET
            and not m.word(STATE+0x100),"Coordinate bank and marker")
    def check():
        values = (pairs[0][0],pairs[1][0],pairs[0][1],pairs[1][1],*steps,0,terms[8])
        require(m.get(STATE+OFFSET,32)==struct.pack("<8f",*values),"Coordinate bytes")
    check()
    counts["primary"] += 1
    counts["dynamic" if end else "plain"] += 1
    for t in range(1,max(8,end+2)+1):
        dest = t&1
        m.put(STATE+12,packed((dest<<24)|((1-dest)<<25),flags,t))
        m.call(6305,OWNER,STATE,allow=((STATE+OFFSET,24),))
        pairs = update(pairs,steps,terms[-1],curves,t,dest)
        check()
        counts["updates"] += 1


def inspect(game,m):
    counts = Counter()
    for path,label,_,data in members(game,{EFL}):
        rows = parse(data).rows
        for i,r in enumerate(rows):
            if r.kind!=5:
                continue
            d = 48+(word(data,48+16*i+4)>>8)
            require(d+316<=len(data),"Short model descriptor")
            start,extra,params = struct.unpack_from("<HHI",data,d+308)
            require(not extra and not (params>>24),"Additional bank")
            counts["models"] += 1
            if start:
                require(not (params&65535),"Mixed animation sources")
                track(m,data,d,start,counts,counts["models"])
            elif params&65535:
                counts["named_animation"] += 1
            else:
                counts["neither"] += 1
    return counts


def survey(titles,images):
    return {reg:inspect(stock(titles,reg),Coordinates(images[reg],reg,r))
            for reg,r in lookup(images).items()}


def check():
    doc = json.loads(LEDGER.read_text(encoding="utf8"))
    ref = json.loads((HERE/"effect-lists.json").read_text(encoding="utf8"))
    require(set(doc)==set(ref),"Effect regions")
    for k,r in doc.items():
        require(r["models"]==ref[k]["constructors"]["J12-06310"]==
                r["primary"]+r["named_animation"]+r["neither"] and
                r["primary"]==r["dynamic"]+r["plain"] and r["updates"]>=8*r["primary"] and
                r["dynamic"]<=r["held"]+r["linear"]+r["looping"]<=r["dynamic"]*2,
                "Coordinate totals")
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--titles",type=Path,required=True)
    args = parser.parse_args()
    from verify_ports import images
    result = survey(args.titles,images(args.config))
    require(result==check(),"Effect coordinate result changed")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
