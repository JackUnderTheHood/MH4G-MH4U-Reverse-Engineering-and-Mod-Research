"""Read every effective LMT track and check one native CPU result per descriptor."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from curves_probes import (lookup, Pose, OWNER, STATE, DATA, PEER, WIDTHS, decode, interpolate,
                           close, f32, floats)
from layout_members import stock, members, word, half, HERE
from native_index import require
from replay_native import u32

TYPE = 0x76820D81
LEDGER = HERE/"motion-curves.json"
VARIABLE = (3,4,5,6,7,11,12,13)
SIZES = {1:0,2:0,3:16,4:8,5:4,6:8,7:4,11:4,12:4,13:4}


def durations(code,keys):
    require(code in VARIABLE and keys and len(keys)%SIZES[code]==0,"Partial motion key")
    if code==6:
        seq = keys[7::8]
    elif code in (7,11,12,13):
        seq = bytes(x>>4 for x in keys[3::4])
    else:
        fmt = {3:"<12xI",4:"<6xH",5:"<3xB"}[code]
        seq = [x for x, in struct.iter_unpack(fmt,keys)]
    require(seq[-1]==0 and 0 not in seq[:-1],"Wrong motion terminator")
    return seq


def entries(data):
    end = len(data)
    require(end>=8 and data[:6]==b"LMT\0C\0","LMT version")
    slots = half(data,6)
    header = 8+slots*4
    require(header<=end,"LMT slots")
    for j in range(slots):
        p = word(data,8+4*j)
        if not p:
            continue
        require(header<=p<=end-56,"Clip directory")
        base,count,positions = struct.unpack_from("<3I",data,p)
        bound = word(data,p+52)
        first = base+36*count
        require(p+56<=base<=first<=bound<=end-288 and positions>0,"Clip sections")
        yield j,positions,first,bound,range(base,first,36)


def evaluate(m,desc,keys,basis,seq,selected):
    code = desc[0]
    stride = SIZES[code]
    j = min(selected,len(seq)-1)
    offset = j*stride
    left = sum(seq[:j])
    elapsed = seq[j]/2
    if seq:
        m.put(DATA,keys)
    if basis:
        m.put(PEER,basis)
    m.put(STATE,desc[:12]+u32(DATA if keys else 0)+desc[16:32]+u32(PEER if basis else 0))
    m.call(18976,OWNER,STATE,allow=((OWNER,16),))
    require(m.get(OWNER,16)==u32(STATE)+f32(0)+u32(DATA if keys else 0)+desc[4:8],"Motion copy")
    if j:
        m.put(OWNER+4,f32(left)+u32(DATA+offset))
    m.singles(left+elapsed)
    m.call(18981,OWNER,allow=((OWNER+4,8),))
    require(not m.writes and m.get(OWNER+12,4)==desc[4:8],"Cached interval")
    if not keys:
        require(b"".join(m.bits(n) for n in range(4))==desc[16:32],"Inline pose")
        return
    span = floats(basis)
    x = decode(code,keys[offset:offset+stride],span)
    y = decode(code,keys[offset+stride:offset+stride*2],span) if elapsed else x
    expected = interpolate(code,x,y,.5 if elapsed else 0)
    close(m.vector(len(expected)),expected)


def inspect(game,m):
    counts = Counter()
    for path,label,_,data in members(game,{TYPE}):
        counts["lists"] += 1
        for j,n,start,limit,tracks in entries(data):
            counts["clips"] += 1
            for ordinal,at in enumerate(tracks):
                desc = data[at:at+36]
                code,channel,reserved,target = desc[:4]
                weight,size,pos = struct.unpack_from("<III",desc,4)
                ext = word(desc,32)
                require(code in SIZES and WIDTHS[code]==SIZES[code] and reserved==0 and
                        weight==0x3f800000 and channel in range(6),"Motion header")
                require((channel%3==0)==(code in (2,6,7,11,12,13)),"Motion class")
                require((pos==size==0 and code in (1,2)) or
                        (code in VARIABLE and 0<size<=0x10000 and start<=pos<=limit-size),"Key bounds")
                require((start<=ext<=limit-32) if code in (4,5,7,11,12,13) else ext==0,"Motion basis")
                keys = data[pos:pos+size]
                basis = data[ext:ext+32] if ext else b""
                seq = durations(code,keys) if keys else [0]
                require(not keys or sum(seq)+1==n,"Motion span")
                selected = (j+ordinal)%len(seq)
                evaluate(m,desc,keys,basis,seq,selected)
                counts["tracks"] += 1
                counts[f"code_{code:02}_channel_{channel}"] += 1
                if keys:
                    counts["variable"] += 1
                    counts[f"keys_{code:02}"] += len(seq)
                    counts["keys"] += len(seq)
                    counts["at_end" if not seq[selected] else "midpoints"] += 1
                    counts["longest"] = max(counts["longest"],len(seq))
                    counts["duration"] += n-1
                else:
                    counts["inline"] += 1
    return counts


def survey(titles,images):
    return {reg:inspect(stock(titles,reg),Pose(images[reg],reg,r)) for reg,r in lookup(images).items()}


def check():
    doc = json.loads(LEDGER.read_text(encoding="utf8"))
    require(set(doc)=={"jpn","usa","eur"},"Motion coverage")
    for region,r in doc.items():
        lines = (HERE/"totals.tsv").read_text(encoding="utf8").splitlines()
        side = {k:int(v) for name,kind,k,v in (s.split("\t") for s in lines[1:]) if
                name==region and kind=="LMT"}
        require(r["clips"]==side["filled"] and r["tracks"]==side["tracks"]==r["inline"]+r["variable"]
                ==sum(n for k,n in r.items() if k.startswith("code_"))
                and r["variable"]==r["midpoints"]+r["at_end"]
                and r["keys"]==sum(r[f"keys_{k:02}"] for k in VARIABLE),"Motion totals")
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--titles",type=Path,required=True)
    args = parser.parse_args()
    from verify_ports import images
    now = survey(args.titles,images(args.config))
    require(now==check(),"Stock motion cases changed")
    print(json.dumps(now,sort_keys=True))


if __name__=="__main__":
    main()
