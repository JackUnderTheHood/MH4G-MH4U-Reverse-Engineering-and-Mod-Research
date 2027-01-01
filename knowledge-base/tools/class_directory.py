"""Validate class bindings and compare independently recovered startup and factory evidence."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import re
import zlib

from native_index import ROOT, address, require, records
from entry_match import BASE, REGIONS, RODATA, TEXT_END

STARTS = ROOT / "objects/startup-slots.tsv"
CLASSES = ROOT / "objects/type-descriptors.tsv"
SLOTS = "region slot_index slot reader target mode registrations".split()
COLUMNS = (
    "region slot_index ordinal class_name type_id parent size flags selector initializer call registrar "
    "instructions descriptor parent_descriptor type_table return_table factory outcome "
    "heap_selector request first_pc first_offset first_bytes"
).split()
ADDRESSES = set(("slot reader target initializer call registrar descriptor parent_descriptor type_table "
                 "return_table factory heap_selector request first_pc").split())
OUTSIDE = {"jpn": (940,676,951,45), "usa": (954,690,993,50), "eur": (954,690,993,50)}
SIZE_CHANGES = {"aDemo","nSwkbd::GUI::GridKeySet","sGameControl","sLoadSub","sMhLayout",
                "sMhMain","sNetControl","sQuest","sUserData"}


def render(col, data):
    out = io.StringIO()
    writer = csv.DictWriter(out, col, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    return out.getvalue().encode()


def fields(keys, row):
    return {k:address(row[k]) if k in ADDRESSES and row[k] != "" else str(row[k]) for k in keys}


def translate(region, reader, registrar, selector, slots, counts, rows):
    """Keep the derived identities and offsets. Never export raw namestring bytes or instruction traces."""
    starts = [fields(SLOTS, dict(region=region, slot_index=i, slot=pc, reader=reader, target=tag&~1,
                                  mode="Thumb" if tag&1 else "ARM", registrations=count))
              for i, ((pc,tag),count) in enumerate(zip(slots,counts,strict=True))]
    classes = [fields(COLUMNS, dict(r, region=region, slot_index=r["index"],
                                    registrar=registrar, heap_selector=selector)) for r in rows]
    return starts,classes


def reproduce(images):
    import class_runtime
    slots, definitions = [], []
    for reg in REGIONS:
        result = class_runtime.survey(reg, images[reg])
        s, d = translate(reg, *result)
        slots.extend(s)
        definitions.extend(d)
    return slots,definitions


def number(value, low, high):
    require(value.isascii() and value.isdigit() and value==str(int(value)) and low <= int(value) <= high,
            "Class record integer outside the measured bounds")
    return int(value)


def pc(value, low, end, stride=4):
    p = int(value,16)
    require(low <= p < end and not p%stride and address(p)==value,"Class address or alignment")
    return p


def unique(rows, keys):
    for k in keys:
        require(len({r[k] for r in rows}) == len(rows), f"Repeated class binding for {k}")


def check_region(region, slots, classes):
    s_count, used, count, empty = OUTSIDE[region]
    i = REGIONS.index(region)
    low,high = RODATA[i]
    end = TEXT_END[i]
    require(len(slots)==s_count and len(classes)==count and
            sum(r["registrations"]!="0" for r in slots)==used and
            sum(r["outcome"]=="null" for r in classes)==empty, f"Type population {region}")
    unique(slots, ("slot","target"))
    unique(classes, ("class_name", "type_id", "call", "descriptor", "type_table", "factory"))
    names = {r["class_name"]:r for r in classes}
    require(len({r["reader"] for r in slots})==1 and
            all(len({r[k] for r in classes})==1 for k in ("return_table","registrar","heap_selector")),
            "Conflicting startup helpers")
    index = 0
    for n, slot in enumerate(slots):
        require(slot["slot_index"]==str(n) and slot["slot"]==address(high-4*(s_count-n)) and
                slot["mode"]==("ARM" if n<s_count-3 else "Thumb"),"Changed relative slot or mode")
        pc(slot["reader"],BASE,end,2)
        start = pc(slot["target"],BASE,end,4 if slot["mode"]=="ARM" else 2)
        amount = number(slot["registrations"],0,15)
        group = classes[index:index+amount]
        index += amount
        if not group:
            continue
        require(len(group)==amount and slot["mode"]=="ARM" and len({r["instructions"] for r in group})==1,
                "Truncated class initializer")
        prev = start-4
        for j,r in enumerate(group):
            require(r["slot_index"]==str(n) and r["initializer"]==slot["target"] and r["ordinal"]==str(j),
                    "Class outside its initialization group")
            prev = pc(r["call"],prev+4,end)
            pc(r["registrar"],BASE,end)
            pc(r["heap_selector"],BASE,end)
            pc(r["factory"],BASE,end)
            number(r["instructions"],1,100000)
            name = r["class_name"]
            require(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_:]{0,126}",name) and
                    r["type_id"] == f"{(~zlib.crc32(name.encode('ascii')))&0x7fffffff:08X}",
                    "Invalid type label or key")
            size = number(r["size"],1,0xfffff)
            number(r["flags"],0,3)
            require(r["selector"]=="0","Revisit the initial pool selection")
            pc(r["descriptor"], (high+4095)&~4095, 0x01400000-31)
            pc(r["parent_descriptor"], (high+4095)&~4095, 0x01400000-31)
            pc(r["type_table"],low,high-11)
            pc(r["return_table"],low,high)
            require(r["return_table"]!=r["type_table"],"Registration did not specialize the table")
            if name == "MtObject":
                require(not r["parent"] and r["outcome"]=="base" and
                        r["parent_descriptor"] not in {v["descriptor"] for v in classes},
                        "Unexpected fallback root")
            else:
                require(r["parent"] in names and names[r["parent"]]["descriptor"]==r["parent_descriptor"]
                        and r["outcome"] in ("tagged","null"),"Class parent or method mismatch")
            if r["outcome"] == "null":
                require(not any(r[k] for k in ("request","first_pc","first_offset","first_bytes")),
                        "A null implementation cannot prove a write")
            else:
                pc(r["request"],BASE,end)
                pc(r["first_pc"],BASE,end)
                width = number(r["first_bytes"],1,4)
                require(width in (1,2,4), "Unexpected first write width")
                number(r["first_offset"],0,size-width)
    require(index==len(classes) and "MtObject" in names, "Missing startup rows or root")
    order = sorted(int(r["descriptor"],16) for r in classes)
    require(all(b-a>=32 for a,b in zip(order,order[1:])), "Descriptor cells overlap")
    for name in names:
        seen = set()
        while name:
            require(name not in seen, "Type parent cycle")
            seen.add(name)
            name = names[name]["parent"]
    return names


def compare(slots, rows):
    """Freeze each region first. Neither existing pairs nor a reference name can select a hit."""
    for data, keys in ((slots,SLOTS), (rows,COLUMNS)):
        require(all(list(r)==keys and all(isinstance(v,str) for v in r.values()) for r in data),
                "Unexpected class columns")
        require([r["region"] for r in data] == [g for g in REGIONS for r in data if r["region"]==g],
                "Unknown or unordered class region")
    names = []
    groups = {}
    for reg in REGIONS:
        here = [r for r in rows if r["region"]==reg]
        names.append(check_region(reg, [r for r in slots if r["region"]==reg], here))
        for r in here:
            groups.setdefault((reg,r["initializer"]),[]).append(r["class_name"])
    jp,us,eu = names
    require(set(us)==set(eu) and set(jp)-set(us)=={"sSaveConvert"} and len(set(us)-set(jp))==43,
            "Unexpected regional types")
    common = set(us) & set(jp)
    require({k for k in common if jp[k]["size"]!=us[k]["size"]} == SIZE_CHANGES,
            "Revisit registered sizes")
    shared = ("type_id","flags","selector","parent","ordinal","outcome","first_offset","first_bytes")
    for k in us:
        require(all(us[k][f]==eu[k][f] for f in (*shared, "size","slot_index","instructions")),
                "Western class records disagree")
        if k in jp:
            require(all(jp[k][f]==us[k][f] for f in shared) and
                    groups["jpn",jp[k]["initializer"]]==groups["usa",us[k]["initializer"]],
                    "Class sibling set, method or parent changed")
    reverse = {}
    for k in set(jp) | set(us):
        code = (jp.get(k) or us[k])["type_id"]
        require(code not in reverse, "Overlapping type IDs")
        reverse[code] = k
    for row in records(ROOT / "formats/dispatch.tsv"):
        peer = names[REGIONS.index(row["region"])][row["class_name"]]
        require(all(row[k] == peer[{"registration":"call","parent":"parent_descriptor"}.get(k,k)]
                    for k in ("type_id","initializer","registration","descriptor","parent",
                              "size","type_table","factory")), "Resource registration changed")
    offers = {}
    def bind(keys, reason):
        require(keys[0] not in offers or offers[keys[0]]==(keys,reason),
                "Ambiguous initialization or factory binding")
        offers[keys[0]] = keys,reason

    bind(tuple(int(next(r for r in slots if r["region"]==g)["reader"],16) for g in REGIONS),
         "startup")
    for name in sorted(common):
        for field in ("initializer","factory"):
            bind(tuple(int(t[name][field],16) for t in names),field)
    for side in range(3):
        require(len({v[0][side] for v in offers.values()})==len(offers),"Repeated type counterpart")
    return offers


def proposals(images=None):
    if images is None:
        slots, rows = list(records(STARTS)), list(records(CLASSES))
    else:
        slots, rows = reproduce(images)
        require(render(SLOTS,slots)==STARTS.read_bytes() and render(COLUMNS,rows)==CLASSES.read_bytes(),
                "Replayed startup and factory evidence differs")
    return compare(slots,rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, help="Replay the three private stock programs")
    args = p.parse_args()
    images = None
    if args.config:
        from verify_ports import images as read_images
        images = read_images(args.config)
    offered = proposals(images)
    print(json.dumps(dict(replayed=bool(images), roles=Counter(v[1] for v in offered.values()),
                          slots=sum(1 for _ in records(STARTS)), types=sum(1 for _ in records(CLASSES))),
                     sort_keys=True))


if __name__ == "__main__":
    main()
