"""Read-only comparison of registration, grid access and collision queries in three updates."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

BASE = 0x100000
import os
INPUTS = {
    "JPN": (Path(os.environ.get("MH4T_JPN_CODE", "__missing_jpn_update__")), "eb2b6b9c4bc10d2c9ea5b00d05e87a6a5bbad4768298b17c6d24e8f50f6283d5"),
    "USA": (Path(os.environ.get("MH4T_USA_CODE", "__missing_usa_update__")), "a6d5278c851b6a6695d28626ecb1b031cbaf59e7f92d0656ba0b5b509ecdfe3f"),
    "EUR": (Path(os.environ.get("MH4T_EUR_CODE", "__missing_eur_update__")), "4ffd2ebb8c7d212a8a33cd222ccc85e8e337db9ee1ea1467189899e485017722"),
}
# Label, literal load, subtraction, suffix add, call, mask and handle store.
SITES = [
    ("g00",       0x0b4, 0x0c4, 0x0f0, 0x178, 0x001, 0x188, 0x458),
    ("w00",       0x27c, 0x284, 0x28c, 0x300, 0x002, 0x314, 0x554),
    ("g00-shell", 0x4b4, 0x4c4, 0x4f0, 0x584, 0x010, 0x590, 0x45c),
    ("w00-shell", 0x758, 0x768, 0x794, 0x82c, 0x020, 0x838, 0x558),
    ("cam",       0x984, 0x998, 0x9c4, 0xa58, 0x100, 0xa68, 0x460),
]
# The first column is the inclusive JPN start. The next is the exclusive JPN end.
# The other two columns pin the start of the same ARM span in the western builds.
QUERY_SPANS = {
    "set_query":      (0x1975E8,0x197600,0x198250,0x198250),
    "height_10":      (0x2B3610,0x2B3754,0x2BAD04,0x2BAD24),
    "height_01":      (0x2B3B94,0x2B3CFC,0x2BB288,0x2BB2A8),
    "height_entry":   (0x17697C,0x176A30,0x1775E4,0x1775E4),
    "height_context": (0x191948,0x1919A4,0x1925B0,0x1925B0),
    "height_run":     (0x1800F0,0x180210,0x180D58,0x180D58),
    "dispatch":       (0x187CE4,0x188168,0x18894C,0x18894C),
    "filter_a":       (0x18D0DC,0x18D198,0x18DD44,0x18DD44),
    "filter_b":       (0x17DE48,0x17DEF0,0x17EAB0,0x17EAB0),
    "filter_c":       (0x182D50,0x182E24,0x1839B8,0x1839B8),
    "indexed_filter": (0x18D308,0x18D3A0,0x18DF70,0x18DF70),
    "request_02":     (0x2B3010,0x2B3088,0x2BA704,0x2BA724),
    "request_20":     (0x339F88,0x339FB8,0x33FDF8,0x33FE1C),
    "request_30":     (0x78F244,0x78F288,0x7A5A34,0x7A5A6C),
    "request_100":    (0xBEC580,0xBEC628,0xC065E8,0xC06638),
    "segment_a":      (0x2B1FD0,0x2B2168,0x2B96C4,0x2B96E4),
    "segment_b":      (0x2B21F0,0x2B239C,0x2B98E4,0x2B9904),
    "segment_entry":  (0x1768A4,0x17696C,0x17750C,0x17750C),
    "segment_run":    (0x17FA10,0x17FD28,0x180678,0x180678),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def addr(n):
    return f"0x{n:08X}"


def inspect(region, file):
    data = file.read_bytes()
    code_hash = sha256(data).hexdigest()
    require(code_hash == INPUTS[region][1], "Unrecognized update image for "+region)

    def u(p):
        require(BASE <= p <= BASE+len(data)-4 and p%4 == 0, "ARM word range")
        return struct.unpack_from("<I",data,p-BASE)[0]

    def bl(p):
        op = u(p)
        require(op>>24 == 0xeb, "Expected ARM BL at "+addr(p))
        return p+8+4*((op&0xffffff)-(0x1000000 if op&0x800000 else 0))

    def literal(p):
        op = u(p)
        require(op&0xffff0000 == 0xe59f0000, "Expected positive PC-relative load")
        return u(p+8+(op&4095))

    def locations(needle):
        result, off = [], 0
        while True:
            off = data.find(needle,off)
            if off<0:
                return result
            if off%4 == 0:
                result.append(BASE+off)
            off+=1

    def signature(p, length):
        # Preserve all internal relative branches. For external immediate
        # branches omit the relocation while keeping condition and type.
        d = bytearray()
        count = 0
        for a in range(p,p+length,4):
            op = u(a)
            if (op>>24)&15 in (10,11):
                target = a+8+4*((op&0xffffff)-(0x1000000 if op&0x800000 else 0))
                if not p<=target<p+length:
                    op &= 0xff000000
                    count+=1
            d += struct.pack("<I",op)
        return dict(address=addr(p), size=length, external_branches=count, normalized_sha256=sha256(d).hexdigest())

    prefix, = locations(rb"m%02da%02dd\collision\m%02da%02dd-a"+b"\0")
    pool, = locations(struct.pack("<I",prefix))
    stage = pool-0xb08
    require(u(stage)==0xe92d4ff0 and u(stage+0xaf8)==0xe8bd8ff0,"stage boundaries")
    wrapper = bl(stage+0x178)
    register = bl(wrapper+0x18)
    sites = {}
    for name, load, sub, add, call, mask, store, slot in SITES:
        require(literal(stage+load)==prefix and u(stage+sub) in (0xe240303c,0xe241303c), "stage prefix")
        require(u(stage+add)&0xffffff00==0xe2832000,"add suffix")
        suffix = prefix-0x3c+(u(stage+add)&255)
        require(data[suffix-BASE:].startswith(("%s%s-"+name+"\0").encode()), "wrong suffix "+name)
        pos = stage+call
        require(bl(pos)==wrapper, "wrapper target")
        if mask==1:
            require(u(pos-32)==0xe3a01001 and u(pos-28)==0xe1a02001, "mask copy")
        else:
            inst=u(pos-(12 if mask in (16,32) else 8))
            require(inst&0xfffff000==0xe3a02000, "expected immediate mask")
            r=2*((inst>>8)&15)
            require(((inst&255)<<(32-r) | (inst&255)>>r)&0xffffffff==mask,"registration mask")
        require(u(stage+store)&0xfff00fff==0xe5800000+slot, "handle offset")
        sites[name]=dict(call=addr(pos), suffix=addr(suffix), mask=hex(mask), handle_offset=hex(slot))
    require(u(register+0x380)==0xe59d0014 and u(register+0x384)==0xe5860010,"registration record mask store")
    get_mask=bl(stage+0xaa0)
    set_mask=bl(stage+0xab0)
    require(set_mask==get_mask+0x2c and u(get_mask+0x1c)==0x15900010 and u(set_mask+0x1c)==0x15802010,"mask access")
    require(bl(stage+0x5c0)==set_mask and bl(stage+0x868)==set_mask,"reuse paths")
    require(u(stage+0x5ac)==0xe3a02011 and u(stage+0x854)==0xe3a02022 and
            u(stage+0xaa4)==0xe3802c01,"fallback masks")
    grid_const, grid_key=locations(b"grco")
    cell_ref, reader_ref=locations(struct.pack("<I",grid_key))
    reader=reader_ref-0x310
    build=grid_const-0x1c4
    cell=cell_ref-0xcf0
    position=build+0xec0
    ids=bl(cell+0x34)
    require(literal(reader+0x20)==grid_key and literal(build+0x3c)==0x6f637267,"grid identity")
    require(ids==build+0x2924 and u(ids+0x28)==0xe1d000b0,"halfword lookup")
    blocks=dict(stage=signature(stage,0xafc), wrapper=signature(wrapper,0x24),
                registration_through_store=signature(register,0x388), mask_access=signature(get_mask,0x50),
                grid_reader=signature(reader,0x310), grid_build=signature(build,0x1c0),
                xz_position=signature(position,0xc4), cell=signature(cell,0x60), pool=signature(ids,0x44))

    # Cross-check the explicit call and data pointers obscured by normalization.
    q={name:span[{"JPN":0,"USA":2,"EUR":3}[region]] for name,span in QUERY_SPANS.items()}
    queries={key:signature(q[key],span[1]-span[0]) for key,span in QUERY_SPANS.items()}
    def at(p):
        hits=[q[key]+p-a for key,(a,b,_,_) in QUERY_SPANS.items() if a<=p<b]
        require(len(hits)==1,"unmapped query site "+addr(p))
        return hits[0]

    edges={}
    for p,dest in [(0x2b36e4,"set_query"),(0x2b3c7c,"set_query"),(0x2b3028,"set_query"),
                   (0x2b36f8,"height_entry"),(0x2b3c90,"height_entry"),
                   (0x176a04,"height_context"),(0x176a24,"height_run"),
                   (0x339fb0,"segment_a"),(0x78f280,"segment_a"),(0xbec624,"segment_b"),
                   (0x2b2094,"set_query"),(0x2b22b8,"set_query"),
                   (0x2b20b0,"segment_entry"),(0x2b22e0,"segment_entry"),(0x176960,"segment_run")]:
        require(bl(at(p))==q[dest],"query call "+addr(at(p)))
        edges[addr(at(p))]=dest
    # PC-relative loads use several destination registers here.
    def loaded(p):
        op=u(at(p))
        require(op&0xffff0000==0xe59f0000,"literal opcode at "+addr(p))
        return u(at(p)+8+(op&4095))

    require(u(loaded(0x176a08)+4)==q["dispatch"] and u(loaded(0x176a08)+8)==0,"height dispatch")
    require(u(loaded(0x176938))==q["dispatch"] and u(loaded(0x176938)+4)==0,"segment dispatch")
    for load,offset,target in [(0x187de4,0x5c,"filter_a"), (0x187e94,0x64,"filter_b"),
                               (0x187ee0,0x64,"filter_b"), (0x187fb8,0x6c,"filter_c"),
                               (0x188010,0x6c,"filter_c")]:
        slot=loaded(load)+offset
        require(u(slot)==q[target] and u(slot+4)==0,"dispatch table "+target)
    for p in (0x18d134,0x17deb0,0x182db8,0x18d36c):
        loc=at(p)
        require(u(loc)&0xfff00fff==0xe5900010 and u(loc+4)&0xfff0fff0==0xe1100000 and
                u(loc+8)>>24==0x0a and u(loc+12)&0xfff00fff==0xe5900014 and
                u(loc+16)&0xfff0fff0==0xe1100000,"paired filter "+addr(loc))
    for p,op in [(0x1975ec,0xe5801004),(0x1975f4,0xe5a03008),(0x1975f8,0xe5802004),
                 (0x2b36cc,0xe3a01010),(0x2b3c50,0xe3a01001),(0x2b3018,0xe3a01002),
                 (0x339f90,0xe3a02020),(0x339f98,0xe88d000f),(0x78f260,0xe3a0c030),
                 (0x78f268,0xe88d1012),(0xbec594,0xe28d2008),(0xbec5dc,0xe3a01c01),
                 (0xbec600,0xe8820103),(0x2b2110,0xe5911088),(0x2b2118,0xe5904010)]:
        require(u(at(p))==op,"query data flow "+addr(at(p)))
    manager=literal(stage+0x16c)
    require(all(loaded(p)==manager for p in (0x339fa0,0x78f278,0xbec61c,0x2b2104)), "manager identity")
    return dict(code_sha256=code_hash,stage_pattern=addr(prefix),mask_store=addr(register+0x384),
                get_mask=addr(get_mask),set_mask=addr(set_mask),sites=sites,blocks=blocks,
                manager_literal=addr(manager),queries=queries,query_calls=edges)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for region,(filename,_) in INPUTS.items():
        parser.add_argument("--"+region.lower(),type=Path,default=filename)
    args=parser.parse_args()
    evidence={key:inspect(key,getattr(args,key.lower())) for key in INPUTS}
    for group in ("blocks","queries"):
        for name in evidence["JPN"][group]:
            require(len({row[group][name]["normalized_sha256"] for row in evidence.values()})==1, "block drift "+name)
    print(json.dumps(dict(scope="Static comparison of pinned ARM code spans only. No execution or actor identification.",
                          image_base=addr(BASE),profiles=evidence),indent=2))
