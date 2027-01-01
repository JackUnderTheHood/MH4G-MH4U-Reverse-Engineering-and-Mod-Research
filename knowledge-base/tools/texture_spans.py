"""Match every effective TEX span to the measured pitch and its native CPU reader request."""
import argparse
import json
from pathlib import Path

from native_index import require
from textures_probes import grid, BITS, words, CHILD, OUT, DATA
from upload_probes import lookup, Upload
from layout_members import stock,members,word,HERE
from collections import Counter
import struct


LEDGER = HERE/"texture-spans.json"


def textures(game):
    for fs in (game.base,game.update):
        for path in sorted(fs.entries):
            if path.lower().endswith(".tex") and (fs is game.update or path not in game.update.entries):
                yield "file",fs.get(path)
    for path,label,_,body in members(game,{0x241F5DEB}):
        yield "member",body


def shape(data):
    require(len(data)>=20 and data[:4]==b"TEX\0" and word(data,4)&4095==0xa5,"Wrong TEX header")
    raw,dim,flags = struct.unpack_from("<3I",data,4)
    levels,x,y = dim&63,dim>>6&8191,dim>>19
    fmt,faces = flags>>8&255,flags&255
    count = levels*faces
    start = 16 if faces==1 else 124
    body = start+4*count
    require(faces in (1,6) and 0<count<=256 and body<len(data),"Texture directory bounds")
    offsets = list(struct.unpack_from("<"+"I"*count,data,start))+[len(data)-body]
    require((faces,raw>>28) in ((1,2),(6,6)) and (faces==1 or x==y) and
            x and y and x&(x-1)==y&(y-1)==0 and 0<levels<min(x,y).bit_length()
            and 0<fmt<len(BITS) and not offsets[0],"Unknown texture shape")
    for j,(a,b) in enumerate(zip(offsets,offsets[1:])):
        pitch,rows = grid(x,y,j%levels,fmt)
        require(b-a==pitch*rows>0,"Unexpected spacing between texture levels")
    return x,y,levels,faces,fmt,body,offsets

def inspect(game,m):
    counts,seen = Counter(),{}
    for source,data in textures(game):
        x,y,n,faces,fmt,start,offsets = shape(data)
        control = word(data,4)
        # Ignore the cube's extra metadata when grouping the directory and payload sizes.
        key = data[:16]
        check = (tuple(offsets),start)
        if key not in seen:
            require(m.reader(data[:start])==1 and m.word(OUT+208)==CHILD and
                    m.get(OUT+220,16)==words(x,y,1,0) and m.get(OUT+236,1)==bytes([control>>19&1]),
                    "Texture reader metadata")
            require(m.get(CHILD+20,8)==words(offsets[-1],DATA) and m.word(CHILD+28)==x|y<<16
                    and m.word(CHILD+32)==(control&0xf0000000)|1<<16|n<<8|faces and
                    m.word(CHILD+36)&255==fmt,"Texture child layout")
            require(m.pos==len(data) and m.spans[-1]==(DATA,offsets[-1])
                    and [z for _,z in m.spans[:-1]]==[16]+([108] if faces==6 else [])+[4*n*faces]
                    and m.skip==([0] if faces==1 else []),"Payload request")
            seen[key] = check
        require(seen[key]==check,"A shared header has a different directory")
        counts[source] += 1
        counts["files"] += 1
        counts["six_faces"] += faces==6
        counts["levels"] += n*faces
        counts["payload_bytes"] += offsets[-1]
        counts["format_"+str(fmt)] += 1
        counts["flag_19"] += control>>19&1
        counts["multiple_levels"] += n>1
    counts["formats"] = len({row[13] for row in seen})
    counts["native_reads"] = len(seen)
    return dict(sorted(counts.items()))


def survey(titles,images):
    return {reg:inspect(stock(titles,reg),Upload(images[reg],reg,r)) for reg,r in lookup(images).items()}

def check():
    data = json.loads(LEDGER.read_text(encoding="utf8"))
    require(set(data)=={"jpn","usa","eur"},"Texture regions")
    def rows(name,reg):
        return [s.split("\t") for s in (HERE/name).read_text(encoding="utf8").splitlines()[1:]
                if s.startswith(reg+"\t")]
    for reg,info in data.items():
        catalog = {origin:int(count) for r,origin,tag,count in rows("catalog.tsv",reg) if tag=="TEX"}
        cubes = sum(int(n) for r,t,check,n in rows("totals.tsv",reg) if t=="TEX" and check=="six_face")
        codes = [n for k,n in info.items() if k.startswith("format_")]
        require(info["files"]==sum(codes)==sum(catalog.values()) and len(codes)==info["formats"]
                and info["file"]==catalog[".tex"] and info["member"]==catalog["241F5DEB"]
                and info["six_faces"]==cubes and info["levels"]>=info["files"]+5*cubes
                and info["files"]>=info["native_reads"]>len(codes),"Texture population")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--titles",type=Path,required=True)
    args = parser.parse_args()
    from verify_ports import images
    now = survey(args.titles,images(args.config))
    require(now==check(),"Stock texture cases changed")
    print(json.dumps(now,sort_keys=True))


if __name__=="__main__":
    main()
