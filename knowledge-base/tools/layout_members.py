"""Inspect the stock layout directory and compare supported page requests to the actual member keys."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import zlib

from native_index import ROOT, require, file_hash
from resource_survey import MAX, REGIONS, DIRECTORY, title_reader, half, word

LAYOUT = 0x15302EF4
LENGTHS = (108,56,40,124,48,136)
HERE = ROOT/"formats"


def members(game,kinds):
    """Stream selected member classes. The update shadows whole archives."""
    for fs in (game.base,game.update):
        with fs.path.open("rb") as f:
            for path,(base,size) in sorted(fs.entries.items(),key=lambda kv:kv[1][0]):
                if (fs is game.base and path in game.update.entries) or not path.lower().endswith(".arc"):
                    continue
                f.seek(base)
                head = f.read(12)
                require(len(head)==12 and head[:4]==b"ARC\0" and half(head,4)==19,"Unexpected ARC")
                end = 12+half(head,6)*DIRECTORY.size
                require(end<=size,"Lost directory")
                toc = f.read(end-12)
                require(len(toc)==end-12,"Short directory")
                for label,kind,packed,flags,off in DIRECTORY.iter_unpack(toc):
                    require(end<=off and off+packed<=size,"ARC order")
                    end = off+packed
                    if kind not in kinds:
                        continue
                    amount = flags&0xFFFFFF
                    require(6<=packed<=MAX and amount<=MAX,"Unexpected member length")
                    f.seek(base+off)
                    dec = zlib.decompressobj()
                    body = dec.decompress(f.read(packed),amount+1)
                    require(dec.eof and len(body)==amount and not dec.unused_data and not dec.unconsumed_tail,
                            "Unexpected stream")
                    yield path,label.partition(b"\0")[0],kind,body


def stock(titles,reg):
    game = title_reader().Game(titles,reg)
    pins = [line.split("\t") for line in (HERE/"inputs.tsv").read_text(encoding="utf8").splitlines()[1:]]
    for layer,fs in (("base",game.base),("update",game.update)):
        require([reg,layer,str(fs.path.stat().st_size),file_hash(fs.path)] in pins,"Wrong title")
    return game


def decode(data):
    require(len(data)>=48 and data[:8]==b"lyt\0\x0c\x07\0\0","Layout revision")
    p = word(data,40)
    require(48<=p<len(data) and p%4==0,"Layout directory")
    groups = []
    types = Counter()
    while True:
        require(p<=len(data)-4,"Missing layout end")
        kind = word(data,p)
        if kind==255:
            break
        require(kind<len(LENGTHS) and p<=len(data)-LENGTHS[kind],"Unknown or short record")
        code,q = struct.unpack_from("<II",data,p+8)
        if q:
            end = data.find(b"\0",q,min(len(data),q+1024))
            require(0<q<end and code==0xFFFFFFFF^zlib.crc32(data[q:end]),"Node name or CRC")
        if kind==2:
            groups.append((code,{}))
        elif q and groups:
            groups[-1][1].setdefault(code,[]).append(kind)
        types[kind] += 1
        p += LENGTHS[kind]
    require(len(groups)==word(data,8),"Layout group count")
    return groups,types


def examine(game,m,book):
    files,summary,types = {},Counter(),Counter()
    languages = [""] if m.jp else ["eng/","fre/","ger/","ita/","spa/"]
    targets = {lang+f"data/pl_wp{m.word(m.files+4*i):02}_lyt.arc":i for lang in languages for i in book}
    seen = set()
    for path,label,_,d in members(game,{LAYOUT}):
        groups,kinds = decode(d)
        summary["groups"] += len(groups)
        types.update(kinds)
        key = (path,label)
        require(key not in files,"Duplicate layout identity")
        files[key] = (tuple((k,tuple((h,tuple(t)) for h,t in g.items())) for k,g in groups),kinds)
        summary["duplicate_names_in_group"] += sum(len(v)>1 for _,g in groups for v in g.values())
        if path not in targets:
            continue
        require(path not in seen and len(groups)==1,"Ambiguous guide")
        seen.add(path)
        identity,nodes = groups[0]
        for diagrams,labels,_ in book[targets[path]]:
            for tag,requests in (("diagrams",diagrams),("labels",labels)):
                for group,name in requests:
                    require(group==identity and len(nodes.get(name,()))==1,"Missing layout node")
                    kind = nodes[name][0]
                    summary[f"{tag}_type_{kind}"] += 1
            summary["pages"] += 1
    require(seen==targets.keys(),"Missing guide archives")
    summary["layout_members"] = len(files)
    summary["guide_archives"] = len(seen)
    return files,dict(summary,records=dict(sorted((str(k),v) for k,v in types.items())))


def compare(us,eu):
    def normalize(files,region):
        out = {}
        directory = "system/swkbd/archive_"+region.lower()+"/"
        for (p,label),v in files.items():
            if p.startswith(directory):
                p = "system/swkbd/region/"+p[len(directory):]
            require((p,label) not in out,"Ambiguous region normalization")
            out[p,label] = v
        return out
    left,right = normalize(us,"us"),normalize(eu,"eu")
    common = left.keys() & right.keys()
    require(len(common)+1==len(left)==len(right) and all(left[k]==right[k] for k in common),
            "Unexpected named layout differences")
    for region,table in (("US",left),("EU",right)):
        (path,label), = table.keys()-common
        require(path=="system/swkbd/region/Full.arc" and label.endswith(b"ChangeDictionary"+region.encode()),
                "Unexpected keyboard member")
    return {"exact_path_and_label":len(us.keys() & eu.keys()),"common_after_keyboard_directory":len(common),
            "localized_dictionary":len(left)-len(common)}


def survey(titles,images):
    from notes_probes import lookup,Notes,catalog
    rows = lookup(images)
    doc = {}
    west = []
    books = []
    for reg in REGIONS:
        m = Notes(images[reg],reg,rows[reg])
        book = catalog(m)
        files,doc[reg] = examine(stock(titles,reg),m,book)
        books.append(book)
        if reg!="jpn":
            west.append(files)
    require(books[0]==books[1]==books[2],"Guide requests disagree")
    doc["western_comparison"] = compare(*west)
    return {HERE/"layout-members.json":json.dumps(doc,sort_keys=True,indent=2)+"\n"}


def check():
    doc = json.loads((HERE/"layout-members.json").read_text(encoding="utf8"))
    for r,n,k in zip(REGIONS,(477,2268,2268),(1,5,5)):
        row = doc[r]
        require(row["layout_members"]==n and row["pages"]==41*k and row["guide_archives"]==15*k and
                row["labels_type_3"]==405*k and row["diagrams_type_1"]==121*k and
                row["groups"]==row["records"]["2"] and not row["duplicate_names_in_group"],
                "Layout or guide totals")
    require(doc["western_comparison"]["localized_dictionary"]==1,"Keyboard scope")
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--titles",required=True,type=Path)
    args = parser.parse_args()
    from verify_ports import images
    for path,expected in survey(args.titles,images(args.config)).items():
        require(path.read_bytes()==expected.encode(),"Layout census changed")
    print(json.dumps(check(),sort_keys=True))


if __name__=="__main__":
    main()
