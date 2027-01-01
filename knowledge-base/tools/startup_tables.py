"""Stable join from each 1.2.8 pilot to both platform runs and their startup controls."""
from __future__ import annotations

from collections import Counter
from itertools import groupby
import hashlib
import json
import re

from native_index import ROOT, records, require
from startup_model import REGIONS, VISIBLE, catalog
from startup_policy import NORMAL, UNAVAILABLE, digest

DATA = ROOT/"regional"
HOOKS = DATA/"release-hooks.tsv"
CASES = DATA/"startup-cases.tsv"
EFFECTS = DATA/"startup-effects.tsv"
PINS = DATA/"packages-128.tsv"
HOOK = "id owner component phase unit history jpn usa eur jpn_slot usa_slot eur_slot".split()
CASE = "region test address via hook effect".split()
FLAGS = "available enabled refused blocked first route start box guild terrain valor damage software code".split()
EFFECT = ("effect region cold tries successful attempts_at_site removed absent "+ " ".join(FLAGS)+
          " choice order_sha256 result_sha256").split()
ADDED = {"EditPollHook5":"AF272","KeyPadHook6":"AF288","HanPanelHook6":"AF289","FittingHook":"AF200"}
EXPECTED = {"jpn":(276,1781,2041),"usa":(273,1817,2074),"eur":(273,1817,2074)}


def code(n):
    return f"0x{n:08X}"


def hook_rows(order):
    """Keep the older profiles intact. Link them only at the same callback and site."""
    prior = {r["owner"]:r for r in records(DATA/"hook-map.tsv")}
    slots = {}
    out = {}
    for reg in REGIONS:
        bank = catalog(reg)
        require(len(order[reg])==len(bank) and set(order[reg])==set(bank),"Bad default hook order")
        slots[reg] = {s:n for n,s in enumerate(order[reg])}
        for pc,(name,phase,mod,unit) in bank.items():
            props = dict(id="v128-"+hashlib.sha256(name.encode()).hexdigest()[:14],
                         owner=name,component=mod,phase=phase,unit=unit,
                         history=prior[name]["id"] if name in prior else "")
            row = out.setdefault(name,props.copy())
            require(all(row[k]==v for k,v in props.items()),"Mixed callback "+name)
            if name in prior:
                old = prior[name]
                require(old[reg]==code(pc) and old["component"]==mod and old["phase"]==phase,
                        "Different historical site "+name)
            row[reg] = code(pc)
            row[reg+"_slot"] = str(slots[reg][pc])
    require(len(out)==281 and len({x["id"] for x in out.values()})==281 and
            set(out)-set(prior)==set(ADDED) and not set(prior)-set(out),"Lost release callbacks")
    return [{k:r.get(k,"") for k in HOOK} for _,r in sorted(out.items())]


def compact(slots):
    """Ordered runs of zero-based successful default registrations, not live fault slots."""
    blocks = []
    for _,items in groupby(enumerate(slots),key=lambda p:p[1]-p[0]):
        seq = [n for _,n in items]
        blocks.append(str(seq[0]) if len(seq)==1 else f"{seq[0]}-{seq[-1]}")
    return ",".join(blocks)


def expand(value):
    if not value:
        return []
    parts = [list(map(int,x.split("-"))) for x in value.split(",")]
    require(all(len(p) in (1,2) and 0<=p[0]<=p[-1]<341 for p in parts),"Bad slot list")
    values = [x for p in parts for x in range(p[0],p[-1]+1)]
    require(len(values)==len(set(values)) and compact(values)==value,"Repeated or noncanonical slot")
    return values


def effect(reg,report,slots):
    s = report["state"]
    require(s["choice"]==(NORMAL if s["valor"] else UNAVAILABLE),"Style state")
    require(not s["enabled"]&~s["available"] and not s["available"]&~VISIBLE,"Invalid menu bits")
    absent = report["absent"]
    removed = report["disabled"]
    require(absent==sorted(set(absent)) and set(removed)<=set(absent) and
            len(removed)==len(set(removed)) and report["tries"]==report["successful"]+report["retry"] and
            report["successful"]-len(removed)==len(slots)-len(absent),"Registration balance")
    key = digest(report)
    row = dict(effect=reg+"-"+key[:16],region=reg,cold=report["cold"],tries=report["tries"],
               successful=report["successful"],attempts_at_site=report["retry"],
               removed=compact([slots[p] for p in removed]),absent=compact(sorted(slots[p] for p in absent)),
               choice="default" if s["valor"] else "unavailable",order_sha256=report["order"],result_sha256=key)
    for f in FLAGS:
        row[f] = code(s[f]) if f in FLAGS[:5] else s[f]
    return {k:str(row[k]) for k in EFFECT}


