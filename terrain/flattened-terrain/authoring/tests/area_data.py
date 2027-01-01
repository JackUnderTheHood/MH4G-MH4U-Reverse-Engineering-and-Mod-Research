"""Independent readers for the private terrain sets. No installed paths."""
from functools import lru_cache
from pathlib import Path
from struct import pack, unpack_from
from zipfile import ZipFile

import numpy as np

import level_items as items
import placement_audit as pa
from level_items import IPS, SDL, selected
from seaway_data import TITLE, LAYER, SIS, SCD, data, model, primary, sbc_geometry
from verify_fields import MOD, SBC
from verify_patch import check, layout, romfs, sha, u, vec

# The sealed field-check-v0101 programs import EXPORT as their baseline.
EXPORT = Path("exports/Areas-v0.10.1")
CURRENT = Path("exports/Areas-v0.10.3")
REPORT = Path("reports/v0103")
STAGES = {15:(1,2,3,4,5,6,7,8,9),2:(1,3,4,5,6,7,8,9),4:(3,9),17:(2,3,4,5,10),18:(2,3,4,5,7,10)}
CODES = tuple(s*100+n for s,rooms in STAGES.items() for n in rooms)
# The repair survey still measures the 30 rooms in STAGES.
MOUNT = {5:(3,5)}
EXTENDED = {**STAGES, **MOUNT}
V0110 = Path("exports/Areas-v0.11.0")
V0110_REPORT = Path("reports/v0110")
V0111 = Path("exports/Areas-v0.11.1")
V0111_REPORT = Path("reports/v0111")
FLOWS = (1705,1805,1807)
# Only these timber and foliage streams have new triangle indices.
RIDGE_DRAWS = {17:205,20:90,35:48,36:96,37:40,38:8,39:64,41:32,42:24,43:24,44:16,45:24}
SAI = 0x2a8800ee
JUMPS = (201,206,409,1501)
items.SETS.update(m02d=87,m05d=65,m15d=84,m17d=102,m18d=102,m17d_q60141=102)


def name(s,n=0):
    return f"m{s:02}"+(f"a{n:02}" if n else "")


def region_path(root, region):
    folder,=root.glob(region+"-Areas-*.zip")
    return folder.with_suffix("")


@lru_cache(2)
def packet(root,region):
    folder=region_path(root,region)
    with ZipFile(folder.with_suffix(".zip")) as z:
        arcs={Path(n).stem:z.read(n) for n in z.namelist()}
        check(len(arcs)==len(z.infolist()),"Repeated asset")
    return arcs, data(folder/"manifest.json"),data(folder/"placements.json")


@lru_cache(3)
def stock(region):
    game=romfs.Game(romfs.DEFAULT,region.lower())
    prefix="data/" if region=="JPN" else "loc/data/"
    files=pa.original(region)
    for s,areas in EXTENDED.items():
        for n in (0,*areas,*((7,) if s==17 else ())):
            key=name(s,n)
            path=prefix+key+".arc"
            check(path not in game.update.entries,"Unexpected room update")
            files[key]=game.base.get(path)
    return files


def read(arcs,s,n):
    code=name(s,n)+"d"
    stage=arcs[name(s)]
    shared=selected(stage,{SIS,SBC,IPS})
    visual=selected(arcs[name(s,n)],{MOD,SCD})
    return {**{kind:shared[code+"-a-"+kind] for kind in LAYER},
            "info":shared[code+"-info"],"sites":shared[name(s)+"d"],"model":visual[code],
            "camera":visual.get(code+"-cam"),"sand":selected(stage,{SAI}).get(code+"-info")}


def emd(d):
    """Read every stage independently, even when the same physical list is shared."""
    check(d[:8]==b"emd\0\x01\0\0\0","EMD header")
    def walk(p,size):
        if p:
            for i in range(p,len(d),size):
                if d[i]==255:
                    return
                yield i
            raise ValueError("Missing EMD terminator")
    for header in walk(u(d,0x48),8):
        for area in walk(u(d,header+4),16):
            for idx in range(d[area+1]):
                pos=u(d,area+4)+12*idx
                check(pos+12<=len(d),"EMD pointer")
                yield (d[header],d[area],idx),(header,area,pos)


def as_row(member,raw,n,j,at):
    return pa.Row(n,"EMD",int(member[-3:]),j,member,at,vec(raw,at))


def xyz(value):
    return pack("<fff",*value)


def actors(d,tag,member,rooms):
    if tag=="em_data":
        for (stage,n,k),(h,a,off) in emd(d):
            if n in rooms.get(stage,()):
                yield stage,as_row(member,d,n,k,off)
    else:
        stage=d[u(d,0)+0x24]
        if stage in rooms:
            for r in pa.quest(member,d,stage,rooms[stage]):
                yield stage,r


def members(files):
    for idx,tag in enumerate(pa.TAGS):
        groups=selected(files[tag],{pa.EMD if idx==2 else pa.QUEST})
        check(len(groups)==(207,301,110)[idx],"Encounter inventory")
        for member,d in groups.items():
            yield idx,tag,member,d
