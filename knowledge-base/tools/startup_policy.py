"""Check v1.2.8 selection, switch state and fault containment in cold ARM instances."""

from __future__ import annotations

import argparse
from collections import Counter
import gc
import hashlib
import json
from pathlib import Path
import struct

from linked_model import profiles
from native_index import ROOT, require, records
from startup_model import (Startup, BASE, FRAMEWORK, REGIONS, VISIBLE, PATCH, MAIN,
                           SLOTS, u32, number, word, catalog)
from verify_ports import images

NORMAL = [0,1,1,1,1,0,1]
UNAVAILABLE = [0xffffffff]*7
STATUS = "MH4GMods-startup.txt"
SETTINGS = "MH4GMods-switches.bin"
LEGACY = "MH4GMods-v1.1.4-switches.bin"


def digest(data):
    return hashlib.sha256(json.dumps(data,separators=(",",":"),sort_keys=True).encode()).hexdigest()


def snapshot(m):
    """Collect switches at entry to the menu loop, before the routine shuts down."""
    base = m.local["_ZN15FeatureSettings12_GLOBAL__N_1L7entriesE"]
    available = enabled = refused = 0
    for i in range(26):
        p = m.word(base+4*i)
        bit = 1<<i
        if i==21:
            available |= bit
            if m.word(m.local["transmogEnabled"],1):
                enabled |= bit
            else:
                refused |= bit
        if p:
            require(i not in (7,13,21) and p in m.labels and m.entries[p],"Invalid switch")
            label = m.string(m.labels[p])
            available |= bit
            if b"[ON]" in label:
                enabled |= bit
            if b"refused" in label or (b"[ON]" not in label and b"[OFF]" not in label):
                refused |= bit

    def flag(key,width=1):
        return m.word(m.local[key],width)

    def status(key,width=1):
        return flag("_ZN10Startup126L"+word(key),width)

    m.state = dict(available=available,enabled=enabled,refused=refused,
                   blocked=status("blocked",4),first=status("firstBad",4),
                   route=status("route"),start=status("start"),box=status("appearance"),
                   guild=flag("_ZZL16InstallGuildListvE8attached"),
                   terrain=flag(FRAMEWORK+"9FlattenedL9installedE",4),
                   valor=flag("_ZN7ValorEDL9installedE"),
                   damage=flag("_ZN12_GLOBAL__N_1L11startupGateE",4),
                   software=flag("_ZN12_GLOBAL__N_1L10softReasonE",4),
                   code=m.get(m.local["_ZN12_GLOBAL__N_1L8bootTextE"],4).decode("utf-16le"))
    require(bool(m.state["start"])==bool(m.word(m.start("ready")))==
            (m.local["StartModPump"] in m.callbacks),"Menu callback readiness")
    require(m.word(m.life)==4 and m.state["box"]==bool(enabled&(1<<21)),"Menu lifecycle")


def inventory(m,bank):
    """Validate every attempt, including callbacks later removed or refused."""
    require(m.constructors==m.expected,"Foreign or missing initializer")
    ptr = m.word(m.selected)
    r = m.region
    require(ptr and m.word(ptr,8)==number(r) and m.word(ptr+8)==m.extent and
            m.word(ptr+16)==16 and m.word(ptr+20)==m.syms[r+"_begin"] and
            m.word(ptr+24)==m.syms[r+"_end"] and m.word(ptr+28)==m.local[PATCH] and
            m.word(ptr+32)==m.local[MAIN],"Selected profile descriptor")
    lo,hi = m.syms["__regional_pool"],m.syms["__regional_end"]
    for items in (m.objects,[a for a,_,_ in m.destructors if a]):
        require(len(set(items))==len(items) and all(lo<=p<hi for p in items),"Regional objects")
    owners = {}
    for s,cb,obj,stage in m.tries:
        require(s in bank and (cb,stage)==(m.local[bank[s][0]],bank[s][1])
                and obj in m.objects,"Wrong owner or phase at "+hex(s))
        require(owners.setdefault(obj,s)==s,"Hook object reused across sites")
    require(len(m.enabled)-len(m.removed)==len(m.active)==len(m.installed)
            and len(m.active)<=SLOTS and len({v[2] for v in m.active.values()})==len(m.active),
            "Hook accounting")
    for s,(cb,obj,slot,stage) in m.active.items():
        require(m.installed[obj]==s and m.word(s)>>24==0xea and
                s+8+4*(m.word(s)&0xffffff)==0x01e80000+12*slot,"Wrong modeled slot")
    require(not m.handles,"Open status or preference files")