def restore(row,order):
    s = {k:(row[k] if k=="code" else int(row[k],0)) for k in FLAGS}
    s["choice"] = NORMAL if row["choice"]=="default" else UNAVAILABLE
    return dict(state=s,cold=int(row["cold"]),tries=int(row["tries"]),successful=int(row["successful"]),
                disabled=[order[i] for i in expand(row["removed"])],
                absent=sorted(order[i] for i in expand(row["absent"])),
                retry=int(row["attempts_at_site"]),order=row["order_sha256"])


def case(reg,kind,p,via,hook,row):
    return dict(region=reg,test=kind,address=code(p),via=via,hook=hook,effect=row["effect"])


def verify(hooks=None,cases=None,effects=None):
    """Check the portable receipts without a CPU package or private images."""
    hooks = list(records(HOOKS)) if hooks is None else hooks
    cases = list(records(CASES)) if cases is None else cases
    effects = list(records(EFFECTS)) if effects is None else effects
    order = {}
    for reg in REGIONS:
        active = sorted((int(r[reg+"_slot"]),int(r[reg],16)) for r in hooks if r[reg])
        order[reg] = [p for _,p in active]
    require(hook_rows(order)==hooks,"Release catalog or default startup order")
    table = {r["effect"]:r for r in effects}
    require(len(effects)==len(table) and {r["effect"] for r in cases}==set(table),"Unreferenced result")
    require(all(r["region"] in REGIONS and r["test"] in ("sdk","word") for r in cases),"Unknown matrix")
    result = {}
    for reg in REGIONS:
        slots = {p:j for j,p in enumerate(order[reg])}
        names = {int(r[reg],16):r["id"] for r in hooks if r[reg]}
        items = {}
        for key,row in table.items():
            if row["region"]==reg:
                report = restore(row,order[reg])
                require(re.fullmatch("[a-f0-9]{64}",report["order"]) and
                        effect(reg,report,slots)==row,"Result mismatch "+key)
                items[key] = report
        tests = {}
        counts = Counter()
        for r in cases:
            if r["region"]!=reg:
                continue
            kind,p = r["test"],int(r["address"],16)
            value = items[r["effect"]]
            require(p%4==0 and r["address"]==code(p) and (kind,p) not in tests and
                    r["hook"]==names.get(p,"") and (p not in slots or p in value["absent"]),
                    "Unexercised or duplicate site "+reg+" "+r["address"])
            if kind=="sdk":
                require(value["retry"]>0 and p in slots and r["via"]=="enable","Bad refusal")
            else:
                require(value["retry"]==0 and r["via"] in {"read32","direct","both"},"Bad word")
            tests[kind,p] = r
            counts[kind] += 1
        require(set(slots)<={p for kind,p in tests if kind=="word"} and
                (counts["sdk"],counts["word"]+16,len(tests))==EXPECTED[reg],"Short matrix "+reg)
        result[reg] = order[reg],tests,items
    check_receipt(hooks,cases,effects)
    return result


def check_receipt(hooks,cases,effects):
    receipt = json.loads((DATA/"startup.json").read_text(encoding="utf8"))
    require(receipt["sha256"]=={p.name:digest(rows) for p,rows in
            ((HOOKS,hooks),(CASES,cases),(EFFECTS,effects))},"Portable startup records changed")
    active = receipt["profiles"]
    pins = {row["region"]+"-"+row["platform"]:row for row in records(PINS)}
    require(len(active)==len(pins)==6 and set(active)==set(pins),"Release coverage")
    for name,pin in pins.items():
        row = active[name]
        reg = pin["region"]
        count,_,total = EXPECTED[reg]
        require(row["elf"]==pin["linked_elf"] and row["region"]==reg and row["platform"]==pin["platform"]
                and row["hooks"]==count and row["full"] and row["cases"]==dict(sdk=count,word=total-count)
                and row["controls"]==dict(cold_size=2,cold_title=4,cold_word=16,
                                         late_size=1,late_title=1,late_word=1)
                and row["constructors"]==(15 if reg=="jpn" else 13)
                and row["registered_destructors"]==(122 if reg=="jpn" else 119),"Profile "+name)
        for k,value in {"services":"35","free":"36","deny":"38","static":"56",
                        "read":39,"atlas":60,"unaligned":61,"range":62,"gap":63,"flush":64}.items():
            expected = [value,0,0,count-8] if isinstance(value,str) else ["01",value,7,count-1]
            require(row["memory"][k]==expected,"Memory decision "+name+" "+k)
        require(len(row["memory"])==11 and row["memory"]["retry"]==["01",0,8,count],"Retry decision")
    return active
