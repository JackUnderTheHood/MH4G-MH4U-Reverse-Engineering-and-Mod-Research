"""Verify MH4G and MH4U enemy command files without exporting commands, operands or assets."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
import struct
import zlib

import monster_probes as probes
from native_index import ROOT, file_hash, records, require
from resource_survey import DIRECTORY, MAX, half, title_reader, word
from stock_flow import REGIONS, BASE
from verify_ports import images, render as render_table

AI = ROOT/"data-tables/ai"
PREFIX = ROOT/"formats"
EMC = 0x3AABBA02
EMD = 0x0A0E48D4
ROW = struct.Struct("<4I")


@dataclass(frozen=True)
class Entry:
    group: int
    index: int
    offset: int
    length: int


def directory(data):
    """Accept the measured packed stock layout. Check the full span before returning any row."""
    require(len(data)>=384 and data[:4]==b"EMC\0" and word(data,4)==0x20120804 and
            word(data,8)==23,"Wrong EMC header")
    cursor = 384
    rows = []
    for i in range(23):
        count,base,a,b = ROW.unpack_from(data,16+i*16)
        require(base==cursor and not a and not b and count<=(len(data)-cursor)//16,
                "EMC group extent")
        cursor += count*16
        for j in range(count):
            size,start,x,y = ROW.unpack_from(data,base+j*16)
            end = start+size
            require(start==cursor and start%16==0 and not x and not y and size>0 and end<=len(data),
                    "EMC entry extent")
            cursor = (end+15)&~15
            require(cursor<=len(data) and not any(data[end:cursor]),"EMC padding")
            rows.append(Entry(i,j,start,size))
    require(cursor==len(data),"Unclaimed EMC trailer")
    return rows


def decode(data,lengths,partial=False):
    """Walk only the supplied span. A mode byte of FF is data inside its command."""
    stats = Counter()
    links = Counter()
    pairs = set()
    pos = 0
    while pos<len(data):
        code = data[pos]
        if code==255:
            require(pos==len(data)-1,"Early EMC terminator")
            stats[code] += 1
            return stats,links,pairs,pos+1
        require(code in lengths,"Unknown EMC instruction")
        mode = data[pos+1] if pos+1<len(data) else 2
        end = pos+1+lengths[code][min(2,mode)]
        if end>len(data):
            require(partial,"Incomplete EMC operands")
            return stats,links,pairs,pos
        if code in (0x14,0x20):
            links[int(code==0x14),mode] += 1
        if code==0:
            pairs.add((mode,data[pos+2]))
        stats[code] += 1
        pos = end
    require(partial,"Missing EMC terminator")
    return stats,links,pairs,pos


def members(game):
    """Read only the two measured resource classes from effective ARC v19 members."""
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
                    if kind not in (EMC,EMD):
                        continue
                    amount = flags&0xFFFFFF
                    require(6<=packed<=MAX and amount<=MAX,"Unexpected member length")
                    f.seek(base+off)
                    dec = zlib.decompressobj()
                    body = dec.decompress(f.read(packed),amount+1)
                    require(dec.eof and len(body)==amount and not dec.unused_data and not dec.unconsumed_tail,
                            "Unexpected stream")
                    yield path,label.partition(b"\0")[0],kind,body


def number(name,suffix):
    part = re.fullmatch(rb"enemy\\em([0-9]{3})\\data\\em\1"+suffix,name)
    require(part is not None,"Unexpected enemy resource key")
    return int(part[1])


def archive_id(name):
    part = re.fullmatch(r"data/em([0-9]{3})\.arc",name)
    require(part is not None,"Unexpected enemy archive")
    return int(part[1])


def key(image,pointer):
    a = pointer-BASE
    require(0<=a<len(image),"Resource name outside image")
    end = image.find(b"\0",a,a+64)
    require(end>a,"No complete name")
    return image[a:end]


def effective(titles,image,reg,row):
    game = title_reader().Game(titles,reg)
    pins = {(r["region"],r["layer"]):r for r in records(PREFIX/"inputs.tsv")}
    for layer,fs in (("base",game.base),("update",game.update)):
        pin = pins[reg,layer]
        require(fs.path.stat().st_size==int(pin["bytes"]) and file_hash(fs.path)==pin["sha256"],
                "Wrong title revision")
    emd,emc = {},{}
    for name,label,kind,d in members(game):
        if kind==EMD:
            require(label not in emd and name=="data/em_data.arc" and len(d)>=192 and
                    d[:4]==b"emd\0" and word(d,4)==1 and not word(d,24),"Parameter record")
            emd[label] = d
        else:
            idx = archive_id(name)
            require((idx,label) not in emc,"Duplicate key in archive")
            emc[idx,label] = d
    require(len(emd)==110 and len(emc)==124,"Resource count")
    requested = {}
    for index,a,b in probes.resource_pointers(image,row):
        parameters,script = key(image,a),key(image,b)
        require(parameters in emd and (index,script) in emc,"Species lookup")
        requested[index] = (number(parameters,b""),number(script,b"_cmd"))
    found = {(index,number(tag,b"_cmd")):data for (index,tag),data in emc.items()}
    require(len(found)==len(emc) and len(requested)==123,"Species key ambiguity")
    return found,requested,emd


def reference_prefix(data,sizes):
    """Use the extent of the short historical window. The byte comparison itself is private."""
    group = [e for e in directory(data) if e.group==1]
    table = list(records(AI/"script-commands.tsv"))
    require(len(table)==28 and len(group)==74,"Comparison program")
    prefix_bytes = prefix_count = 0
    for i,r in enumerate(table):
        entry = group[i]
        boundary = 0x3AF0
        piece = data[entry.offset:min(boundary,entry.offset+entry.length)]
        truncated = i==27
        st,_,_,used = decode(piece,sizes,partial=truncated)
        require(entry.index==i and r["entry_id"].endswith(f".e{i:02X}") and
                (st.total(),len(st),used)==tuple(int(r[k]) for k in ("commands","distinct_codes","bytes")) and
                (255 in st)!=truncated,"Different prefix summary")
        if truncated:
            require(len(piece)-used==1 and piece[used]==2,"Changed final partial instruction")
        prefix_bytes += used
        prefix_count += st.total()
    last = group[27]
    st,_,_,used = decode(data[last.offset:last.offset+last.length],sizes)
    return dict(visible_bytes=prefix_bytes,visible_records=prefix_count,
                total_entries=len(group),full_entry_bytes=used,full_entry_records=st.total())

def count_file(data,sizes):
    inventory = directory(data)
    by_group = Counter(e.group for e in inventory)
    result = defaultdict(Counter)
    opcodes = Counter()
    raw = set()
    pairs = set()
    destinations = set()
    for e in inventory:
        segment = data[e.offset:e.offset+e.length]
        stats,links,choices,used = decode(segment,sizes)
        require(used==e.length and stats[255]==1,"Entry should be fully consumed")
        group = result[e.group]
        group["entries"] += 1
        group["length"] += used
        group["commands"] += stats.total()-1
        group["action"] += stats[0]
        group["descriptor"] += stats[1]
        group["area"] += stats[3]
        group["program1"] += stats[0x14]
        group["program0"] += stats[0x20]
        group["empty"] += used==1
        for dest,target in links:
            require(target<by_group[dest],"Direct entry operand exceeds known directory")
            destinations.add((e.group,e.index,dest,target))
        raw.add(segment)
        pairs.update(choices)
        opcodes.update(stats)
    return result,opcodes,raw,pairs,destinations


GROUPS = "entries length commands empty action descriptor area program1 program0".split()


def render(columns,rows):
    return render_table(columns,(dict(zip(columns,r,strict=True)) for r in rows))


def survey(titles,programs):
    starts = probes.lookup(programs)
    snapshots = {reg:effective(titles,programs[reg],reg,starts[reg]) for reg in REGIONS}
    files,requests,parameters = snapshots["jpn"]
    for reg,(other,selected,params) in snapshots.items():
        require(files==other and requests==selected and set(params)==set(parameters),"Regional EMC or key change")
    sizes = probes.lengths()
    decoded = {}
    codes = Counter()
    groups = defaultdict(Counter)
    rows = []
    segments = set()
    actions = set()
    number_of_edges = 0
    for (archive,member),data in sorted(files.items()):
        key_id,requested = requests[archive]
        if data not in decoded:
            decoded[data] = (len(decoded)+1,*count_file(data,sizes))
        family,by_group,opcodes,raw,pairs,edges = decoded[data]
        for group,c in by_group.items():
            groups[group].update(c)
            groups[group]["members"] += 1
        codes.update(opcodes)
        segments.update(raw)
        actions.update(pairs)
        number_of_edges += len(edges)
        rows.append((archive,key_id,member,int(requested==member),family,
                     len(data),len(by_group),opcodes[255],opcodes.total()-opcodes[255],
                     len(raw),len(pairs),len(edges)))
    prefix = reference_prefix(files[40,40],sizes)
    aliases = [i for (i,k),body in files.items() if body==files[40,40]]
    require(sorted(aliases)==[40,41,115],"Historical command class")
    info = dict(regions=list(REGIONS),same_command_bytes=True,parameter_members=len(parameters),
                distinct_parameter_keys=len({a for a,b in requests.values()}),
                distinct_command_keys=len({b for a,b in requests.values()}),archives=len(requests),
                members=len(rows),distinct_members=len(decoded),entries=codes[255],distinct_entries=len(segments),
                commands=codes.total()-codes[255],command_types=len(codes)-1,raw_action_pairs=len(actions),
                distinct_entry_links_per_member_sum=number_of_edges,reference=prefix)
    return {
        "enemy-keys.tsv":render(("archive parameter command requested content_class bytes groups entries "
                                  "commands distinct_entries action_pairs entry_links").split(),rows),
        "enemy-programs.tsv":render(["program","members",*GROUPS],(
            (k,groups[k]["members"],*(groups[k][h] for h in GROUPS)) for k in range(23))),
        "enemy-codes.tsv":render(["opcode","occurrences","role"],(
            (f"0x{k:02X}",codes[k],"end" if k==255 else "command") for k in (*range(146),255))),
        "enemy-summary.json":(json.dumps(info,sort_keys=True,indent=2)+"\n").encode()
    }


def check():
    labels = list(records(PREFIX/"enemy-keys.tsv"))
    prog = list(records(PREFIX/"enemy-programs.tsv"))
    codes = list(records(PREFIX/"enemy-codes.tsv"))
    info = json.loads((PREFIX/"enemy-summary.json").read_text(encoding="utf8"))

    def total(rows,key):
        return sum(int(r[key]) for r in rows)
    require([int(r["program"]) for r in prog]==list(range(23)) and
            [int(r["opcode"],16) for r in codes]==[*range(146),255],"Lost a command or program")
    require(len(labels)==info["members"] and len({r["content_class"] for r in labels})==info["distinct_members"] and
            sorted(int(r["archive"]) for r in labels if r["requested"]=="1")==list(range(1,124)),
            "Archive and lookup keys")
    require(total(labels,"commands")==total(prog,"commands")==info["commands"]==
            total(codes[:-1],"occurrences") and total(labels,"entries")==total(prog,"entries")==
            info["entries"]==int(codes[-1]["occurrences"]),"Decoded counts")
    for index,role in ((0,"action"),(1,"descriptor"),(3,"area"),(20,"program1"),(32,"program0")):
        require(total(prog,role)==int(codes[index]["occurrences"]),"Operation counts")
    require(total(labels,"entry_links")==info["distinct_entry_links_per_member_sum"] and
            total(prog,"members")==total(labels,"groups"),"Graph counts")
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--titles",type=Path)
    p.add_argument("--config",type=Path)
    a = p.parse_args()
    require(bool(a.titles)==bool(a.config),"Provide both private inputs or neither")
    info = check()
    if a.titles:
        for name,expected in survey(a.titles,images(a.config)).items():
            require((PREFIX/name).read_bytes()==expected,"Derived enemy data changed at "+name)
    print(json.dumps(dict(verified_files=bool(a.titles),**info),sort_keys=True))


if __name__=="__main__":
    main()