def new(pin,blob,stock,files=None):
    m = Startup(pin,blob,stock)
    m.observer = snapshot
    m.files = {k:bytearray(b) for k,b in (files if files is not None else {STATUS:b""}).items()}
    return m


def run(m,bank):
    require(m.before()==3 and m.constructors==m.expected,"Admission")
    require(m.after()==5 and m.menus==1,"Normal exit")
    inventory(m,bank)
    if STATUS in m.files:
        require(len(m.status_rows)==1 and b"1.2.8" in m.status_rows[0] and
                m.region.upper().encode() in m.status_rows[0],"Title-local startup record")
    return m.state


def repeat(m,phase):
    def history():
        return (list(m.tries),list(m.removed),list(m.constructors),list(m.destructors),
                list(m.paths),list(m.identities),dict(m.active),m.menus)
    was = history()
    require(m.before()==phase and m.after()==phase and history()==was,"Duplicate admission")


def happy(pin,blob,stock,bank):
    m = new(pin,blob,stock)
    require(m.after()==0 and not m.constructors and not m.identities,"Main before patch")
    state = run(m,bank)
    early = {s for s,(_,phase,*_) in bank.items() if phase=="patch"}
    require(len(early)==8 and m.cold==early and set(m.active)==set(bank) and
            len(m.tries)==len(m.enabled)==len(bank)==len(m.objects) and
            not m.removed and len(m.atlas)==133 and len(m.queries)==14,"Default inventory")
    require(state==dict(available=VISIBLE,enabled=VISIBLE,refused=0,blocked=0,first=0,
                        route=1,start=1,box=1,guild=1,terrain=1,valor=1,damage=0,
                        software=0,code="01"),"Default switch state "+str(state))
    require(m.poll()==(VISIBLE,VISIBLE,0,0) and m.valor()==NORMAL,"Published menu and style")
    require(set(m.files)=={STATUS} and not m.osd and not set(m.witnesses)&set(bank),
            "Unexpected settings or admission overlap")
    require(all(n==4 for p,n in m.reads),"Unexpected access width")
    repeat(m,5)
    return m


def flip(m,address):
    require(BASE<=address<=BASE+m.extent-4 and not address%4,"Invalid witness")
    m.put(address,u32(m.word(address)^1))


def admission(pin,blob,stock,bank,control):
    """Negative controls before selection and after the early callbacks."""
    counts = Counter()
    for case,value in ([("title",number(r)) for r in REGIONS if r!=pin["region"]]
                       +[("title",number(pin["region"])^(1<<44)),("title",0),("size",4),
                         ("size",-4096)]+[("word",p) for p in control.witnesses]):
        m = new(pin,blob,stock)
        if case=="word":
            flip(m,value)
        elif case=="size":
            m.extent += value
        else:
            m.title = value
        require(m.before()==2 and not m.word(m.selected) and not any((m.tries,m.objects,
                m.constructors,m.destructors,m.paths,m.menus)),"Unrecognized title admitted")
        repeat(m,2)
        counts["cold_"+case] += 1
    for case in ("title","size","word"):
        m = new(pin,blob,stock)
        require(m.before()==3 and m.cold==control.cold,"Drift control")
        before = list(m.tries),list(m.paths),list(m.destructors)
        if case=="word":
            flip(m,m.witnesses[-1])
        elif case=="size":
            m.extent -= 4096
        else:
            m.title = 0
        require(m.after()==2 and not m.menus and set(m.active)==control.cold and
                before==(m.tries,m.paths,m.destructors),"Second selection did not fail closed")
        repeat(m,2)
        counts["late_"+case] += 1
    return dict(counts)


