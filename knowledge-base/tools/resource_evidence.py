"""Validate resource tables and collect independent start proposals by class and method."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import zlib

from native_index import ROOT, records, require
import resource_types as rt
import resource_streams as streams
import resource_helpers as helpers

HERE = rt.HERE
REGIONS = ("jpn","usa","eur")
METHODS = ("initializer","factory","type_getter","suffix_getter","delete","slot_3c","read")
WEST = {"rGUI","rGUIMessage","rGUIFont","rGUIIconInfo"}


def tuples(file,region):
    return [tuple(r.values()) for r in records(HERE/file) if r["region"] == region]


def proposals(images=None,full=False):
    """Group by recovered class and slot. Do not use the JPN function index or its matches."""
    registered = defaultdict(dict)
    shared = {v["operation"]:tuple(v[k] for k in REGIONS) for v in records(HERE/"helpers.tsv")}
    for i,reg in enumerate(REGIONS):
        rows = [r for r in records(HERE/"dispatch.tsv") if r["region"] == reg]
        if images is not None:
            rows2,counts = rt.survey(reg,images[reg])
            require(rows2 == rows,"The stock dispatch walk differs for "+reg)
            rows = rows2
            common,tests = helpers.survey(reg,images[reg])
            require(common == {k:triple[i] for k,triple in shared.items()},"Resource helper drift")
            require(tuples("helper-runs.tsv",reg) == [(reg,k,str(v)) for k,v in sorted(tests.items())],
                    "Resource helper experiments differ")
            families = [("dispatch",counts)]
            if full:
                readings,releases,stats = streams.survey(reg,images[reg])
                families.append(("streams",stats))
                for key,result in (("streams.tsv",readings),("release.tsv",releases)):
                    require(tuples(key,reg) == [tuple(map(str,r)) for r in result],"Probe differs at "+key)
            require([row for row in tuples("runs.tsv",reg) if full or row[1] == "dispatch"] ==
                    [(reg,family,k,str(v)) for family,d in families for k,v in sorted(d.items())],
                    "Class execution totals differ")
        keys = set()
        for row in rows:
            key,name = row["type_id"],row["class_name"]
            require(key == f"{(~zlib.crc32(name.encode('ascii')))&0x7FFFFFFF:08X}"
                    and name not in registered[reg] and key not in keys,"Conflicting resource type")
            keys.add(key)
            registered[reg][name] = row
        require({int(v["type_id"],16) for v in rows if v["population"] == "member"} == set(rt.kinds(reg)),
                "Missing member type")
    names = set(registered["jpn"])
    require(all(set(registered[r]) == names | WEST for r in ("usa","eur")) and not WEST & names,
            "Regional resource class set differs")
    offers = {}
    for fields in shared.values():
        triple = tuple(int(v,16) for v in fields)
        require(triple[0] not in offers,"Repeated helper")
        offers[triple[0]] = (triple,"resource")
    for name in sorted(names):
        rows = [registered[reg][name] for reg in REGIONS]
        for col in ("type_id","suffix","size","first_stream","population"):
            require(len({row[col] for row in rows}) == 1,f"Revisit class layout {name} {col}")
        for k in METHODS:
            addresses = [r[k] for r in rows]
            if any(addresses):
                require(all(addresses),"Incomplete regional dispatch")
                triple = tuple(int(v,16) for v in addresses)
                require(offers.setdefault(triple[0],(triple,"resource"))[0] == triple,
                        "One entry has multiple dispatch matches")
    require(all(len({group[i] for group,_ in offers.values()}) == len(offers) for i in (1,2)),
            "A shared method needs separate review")
    return offers


def check():
    proposed = proposals()
    studies = {r["id"]:r for r in records(ROOT/"research/file-types/findings.tsv")}
    classes = {(v["region"],v["class_name"]):v for v in records(HERE/"dispatch.tsv")}
    addresses = {(reg,n,k):r[k] for (reg,n),r in classes.items() for k in METHODS if r[k]}
    for r in records(HERE/"roles.tsv"):
        ident = r["region"],r["class_name"],r["method"]
        finding = studies[r["record"]]
        require(addresses.pop(ident,None) == r["address"] == finding[ident[0]] and
                finding["kind"] == "entry" and finding["grade"] == "A","Resource method link drift")
    require(not addresses,"Missing method link")
    require({int(r["jpn"],16) for r in studies.values() if r["kind"] == "entry" and r["jpn"]}
            == set(proposed),"Unlinked resource helper or dispatch")
    for v in studies.values():
        if v["jpn"] and v["kind"] == "entry":
            require(tuple(int(v[k],16) for k in REGIONS) == proposed[int(v["jpn"],16)][0],
                    "Resource entry mismatch")
    checks = {(r["region"],r["signature"],r["test"]) for r in records(HERE/"checks.tsv")}
    fields = {k for k,r in studies.items() if r["kind"] == "field"}
    layouts = set()
    for row in records(HERE/"native.tsv"):
        k = row["record"]
        require(k in fields,"Unlinked native field")
        fields.remove(k)
        v = studies[k]
        require([v[c] for c in ("object","offset","type","claim")] ==
                [row[c] for c in ("layout","offset","storage","rule")],"Incorrect native field")
        layouts.add(row["layout"])
        if row["extent"]:
            require(int(row["offset"][1:],16)+int(row["bytes"]) <= int(row["extent"]),"Field extent")
        if row["mask"]:
            require(0 < int(row["mask"],16) < (1<<(8*int(row["bytes"]))),"Outside field mask")
        require(all(ref in studies for ref in row["access"].split(";")),"Unknown field context")
        if row["test"] != "replay":
            require(all((reg,row["signature"],row["test"]) in checks for reg in REGIONS),"Unknown check")
    require(not fields,"Native field missing")
    releases = [(v["region"],v["class_name"]) for v in records(HERE/"release.tsv")]
    require(Counter(releases) == Counter(k for k,v in classes.items() if v["slot_3c"]),"Reset coverage")
    return {"class_rows":len(classes),"layouts":len(layouts),"triple_proposals":len(proposed),
            "checks":len(checks),"findings":len(studies)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,help="Also reproduce every CPU probe against the three game programs")
    a = p.parse_args()
    stats = check()
    if a.config:
        from verify_ports import images
        require(proposals(images(a.config),full=True) == proposals(),"Recovery changed")
        stats["replayed"] = True
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
