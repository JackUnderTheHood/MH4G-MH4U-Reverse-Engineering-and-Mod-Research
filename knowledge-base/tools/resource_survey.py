"""Read structural measurements from the user's unencrypted base and update titles.

Runs without a game or emulator. Outputs contain aggregate measurements only.
A failed check restricts that hypothesis. It need not mean that a file is corrupt.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import zlib

from native_index import ROOT, file_hash, require

HERE = ROOT / "formats"
REGIONS = ("jpn","usa","eur")
U16 = struct.Struct("<H")
U32 = struct.Struct("<I")
DIRECTORY = struct.Struct("<64s4I")
MAX = 64*1024*1024


def word(data,pos):
    return U32.unpack_from(data,pos)[0]


def half(data,pos):
    return U16.unpack_from(data,pos)[0]


def title_reader():
    path = ROOT.parent / "equipment/layered-equipment/tools/romfs.py"
    spec = importlib.util.spec_from_file_location("stock_resources",path)
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    targets = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))
    api.TARGETS["jpn"] = ("0011d700","00000004",targets["jpn"]["code_sha256"])
    return api


def archive(raw):
    """Walk one stock ARC v19. Validate directory, member order and zlib consumption."""
    require(len(raw) >= 12 and raw[:4] == b"ARC\0" and half(raw,4) == 19, "Unsupported archive")
    n = half(raw,6)
    end = 12 + n * DIRECTORY.size
    require(end <= len(raw),"Short ARC directory")
    for i in range(n):
        label,kind,packed,flags,offset = DIRECTORY.unpack_from(raw,12+i*DIRECTORY.size)
        size = flags & 0xFFFFFF
        require(offset >= end and 6 <= packed and offset+packed <= len(raw),"Overlapping or short ARC entry")
        d = zlib.decompressobj()
        result = d.decompress(raw[offset:offset+packed],size+1)
        require(d.eof and not d.unused_data and not d.unconsumed_tail and len(result) == size,
                "Unexpected expanded size or zlib extent")
        yield label.partition(b"\0")[0],kind,flags>>24,offset,offset-end,result
        end = offset+packed


def mark(body,kind):
    """Return a short format label. Never return an arbitrary member name or contents."""
    if kind == 0x628DFB41 and body.startswith(b"\x08\0\0\0"):
        return "count-8"
    if kind == 0x51FC779F and body.startswith(b"SBC\xff"):
        return "SBC-FF"
    if kind == 0x1BBFD18E and body.startswith(b"\xA0\0\0\0v005"):
        return "v005"
    sig = body[:4].rstrip(b"\0")
    return sig.decode("ascii") if re.fullmatch(rb"[A-Za-z][a-zA-Z0-9_ ]{1,3}",sig) else "unclassified"


def valid_areas(data):
    def indices(p,step):
        if p:
            while p < len(data) and data[p] != 255:
                if p+step > len(data):
                    raise ValueError("EMD row outside file")
                yield p
                p += step
            if p >= len(data):
                raise ValueError("Missing EMD terminator")
    count = 0
    for pos in indices(word(data,0x48),8):
        for row in indices(word(data,pos+4),16):
            n, start = data[row+1], word(data,row+4)
            if n and (start == 0 or start + n*12 > len(data)):
                raise ValueError("EMD position outside file")
            count += n
    return count


def measures(tag,d):
    """Return tested relationships and separate counts. Never guess a union from a single row."""
    n = len(d)
    def w(at):
        return word(d,at)
    def h(at):
        return half(d,at)
    tests, sums = {}, {}
    if tag == "MOD":
        p,mat = h(8),h(10)
        tests["e6"] = n >= 128 and h(4) == 0xE6
        tests["material_end"] = w(48)+mat*128 == w(52)
        tests["stream_end"] = w(56)+w(24) == w(60)
        if p:
            tests["draw_bounds"] = 128 <= w(52) <= w(52)+48*p <= w(56) <= w(60) <= n
            tests["index_extent"] = n == w(60)+2*(w(16)-1)
            if tests["draw_bounds"]:
                offsets = range(w(52),w(52)+48*p,48)
                tests["material_selectors"] = all(((w(i+4)>>12)&4095) < mat for i in offsets)
                tests["strips"] = all(w(60)+2*(w(i+24)+w(i+28)) <= n for i in offsets)
        else:
            tests["empty"] = n == 132 and w(12) == w(16) == 0
        sums["draws"] = p
    elif tag == "MRL":
        tests["shader_id"] = w(4) == 32 and w(16) == 0xCEC1AA61
        tests["textures"] = w(20) == 28 and w(20)+w(12)*76 == w(24)
        tests["materials"] = w(24)+w(8)*60 <= n
        tests["texture_type"] = all(w(28+76*i) == 0x241F5DEB for i in range(w(12)))
        tests["texture_or_zero"] = all(w(i) in (0,0x241F5DEB) for i in range(28,w(24),76))
        sums["zero_type"] = sum(w(i) == 0 for i in range(28,w(24),76))
        end = w(24)+w(8)*60
        tests["parameter_offsets"] = all(
            end <= w(i+52) < n and w(i+52)%4 == 0 and
            ((w(i+48) == w(i+56) == 0) or
             (w(i+48) > 0 and w(i+56)%4 == 0 and end <= w(i+56) and w(i+56)+w(i+48) <= n))
            for i in range(w(24),end,60))
        sums["texture_entries"] = w(12)
        sums["material_entries"] = w(8)
    elif tag == "TEX":
        levels,x,y = w(8)&63,(w(8)>>6)&8191,w(8)>>19
        faces = d[12]
        tests["dimensions"] = x > 0 and y > 0 and levels > 0 and h(4)&0xFFF == 0xA5
        tests["power_of_two"] = (x & (x-1)) == (y & (y-1)) == 0
        if faces == 1:
            offsets = [w(16+4*i) for i in range(levels)]
            tests["single_offsets"] = bool(offsets and offsets[0] == 0 and
                all(a < b for a,b in zip(offsets,offsets[1:])) and 16+levels*4+offsets[-1] < n)
        if faces == 6:
            offsets = [w(124+i*4) for i in range(6*levels)]
            tests["cube_offsets"] = offsets[0] == 0 and all(a < b for a,b in zip(offsets,offsets[1:])) and 124+levels*24+offsets[-1]<n
            tests["cube_stride"] = all(offsets[i]-offsets[i-levels] == offsets[levels] for i in range(levels,len(offsets)))
        tests["faces"] = faces in (1,6)
        tests["kind"] = (w(4)>>28,faces) in ((2,1),(6,6))
        sums["six_face"] = int(faces == 6)
    elif tag == "LMT":
        slots = h(6)
        pointers = [w(8+4*i) for i in range(slots) if w(8+4*i)]
        tests["directory"] = h(4) == 67 and all(8+4*slots <= p <= n-56 for p in pointers)
        tests["event_roots"] = all(not w(p+52) or w(p+52)+4*72 <= n for p in pointers)
        tests["aligned"] = all(p%16 == 0 for p in pointers)
        layout = tracks = events = ticks = True
        groups = total_tracks = 0
        for p in pointers:
            base, count, positions, root = w(p),w(p+4),w(p+8),w(p+52)
            key = base+36*count
            if not p+56 <= base <= key <= root <= n-288:
                layout = False
                continue
            total_tracks += count
            for at in range(base,key,36):
                length,pos,basis = w(at+8),w(at+12),w(at+32)
                tracks &= (pos == length == 0 or (length > 0 and key <= pos <= root-length))
                tracks &= (basis == 0 or key <= basis <= root-32)
            end = root+288
            for at in range(root,root+288,72):
                amount,start = w(at+64),w(at+68)
                if start != end or not amount or start+amount*8 > n:
                    events = False
                    break
                groups += 1
                end = start+amount*8
                ticks &= sum(w(offset) for offset in range(start+4,end,8)) == positions
        tests.update(layout=layout,tracks=layout and tracks,events=layout and events,ticks=layout and events and ticks)
        sums.update(slots=slots,filled=len(pointers),tracks=total_tracks,groups=groups,
                    flag24=sum(bool(w(p+48)&0x1000000) for p in pointers),
                    flag25=sum(bool(w(p+48)&0x2000000) for p in pointers))
    elif tag == "EFL":
        tests["version"] = w(4) == 0x30111104
        tests["payload"] = w(8)+48 == n and w(44) <= w(8)
        tests["rows"] = 16*h(16) <= w(8)
        tests["alignment"] = n%16 == w(44)%16 == 0 and h(18) <= h(16)
        sums["declared_rows"] = h(16)
    elif tag == "lyt":
        tests["sections"] = w(4) == 0x70C and 48 <= w(36) <= w(36)+8*w(12) <= w(40) < n
        if tests["sections"]:
            tests["names"] = all(w(w(36)+8*i+4) < n for i in range(w(12)))
        pos = w(40)
        lengths = (108,56,40,124,48,136)
        seen = Counter()
        while pos+4 <= n and w(pos) < len(lengths):
            code = w(pos)
            step = lengths[code]
            if pos+step > n or w(pos+12) >= n or (code == 3 and w(pos+20) >= n):
                break
            seen[code] += 1
            pos += step
        tests["node_end"] = pos+4 <= w(44) <= n and w(pos) == 255
        tests["node_directory"] = all(w(at) == seen[t] for at,t in ((8,2),(20,0),(24,5),(28,3),(32,4)))
        tests["count_1"] = w(16) == seen[1]
        tests["index_space"] = w(44)+4*seen[2] == n
        sums.update({f"nodes_{t}":seen[t] for t in range(6)})
        sums["textures"] = w(12)
    elif tag == "lmd":
        count = w(8)
        tests["header"] = w(4) == 0x1010B and w(20) == 36
        tests["directory"] = w(20)+8*count == w(24) and w(24)+16*w(12) == w(28)
        base = w(28)+12*count
        tests["text_range"] = 36 <= w(28) <= base <= w(32) <= n
        if tests["text_range"]:
            tests["descriptors"] = all(base <= p <= p+length*2 <= w(32) and length <= cap
                for p,length,cap in struct.iter_unpack("<3I",d[w(28):base]))
        correct = w(28)+12*w(16)
        tests["string_range"] = 36 <= w(28) <= correct <= w(32) <= n
        if tests["string_range"]:
            tests["strings"] = all(
                pos%2 == 0 and correct <= pos <= pos+2*length <= pos+2*cap <= w(32) and
                pos+length*2+2 <= w(32) and h(pos+length*2) == 0
                for pos,length,cap in struct.iter_unpack("<3I",d[w(28):correct]))
        sums.update(strings=w(16),index_rows=count,unequal_counts=int(count != w(16)))
    elif tag == "lfd":
        nrows = w(8)
        base = w(28)
        tests["directory"] = w(4) == 3 and base == 40 and base+20*nrows == w(32) <= n
        if tests["directory"]:
            tests["sorted"] = all(w(p) < w(p+20) for p in range(base,base+(nrows-1)*20,20))
            tests["nondecreasing"] = all(w(p) <= w(p+20) for p in range(base,base+(nrows-1)*20,20))
            sums["duplicate_keys"] = nrows-len({w(p) for p in range(base,w(32),20)})
        sums["glyphs"] = nrows
    elif tag == "EMC":
        tests["header"] = w(4) == 0x20120804 and n >= 384
        valid = True
        for i in range(23):
            count,base = w(16+16*i),w(20+16*i)
            sums[f"group_{i:02}"] = count
            valid &= (384 <= base and base+16*count <= n and
                      all(384 <= w(p+4) < n and w(p+4)%4 == 0 for p in range(base,base+16*count,16)))
        tests["pointers"] = valid
    elif tag == "emd":
        tests["tune_slot"] = n >= 192 and w(188) == 0
        tests["version"] = w(4) == 1
        try:
            sums["area_positions"] = valid_areas(d)
            tests["areas"] = True
        except (ValueError,struct.error):
            tests["areas"] = False
    elif tag == "SBC-FF":
        tests["version"] = w(4) == 0x77CF8DF8
        markers = d.count(b"BVHC")
        tests["tree_count"] = w(12) in (0,2) and markers == (1 if w(12) == 2 else 1+h(16))
        tests["tree_tag"] = markers == d.count(b"BVHC"+struct.pack("<I",0x77B17B24))
        sums["mode_zero"] = int(w(12) == 0)
        parts,extra,links,faces,vertices = h(16),h(18),w(20),w(24),w(28)
        tests["minimum"] = 72*(parts+1)+links*10+faces*32+vertices*16+extra*32 <= n
        if tests["minimum"]:
            tests["part_ranges"] = all(w(p+k)+w(p+k+4) <= total
                for p in range(72,72+72*parts,72) for k,total in ((44,links),(52,faces),(60,vertices)))
        sums.update(parts=parts,links=links,faces=faces,vertices=vertices)
    elif tag == "CCL":
        tests["extent"] = 16+w(12) == n and w(8)*64 == w(12)
    elif tag == "MADP":
        tests["payload"] = w(4) == 5 and w(44)+w(32) == n
        tests["range"] = w(20) <= w(24) <= w(12)
        tests["range_plus_one"] = w(20) <= w(24) <= w(12)+1
    elif tag == "v005":
        tests["groups"] = all(0xA0 <= w(i) < n and w(i)%4 == 0 for i in (40,44,48))
        tests["extent"] = 0xC8 <= n <= 0x2800 and n%4 == 0
    elif tag == "MFX":
        count = w(12)
        tests["tag"] = w(8) == 0xCEC1AA61 and w(4) == 0x00640034
        tests["sections"] = 40+4*count <= w(24) <= w(32) <= w(28) <= w(36) < n
        tests["first"] = w(40) == 0 and w(44) == 40+4*count
        tests["directory"] = all(not w(i) or 40+4*count <= w(i) < w(24)
                                 for i in range(40,40+4*count,4))
        sums["slots"] = count
    elif tag == "SREQ":
        tests["rows"] = w(4) == 8 and 16+92*w(8) == w(12) <= n
        sums["requests"] = w(8)
    elif tag == "STRQ":
        tests["blocks"] = w(4) == 34 and w(16) == 24 and w(20) == 24+36*w(8) and w(20)+100*w(12) <= n
        tests["labels"] = all(w(20)+100*w(12) <= w(i) < n for i in range(24,w(20),36))
        sums.update(first_rows=w(8),second_rows=w(12))
    elif tag == "SNDB":
        tests["blocks"] = w(4) == 11 and 20+w(8)*12 <= n
        if tests["blocks"]:
            tests["group_starts"] = all(w(p+4) <= w(12) for p in range(20,20+12*w(8),12))
            tests["slices"] = all(w(p+4)+w(p+8) <= w(12) for p in range(20,20+12*w(8),12))
        sums["groups"] = w(8)
    elif tag == "CTC":
        tests["size"] = w(4) == 22 and 60+72*w(16)+96*w(20) == n
        sums.update(first_rows=w(16),second_rows=w(20))
    elif tag == "MEF":
        tests["rows"] = d[4] == 9 and n == 12+w(8)*72
        sums["items"] = w(8)
    elif tag == "lanl":
        tests["directory"] = w(4) == 5 and 12+w(8)*4 <= n
        tests["links"] = all(not w(i) or 12+w(8)*4 <= w(i) <= n-32 for i in range(12,12+w(8)*4,4))
        sums["slots"] = w(8)
    elif tag == "SCD":
        tests["directory"] = w(4) == 19 and all((not w(i) and not w(i+16)) or
            (w(i)>0 and 40 <= w(i+16) < n) for i in range(8,24,4))
    elif tag == "etd":
        tests["version"] = w(4) == 1
    elif tag == "CFL":
        tests["extent"] = h(4) == 1 and w(8) == 20 and 12+28*h(6) == n
    elif tag == "REV":
        tests["extent"] = h(4) == 2 and w(8) == 36 and 12+44*h(6) == n
    elif tag == "EAN":
        tests["header"] = w(4) == 0x20100924 and 16+w(8) == n and 32*w(12) <= w(8)
        ends = [w(i) for i in range(16,16+32*w(12),32)]+[w(8)]
        tests["records"] = ends[0] == w(12)*32 and all(b-a == 24*h(20+32*i)
            for i,(a,b) in enumerate(zip(ends,ends[1:])))
        tests["offsets"] = all(w(12)*32 <= w(i) < n-16 for i in range(16,16+32*w(12),32))
    elif tag == "EVT":
        tests["extent"] = d[4] == 1 and 8+44*h(6) == n
    elif tag == "IPL":
        tests["extent"] = w(4) == 0x2003 and 36+w(8) == n
        tests["sections"] = w(12) == 0 and w(20) == w(24) and w(20)+w(32) == w(8)
        valid = True
        for i in (12,24):
            pos,rows,size = 36+w(i),w(i+4),w(i+8)
            cursor = 8*rows
            for j in range(pos,pos+8*rows,8):
                valid &= cursor == w(j)
                cursor += 4*w(j+4)+4
                valid &= cursor <= size and w(pos+cursor-4) == 255
            valid &= cursor == size
        tests["lists"] = valid
    elif tag == "IPS":
        tests["extent"] = w(4) == 0x2003 and 52+w(12) == n and w(16) == 0
        tests["sections"] = w(24) == w(28) and w(28)+w(36) == w(40) and w(40)+w(48) == w(12)
        valid = True
        for i,stride in ((16,36),(28,0),(40,20)):
            pos,rows,size = 52+w(i),w(8),w(i+8)
            cursor = rows*8
            for j in range(pos,pos+8*rows,8):
                valid &= cursor == w(j)
                if stride:
                    cursor += stride*w(j+4)
                else:
                    start = pos+cursor
                    cursor += 8*w(j+4)
                    for k in range(start,pos+cursor,8):
                        valid &= cursor == w(k)
                        cursor += 28*w(k+4)
            valid &= cursor == size
        tests["lists"] = valid
    elif tag == "LCM":
        tests["directory"] = h(4) == 4 and h(6) == 256 and all(w(i) == 0 or 1032 <= w(i) <= n-156
                                                               for i in range(8,1032,4))
    elif tag == "SIS":
        tests["header"] = w(4) == 6 and n >= 60 and n%4 == 0
    elif tag == "SAI":
        tests["extent"] = w(4) == 7 and w(12) == 20 and 12+26*w(8) == n
    elif tag == "SDL":
        tests["header"] = h(4) == 21 and w(8) == 0xE2316427 and 24+24*h(6) <= w(20) < n
    elif tag == "SES":
        base = 16+8*w(8)
        tests["directory"] = w(4) == 0x20120623 and base <= n
        cursor = base
        for j in range(16,base,8):
            tests["directory"] &= cursor == w(j+4)
            cursor += 88+16*d[cursor+5]
        tests["extent"] = cursor == n
    elif tag == "MSS":
        entries = w(8)&0xFFFFFF
        end = 1040+entries*8
        tests["directory"] = w(4) == 0x20120123 and end <= n and all(
            h(i) == 65535 or h(i) < entries for i in range(16,1040,2))
        tests["tokens"] = end <= n and all(end <= w(j+4) < n-3 and w(j) == w(w(j+4))
                                           for j in range(1040,end,8))
        tests["strict"] = end <= n and all(w(j) < w(j+8) for j in range(1040,end-8,8))
        tests["ordered"] = end <= n and all(w(j) <= w(j+8) for j in range(1040,end-8,8))
        sums["repeated_tokens"] = entries-len({w(j) for j in range(1040,end,8)})
    elif tag == "SDST":
        tests["groups"] = w(4) == 7 and w(8) == w(12) and all(16+w(8)*8 <= w(i) <= n-16 and
            w(i)+16+w(w(i))*8 <= n for i in range(20,16+8*w(8),8))
    elif tag in ("sksg","skst"):
        width = 12 if tag == "sksg" else 40
        end = 16+width*w(8)
        tests["directory"] = w(4) == 1 and w(12) == 16 and end <= n
        tests["offsets"] = all(end <= w(j) < n and d.find(b"\0",w(j)) >= 0
                               for j in range(24 if width == 12 else 16,end,width))
    elif tag == "skmt":
        count,columns = w(8),w(12)
        end = 20+columns*20
        tests["directory"] = w(4) == 1 and w(16) == 20 and end <= n
        tests["columns"] = sum(w(j) for j in range(20,end,20)) == count and all(
            (w(j) == 0 and p == 0) or (w(j) and end <= p and p+4*w(j) <= n and
                (i not in (4,16) or all(not w(k) or end <= w(k) < n for k in range(p,p+4*w(j),4))))
            for j in range(20,end,20) for i in (4,8,12,16) for p in [w(j+i)])
    elif tag == "XFS":
        tests["header"] = h(4) == 15 and w(20)+24 <= n
    elif tag == "SCST":
        start = 16+8*w(8)
        links = [w(i) for i in range(start,start+4*w(12),4)]
        tests["directory"] = w(4) == 17 and bool(links) and links[0] == start+4*w(12) and all(
            a < b <= n for a,b in zip(links,links[1:]+[n]))
    elif tag == "GRW":
        tests["header"] = h(4) == 0xD44 and 16 <= w(12) < n
    elif tag == "PGRS":
        tests["header"] = w(4) == 0x0305000A and w(8) == 0 and w(12) == 1
    elif tag == "PTX":
        tests["version"] = h(4) == 2
    elif tag == "count-8":
        tests["header"] = w(0) == 8
    return tests,sums


def survey(titles,reg):
    api = title_reader()
    game = api.Game(titles,reg)
    pins = [line.split("\t") for line in (HERE/"inputs.tsv").read_text(encoding="utf8").splitlines()[1:]]
    counts, totals, tests, passed = Counter(), Counter(), Counter(), Counter()

    def report(tag,criteria,amounts):
        for test,status in criteria.items():
            tests[tag,test] += 1
            passed[tag,test] += bool(status)
        totals.update({(tag,name):value for name,value in amounts.items()})

    def measure(data,kind,container):
        tag = mark(data,kind)
        counts[container,tag] += 1
        report(tag,*measures(tag,data))

    for layer,fs in (("base",game.base),("update",game.update)):
        size = fs.path.stat().st_size
        require([reg,layer,str(size),file_hash(fs.path)] in pins, "Title does not match the research snapshot")
        with fs.path.open("rb") as f:
            for name,(offset,n) in sorted(fs.entries.items(),key=lambda item:item[1][0]):
                if layer == "base" and name in game.update.entries:
                    continue
                require(offset >= 0 and n >= 0 and offset+n <= size,"Title range")
                ext = Path(name).suffix.lower()
                f.seek(offset)
                if ext in (".ini",".moflex"):
                    counts[ext,"unclassified"] += 1
                    continue
                require(n <= MAX,"Unexpected file size")
                raw = f.read(n)
                require(len(raw) == n, "Short read")
                if ext != ".arc":
                    measure(raw,None,ext)
                    continue
                counts[".arc","ARC"] += 1
                end = 12+80*half(raw,6)
                for i,(label,kind,flag,start,gap,data) in enumerate(archive(raw)):
                    measure(data,kind,f"{kind:08X}")
                    report("ARC",{"placement": start%32 == 0 and gap < 32 if i == 0 else gap == 0,
                                  "size_flags": flag in (32,160)},
                           {"high_flag":int(flag == 160)})
                    if label.lower().endswith(b"g00"):
                        report("G00",{"collision":mark(data,kind) == "SBC-FF"},{})
                    if label.lower().endswith(b"-g00"):
                        report("G00",{"dash_collision":mark(data,kind) == "SBC-FF"},{})
                    end = start+word(raw,12+80*i+68)
                report("ARC",{"end":end == n,"reserved":word(raw,8) == 0},{"members":half(raw,6)})
    return {
        "catalog": [[reg,*key,val] for key,val in sorted(counts.items())],
        "checks": [[reg,*key,passed[key],val] for key,val in sorted(tests.items())],
        "totals": [[reg,*key,val] for key,val in sorted(totals.items())]
    }


HEADERS = {"catalog":"region container signature files",
           "checks":"region signature test passed checked",
           "totals":"region signature measure total"}


def render(surveys):
    for name,header in HEADERS.items():
        rows = [header.split(),*(r for s in surveys for r in s[name])]
        yield name, "".join("\t".join(map(str,row))+"\n" for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--titles",required=True,type=Path,help="Read-only title directory")
    parser.add_argument("--json",action="store_true",help="Print aggregate rows instead of comparing the tables")
    args = parser.parse_args()
    results = [survey(args.titles,region) for region in REGIONS]
    if args.json:
        print(json.dumps(results,separators=(",",":")))
        return
    for name,actual in render(results):
        require((HERE/(name+".tsv")).read_text(encoding="utf8") == actual, "Survey mismatch in "+name)
    print("All three regional populations, checks and totals reproduced.")


if __name__ == "__main__":
    main()