def watched(pin,blob,stock,bank):
    # Only read the stock mapping here. Code is fetched from the linked image.
    direct = set()
    def trace(cpu,access,p,n,value,unused):
        direct.update(i&~3 for i in range(p,p+n))

    m = new(pin,blob,stock)
    m.cpu.hook_add(m.u.UC_HOOK_MEM_READ,trace,begin=BASE,end=BASE+len(stock)-1)
    run(m,bank)
    require(set(m.active)==set(bank) and set(m.witnesses)<=direct,"Incomplete guard census")
    sdk = {p for p,n in m.reads if BASE<=p<=BASE+len(stock)-4}
    require(len(m.reads)==len(sdk)+1 and not sdk.intersection(m.witnesses),
            "Unexpected SDK read outside the initialized image")
    both = sdk|direct
    require(set(bank)<=both and all(not p%4 for p in both),"Unobserved site")
    return {p:("fingerprint" if p in m.witnesses else
               "both" if p in sdk and p in direct else "read32" if p in sdk else "direct")
            for p in sorted(both)}


def service_cases(pin,blob,stock,bank,control):
    result = {}
    for mode,(code,path) in {
        "retry":("01",0),"services":("35",0),"deny":("38",0),"free":("36",0),
        "static":("56",0),"read":("01",39),"atlas":("01",60),"unaligned":("01",61),
        "range":("01",62),"gap":("01",63),"flush":("01",64)
    }.items():
        m = new(pin,blob,stock)
        m.memory = mode
        s = run(m,bank)
        require((s["code"],s["software"])==(code,path) and m.retries==
                (len(m.queries) if mode in ("retry","services") else 0),"Page decision "+mode)
        missing = set(bank)-set(m.active)
        upper = {p for p,row in bank.items() if row[0]=="unified_upper_entry"}
        expect = control.cold if code!="01" else upper if path else set()
        require(missing==expect and s["enabled"]==VISIBLE^(int(code!="01")<<22) and
                m.osd==(["3Run","4Stop"] if path else []),"Display fallback "+mode)
        result[mode] = [code,path,len(m.cold),len(m.active)]
    return result


def details(m,bank):
    # Successful registrations and active callbacks differ after partial failure.
    state = m.state.copy()
    state["choice"] = m.valor()
    if state["start"]:
        require(m.poll()==(state["available"],state["enabled"],state["refused"],0),
                "Published and observed switches disagree")
    require(len(m.tries)==len(m.enabled)+sum(s==m.refuse for s,_,_,_ in m.tries),
            "Enable attempts do not reconcile")
    return dict(state=state,cold=len(m.cold),tries=len(m.tries),successful=len(m.enabled),
                disabled=list(m.removed),absent=sorted(set(bank)-set(m.active)),
                retry=sum(s==m.refuse for s,_,_,_ in m.tries),
                order=digest([[p,k] for p,_,_,k in m.tries]))


def challenge(pin,blob,stock,bank,kind,site):
    m = new(pin,blob,stock)
    if kind=="sdk":
        m.refuse = site
    else:
        require(kind=="word" and BASE<=site<=BASE+len(stock)-4 and site%4==0,"Bad test site")
        m.put(site,u32(m.word(site)^1))
    run(m,bank)
    report = details(m,bank)
    if kind=="sdk":
        require(report["retry"] and site not in m.active,"SDK rejection not exercised")
    return report


def matrix(pin,blob,stock,bank,watch,sites=None,progress=None):
    """One cold instance per low-bit change or site-specific SDK refusal."""
    for kind,domain in (("sdk",bank),("word",watch)):
        for i,p in enumerate(sorted(domain)):
            if sites is not None and p not in sites:
                continue
            if kind=="word" and watch[p]=="fingerprint":
                continue
            try:
                result = challenge(pin,blob,stock,bank,kind,p)
            except Exception as e:
                raise ValueError(f"{pin['region']} {pin['platform']} {kind} {p:#010x}") from e
            if i%16==0:
                gc.collect()
            if progress is not None:
                progress(kind,i,p,result)
            yield kind,p,result
