"""Check the color-only inputs of all ordinary EFL model descriptors and their stock particle updates."""
import argparse
from collections import Counter
import json
from pathlib import Path

from effect_lists import parse,EFL
from layout_members import members,stock,half,word,HERE
from native_index import require
from particles_probes import (Particle,lookup,sample,selected,key_weight,OWNER,STATE,DATA,SPEC,VT)
from replay_native import u32

LEDGER = HERE/"particle-colors.json"


def track(data,base):
    """Keep the two packed defaults distinct from a descriptor-relative timed source."""
    require(0<=base<=len(data)-316,"Truncated model descriptor")
    style = data[base+64]
    a,b = data[base+72:base+76],data[base+76:base+80]
    off = half(data,base+66)
    require(style in (0,1,7,8,15,23,32) and (off or bool(style)==(a!=b)),"Color flags and defaults")
    if not off:
        return style,a,b,None
    p = base+off
    require(off>=320 and p+4<=len(data),"Timed color offset")
    h = word(data,p)
    n,mode,loop,clock = h&255,h>>27&7,h>>30&1,h>>24&7
    require(h&0xffffff00 in (0,0x200,0x01000000,0x01000200,0x08000200,0x18000200,0x40000200,0x50000200)
            and n in (2,3,4,5,6,10,11,12,14,15,17,18) and (mode!=2 or n==5)
            and (mode!=1 or n==3) and p+4+n*12<=len(data),"Timed color header")
    times,left,right = [],[],[]
    for j in range(n):
        r = p+4+j*12
        t = word(data,r)
        require(t<=300 and (not times or t>times[-1]),"Color key order")
        times.append(t)
        left.append(data[r+4:r+8])
        right.append(data[r+8:r+12])
    require(bool(h&0x200)==(left==right),"Single-track flag and endpoints")
    return style,a,b,(off,data[p:p+4+n*12],times,left,None if h&0x200 else right,mode,loop,clock)


def direct(m,a,b,style,seed):
    if style&15:
        n = 4 if style&16 else 1
        factors = [int(m.draw(seed,(k if n==4 else 0)+1)*256) for k in range(4)]
        return bytes(selected(a,b,factors)),n
    return (b if style&32 and not m.roll(seed+1)&1 else a),int(bool(style&32))


def check_row(m,row,counts):
    style,a,b,curve = row
    counts["models"] += 1
    seed = (199*counts["models"]+4093)&4095
    m.put(OWNER+0x48,u32(seed))
    m.put(OWNER+0x168,a+b)
    m.put(OWNER+0x18c,u32(style))
    m.put(DATA+64,u32(style|((curve[0] if curve else 0)<<16)))
    m.clear()
    if curve:
        off,raw,times,left,right,mode,loop,clock = curve
        m.put(DATA+off,raw)
        counts["keys"] += len(times)
        counts["tracks"] += 1
        counts["loop"] += bool(loop)
        counts["nonzero_start"] += bool(times[0])
        counts["clock_"+str(clock)] += 1
        counts["mode_"+str(mode)] += 1
        counts["dual"] += bool(right)
        weight = key_weight(m.roll(seed+2))
        m.put(OWNER+128,u32(0 if clock else 9))
        m.put(STATE+20,u32(8 if clock else 0))
        expected = sample(times,left,right,0,weight,mode,loop)
        draws = 1
    else:
        counts["unkeyed"] += 1
        counts["different_defaults"] += a!=b
        expected,draws = direct(m,a,b,style,seed+1)
        weight = 0
    # Supply only this channel, with other model features neutral.
    m.call(6296,OWNER,STATE,SPEC,allow=((STATE,0x120),(OWNER+0x44,8),(VT+4,4),(VT+128,64),
                                        (SPEC,16),(SPEC+32,4)))
    flags = 0x20003 if curve else 3
    require(m.get(STATE+260,4)==expected and m.get(STATE+240,8)==expected*2
            and m.word(STATE+256)>>16==weight and m.word(STATE+16)==flags
            and m.word(OWNER+0x48)==seed+12+draws,"Initial color and both destinations")
    if not curve:
        return
    for t in range(times[-1]+2):
        m.put(STATE+12,u32((1+(t&1))<<24))
        m.put(STATE+20,u32(t+1 if clock else t))
        m.put(OWNER+128,u32(t if clock else t+1))
        dst = 1-(t&1)
        ok = m.call(6300,OWNER,STATE,allow=((STATE+16,4),(STATE+260,4),(STATE+240+4*dst,4),
                                            (STATE+128+16*dst,16),(STATE+208+16*dst,16)))
        color = sample(times,left,right,t,weight,mode,loop)
        require(ok==1 and m.get(STATE+260,4)==m.get(STATE+240+4*dst,4)==color
                and sum(p==STATE+260 for p,n in m.writes)==1,"Active base and endpoint")
        counts["updates"] += 1


def inspect(game,m):
    counts = Counter()
    for _,_,_,data in members(game,{EFL}):
        for j,row in enumerate(parse(data).rows):
            if row.kind!=5:
                continue
            require(not row.alternate,"Alternate model class")
            start = 48+(word(data,48+16*j+4)>>8)
            check_row(m,track(data,start),counts)
    require(m.summary[6296]==counts["models"] and m.summary[6300]==counts["updates"],"Particle cases")
    return dict(sorted(counts.items()))


def survey(titles,images):
    return {reg:inspect(stock(titles,reg),Particle(images[reg],reg,r)) for reg,r in lookup(images).items()}


def check():
    data = json.loads(LEDGER.read_text(encoding="utf8"))
    other = json.loads((HERE/"effect-coordinates.json").read_text(encoding="utf8"))
    require(set(data)==set(other)=={"jpn","usa","eur"},"Regions")
    for reg,v in data.items():
        require(other[reg]["models"]==v["models"]==v["unkeyed"]+v["tracks"] and
                v["tracks"]==v["clock_0"]+v["clock_1"]==sum(v["mode_"+str(j)] for j in range(4))
                and 0<v["dual"]<=v["tracks"] and v["loop"]>=v["mode_2"] and
                v["tracks"]*2<=v["keys"]<=v["updates"]<=302*v["tracks"],"Color totals")
    return data

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--titles",type=Path,required=True)
    args = parser.parse_args()
    from verify_ports import images
    now = survey(args.titles,images(args.config))
    require(now==check(),"Stock color cases changed")
    print(json.dumps(now,sort_keys=True))


if __name__=="__main__":
    main()
