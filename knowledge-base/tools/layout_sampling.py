"""Compare every direct layout animation key and midpoint with native CPU state writes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from layout_members import stock,word,members,HERE
from native_index import require
from panel_links import lookup_groups,identify,parse,TYPE,check as previous
from replay_native import u32
from timeline_probes import (Timeline,lookup,f32,TRACK,SOURCE,ROWS,LEAF,ANCHOR,TARGET)

KEY = HERE/"layout-sampling.json"
PACKED = (14,15,16,17,18,23,24)


def single(x):
    return struct.unpack("<f",f32(x))[0]


def midpoint(channel,mode,left,right):
    a,b = left[1],right[1]
    if channel==13 or mode==0:
        return a
    # At t=1/2 the two Hermite value weights are 1/2, the slopes enter with opposite signs.
    if channel in PACKED:
        if mode==2:
            correction = single(single(left[3]*.125)-single(right[2]*.125))
            return bytes(x if x==y else min(255,max(0,int(single((x+y)*.5+correction))))
                         for x,y in zip(a,b))
        return bytes((x+y)//2 for x,y in zip(a,b))
    x = struct.unpack("<f",a)[0]
    y = struct.unpack("<f",b)[0]
    result = single(x*.5+y*.5)
    if mode==2:
        result = single(result+single(left[3]*.125))
        result = single(result-single(right[2]*.125))
    return f32(result)


def sample_cases(keys,channel,mode):
    for i,(at,data,_,_) in enumerate(keys):
        last = i==len(keys)-1
        # Arithmetic at the start of a segment can change the sign of a zero.
        if not last and mode and channel not in (*PACKED,13):
            x = struct.unpack("<f",data)[0]
            y = struct.unpack("<f",keys[i+1][1])[0]
            x = x+y*0.0
            if mode==2:
                x = x+keys[i][3]*0.0+keys[i+1][2]*0.0
            data = f32(x)
        yield i,at,data,last
        if not last:
            yield i,(at+keys[i+1][0])/2,midpoint(channel,mode,keys[i],keys[i+1]),False


def expected(tag,channel,data):
    """Generate the modified object independently of the CPU fixture's table."""
    buffer = bytearray(136)
    if tag in (1,3):
        offset = {0:0,1:4,5:16,6:20,11:28,12:32,13:36,14:24,26:None}[channel]
        dest = ANCHOR if tag==3 else LEAF
    else:
        require(tag in (0,5),"Unexpected animated target")
        dest = LEAF
        offset = {0:16,1:20,3:32,4:36,5:40,6:44,7:48,8:52,9:56,11:80,12:84,
                  13:88,14:64,15:64,16:68,17:72,18:76,23:112,24:116,26:4}[channel]
    if offset is not None:
        if channel==13:
            data = u32((data[0]&1)*(1 if tag in (1,3) else 128))
        if channel==12:
            v = struct.unpack("<f",data)[0]
            data = f32(max(0.0,min(2.0,v)))
        if channel==14 and tag in (0,5):
            data *= 4
        buffer[offset:offset+len(data)] = data
    return dest,offset,bytes(buffer)


def track(m,body,q,tag,results):
    control,ref = struct.unpack_from("<II",body,q)
    count,channel,mode = control>>16,(control>>8)&255,(control>>4)&15
    require(0<count<=28,"Sample size bound")
    m.track((0,1,None,2,None,4)[tag],channel,mode,count)
    m.put(SOURCE,u32(control))
    m.put(ROWS,body[ref:ref+16*count])
    keys = list(struct.iter_unpack("<f4sff",body[ref:ref+16*count]))
    results[f"tag_{tag}_channel_{channel:02}"] += 1
    for cursor,time,data,done in sample_cases(keys,channel,mode):
        dest,offset,reference = expected(tag,channel,data)
        m.put(dest,bytes(136 if dest==LEAF else 48))
        m.put(TARGET+18,bytes(1))
        m.singles(time)
        end = m.run_entry(18964,TRACK)
        size = 136 if dest==LEAF else 48
        got = m.get(dest,size)
        require(end==int(done) and m.word(TRACK+20)==cursor and m.get(TARGET+18,1)==bytes([3]),
                "Time position, completion or update")
        require(got==reference[:size],"Property value")
        if offset is None:
            require(not any(dest<=p<dest+size for p,width in m.writes),"Ignored group channel")
            results["inactive_samples"] += 1
        results["samples"] += 1
    results["tracks"] += 1
    results["keys"] += count


def inspect(game,m):
    known = lookup_groups(game)
    results = Counter()
    for path,_,_,data in members(game,{TYPE}):
        rows,_ = parse(data,Counter())
        for row in rows:
            if row is None:
                continue
            pos,a,n,c,k,end = row
            for q in range(a,a+16*n,16):
                g,node = struct.unpack_from("<II",data,q+8)
                tag, = {t for p,t in known[identify(path),g,node]}
                track(m,data,q,tag,results)
    return results


def survey(titles,images):
    return {reg:inspect(stock(titles,reg),Timeline(images[reg],reg,r)) for reg,r in lookup(images).items()}

def check():
    doc = json.loads(KEY.read_text(encoding="utf8"))
    ref = previous()
    require(set(doc)==set(ref),"Sampling regions")
    for reg,r in doc.items():
        require(r["tracks"]==ref[reg]["tracks"]==sum(n for k,n in r.items() if k.startswith("tag_"))
                and r["keys"]==ref[reg]["keys"] and r["samples"]==2*r["keys"]-r["tracks"]
                and r["inactive_samples"]>=r["tag_1_channel_26"]>0,"Channel census")
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--titles",required=True,type=Path)
    args = parser.parse_args()
    from verify_ports import images
    current = survey(args.titles,images(args.config))
    require(current==check(),"Layout samples changed")
    print(json.dumps(current,sort_keys=True))


if __name__=="__main__":
    main()
