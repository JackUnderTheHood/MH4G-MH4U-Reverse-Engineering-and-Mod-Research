"""Accessors, system construction and observed starts outside the Japanese listing.

Tally the extra starts separately. Preserve multiple accessors for a class and
multiple references to an accessor. Neither implies one-to-one correspondence.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import class_directory as directory
from native_index import ROOT, address, require, records
from entry_match import BASE, REGIONS, RODATA, TEXT_END, U32

METHODS = ROOT / "objects/type-accessors.tsv"
SYSTEMS = ROOT / "objects/system-creation.tsv"
SPOTS = ROOT / "objects/system-writes.tsv"
PEERS = ROOT / "regional/type-peers.tsv"
METHOD_KEYS = "region class_name descriptor getter cell observed".split()
SYSTEM_KEYS = (
    "region class_name factory status last refused steps vtable getter branch constructor "
    "stores touched globals second_steps second_stores second_touched second_globals "
    "repeat cell1 writer1 cell2 writer2"
).split()
SPOT_KEYS = "region class_name phase offset pc begin width value".split()
PEER_KEYS = (
    "method class_name group_size jpn usa eur support dc_table dc_line dc_mode dc_eur_line"
).split()
HEX = set("descriptor getter cell factory last vtable branch constructor cell1 writer1 cell2 writer2 pc".split())
TAILS = {"sEventDemo","sGameControl","sLoadSub","sNetControl","sQuest","sSoundControl","sStage",
         "sLtHID","sSoftwareKeyboard","sVibration"}
FILES = ((SYSTEMS,SYSTEM_KEYS),(SPOTS,SPOT_KEYS),(METHODS,METHOD_KEYS),(PEERS,PEER_KEYS))


def strings(row, headers):
    return {k: "" if row.get(k) is None else address(row[k]) if k in HEX else str(row[k])
            for k in headers}


def actual_cells(systems):
    """Only object tables recovered at the end of a real execution path qualify."""
    verified = {}
    for tag, data in (("resource",records(ROOT / "formats/dispatch.tsv")), ("system",systems)):
        for r in data:
            if not r["vtable"]:
                continue
            k = r["region"],r["class_name"],r.get("type_getter",r.get("getter")),address(int(r["vtable"],16)+20)
            require(k not in verified,"Conflicting final class tables")
            verified[k] = tag
    return verified


def accessors(region, image, descriptors, verified):
    """Find code via pointer cells first. Follow only argument-independent ARM returns."""
    from replay_native import Replay, STACK, RETURN, ARENA
    m = Replay(image,region)
    i = REGIONS.index(region)
    end = TEXT_END[i]
    by_pc = defaultdict(list)
    word = lambda p: U32.unpack_from(image,p-BASE)[0]
    for cell in range(*RODATA[i],4):
        p = word(cell)
        if BASE <= p <= end-8 and not p%4:
            by_pc[p].append(cell)
    found = []
    # A bounded two-instruction run is sufficient. No allocation, stack access or host service.
    writes = []
    m.uc.hook_add(m.lib.UC_HOOK_MEM_WRITE,lambda *args:writes.append(args[2]))
    for pc,cells in sorted(by_pc.items()):
        if word(pc+4)!=0xe12fff1e or (word(pc)&0xfffff000)!=0xe59f0000:
            continue
        label = pc+8+(word(pc)&4095)
        if label>end-4 or label%4:
            continue
        target = word(label)
        if target not in descriptors:
            continue
        name = descriptors[target]
        uc, a = m.uc, m.a
        for x in (0, ARENA+0x120, 0xfffffff0):
            m.trace.clear()
            uc.reg_write(a.UC_ARM_REG_CPSR,0x13)
            uc.reg_write(a.UC_ARM_REG_SP,STACK)
            uc.reg_write(a.UC_ARM_REG_LR,RETURN)
            for j,reg in enumerate(m.regs):
                uc.reg_write(reg,x if j==0 else 0x7770+j)
            uc.emu_start(pc,RETURN,count=4)
            require(m.trace==[pc,pc+4] and not (m.halted or writes or m.events) and
                    uc.reg_read(a.UC_ARM_REG_PC)==RETURN and uc.reg_read(a.UC_ARM_REG_SP)==STACK and
                    uc.reg_read(m.regs[0])==target and
                    all(uc.reg_read(m.regs[j])==0x7770+j for j in range(1,13)),
                    "Unexpected type accessor behavior")
        for cell in cells:
            k = region,name,address(pc),address(cell)
            found.append(strings(dict(region=region,class_name=name,descriptor=target,
                                      getter=pc,cell=cell,observed=verified.get(k,"pointer")),METHOD_KEYS))
    return found


def check_methods(classes, methods, systems):
    by_label = {(r["region"],r["class_name"]):r for r in classes}
    seen, counters, cells = {}, Counter(), set()
    verified = actual_cells(systems)
    for r in methods:
        reg = r["region"]
        i = REGIONS.index(reg)
        pc = directory.pc(r["getter"],BASE,TEXT_END[i]-7)
        cell = directory.pc(r["cell"],*RODATA[i])
        name = r["class_name"]
        require(r["descriptor"]==by_label[reg,name]["descriptor"] and (reg,cell) not in cells,
                "Missing descriptor or duplicate read-only pointer")
        cells.add((reg,cell))
        require(seen.setdefault((reg,pc),name)==name, "One accessor returned two types")
        observed = verified.pop((reg,name,r["getter"],r["cell"]),"pointer")
        require(observed==r["observed"], "Cell observation is not supported by a constructed table")
        counters[reg] += 1
    require(not verified and counters==dict(jpn=1053,usa=1094,eur=1094) and
            Counter(g for g,p in seen)==dict(jpn=950,usa=991,eur=991), "Incomplete type accessor census")
    for g in REGIONS:
        counts = Counter(k for (reg,p),k in seen.items() if reg==g)
        require({k:n for k,n in counts.items() if n>1}=={"aDemo":3,"aGameSys":7,"cArea":2},
                "Revisit nonunique descriptor returns")
    return seen


def outside(native, classes, methods):
    """Group only by verified registration identities. Refuse collisions with existing exact starts."""
    known = {g:{r[g] for r in native if r[g]} for g in REGIONS}
    by_site = defaultdict(list)
    for r in classes:
        for k in ("factory","initializer"):
            by_site[r["region"],k,r[k]].append(r["class_name"])
    for r in methods:
        by_site[r["region"],"getter",r["getter"]] = [r["class_name"]]
    shapes = defaultdict(list)
    used = set()
    for (g,k,pc),group in by_site.items():
        require((g,pc) not in used,"Overlapping type entry starts")
        used.add((g,pc))
        shapes[g,k,tuple(group)].append(pc)
    result = []
    for (g,k,pc),group in sorted(by_site.items()):
        if g!="jpn" or pc in known[g]:
            continue
        sets = [shapes[side,k,tuple(group)] for side in REGIONS]
        row = dict.fromkeys(PEER_KEYS,"")
        row.update(method=k,class_name=group[0],group_size=str(len(group)),jpn=pc)
        if any(len(items)>1 for items in sets):
            row["support"] = "multiple accessors"
        elif not all(sets):
            row["support"] = "no peer"
        else:
            row.update(usa=sets[1][0],eur=sets[2][0])
            require(all(row[side] not in known[side] for side in ("usa","eur")),
                    "Extra entry collides with a current regional assignment")
        result.append(row)
    return result


def peers(native, classes, methods, reference):
    proposals = outside(native,classes,methods)
    for r in proposals:
        if not r["usa"]:
            continue
        us = int(r["usa"],16)
        group,line,mode = reference.entries.get(us,("absent","",""))
        band = reference.interval(us)
        require(band and us+band[0]==int(r["eur"],16) and mode in ("","arm"),
                "Extra regional entry conflicts with the independent reference")
        r.update(dc_mode=mode,dc_table=group,dc_line=str(line),dc_eur_line=str(band[1]),
                 support="interval only" if not line else group+" and interval")
    return proposals


def check_peers(native, classes, methods, data):
    from function_table import DC_LINES
    expected = outside(native,classes,methods)
    require(len(data)==len(expected)==1254, "Unexpected number of extra Japanese entries")
    for r,guess in zip(data,expected,strict=True):
        if not guess["usa"]:
            require(r==guess,"An unresolved accessor has a forced pair")
            continue
        for col in ("method","class_name","group_size","jpn","usa","eur"):
            require(r[col]==guess[col],"Extra entry grouping changed")
        t = r["dc_table"]
        directory.number(r["dc_eur_line"],*DC_LINES["eur"])
        if t=="absent":
            require(r["support"]=="interval only" and not (r["dc_line"] or r["dc_mode"]),
                    "A missing reference became an independent entry")
        else:
            require(t in ("main","extra"), "Unknown US reference table")
            directory.number(r["dc_line"],*DC_LINES[t])
            require(t in ("main","extra") and r["dc_mode"]=="arm" and
                    r["support"]==t+" and interval", "Bad additional reference row")
    require(Counter(r["support"] for r in data)=={"main and interval":210,"extra and interval":1,
            "interval only":1030,"multiple accessors":12,"no peer":1},"Revisit additional entry coverage")
    for key in ("jpn","usa","eur"):
        values = [r[key] for r in data if r[key]]
        require(len(values)==len(set(values)),"Repeated extra counterpart")

def check_construction(classes, systems, marks):
    indexes = {}
    public = {}
    for r in classes:
        indexes[r["region"],r["class_name"]] = r
    for g in REGIONS:
        data = [r for r in systems if r["region"]==g]
        directory.unique(data,("class_name","factory"))
        status = Counter(r["status"] for r in data)
        jp = int(g=="jpn")
        require(status=={"returned":34+jp,"unmapped read":10,"CPU exception":9,"unmodeled service":10-jp},
                "Unexpected system test outcomes")
        require({r["class_name"] for r in data if r["constructor"]}==TAILS,
                "The direct constructor set changed")
        touched = defaultdict(set)
        for r in data:
            name = r["class_name"]
            pair = g,name
            k = indexes[pair]
            require(k["factory"]==r["factory"] and k["outcome"]=="tagged", "Wrong tagged call")
            while k["parent"] and k["class_name"]!="cSystem":
                k = indexes[g,k["parent"]]
            require(k["class_name"]=="cSystem", "Wrong system family")
            end = TEXT_END[REGIONS.index(g)]
            directory.pc(r["last"],BASE,end,2)
            directory.number(r["steps"],1,160000)
            directory.number(r["refused"],1,160000)
            if r["status"]!="returned":
                require(not any(r[key] for key in SYSTEM_KEYS[7:]),"Interrupted constructor published results")
                continue
            public[pair] = r
            size = int(indexes[pair]["size"])
            directory.pc(r["vtable"],*RODATA[REGIONS.index(g)])
            directory.pc(r["getter"],BASE,end)
            directory.number(r["second_steps"],1,160000)
            for prefix in ("","second_"):
                directory.number(r[prefix+"stores"],1,1000000)
                directory.number(r[prefix+"touched"],1,size)
                directory.number(r[prefix+"globals"],0,1000000)
            typ = "kept" if name=="sQuest" else "no slot" if name in ("sSoftwareKeyboard","sLtPrimitive") else "replaced"
            require(r["repeat"]==typ and (r["touched"]!=r["second_touched"])==(typ=="kept"),
                    "Wrong repeat behavior")
            cells = 2 if name=="sMhCec" else int(typ!="no slot")
            for n in range(1,3):
                cell,pc = r["cell"+str(n)],r["writer"+str(n)]
                if cells<n:
                    require(not cell and not pc,"Extra publication")
                else:
                    directory.pc(cell,RODATA[REGIONS.index(g)][1],0x01400000)
                    directory.pc(pc,BASE,end)
                    touched[cell].add(name)
            if name in TAILS:
                directory.pc(r["constructor"],BASE,end)
                require(int(r["branch"],16)-int(r["factory"],16)==(28 if name=="sLtHID" else 60),
                        "Unexpected constructor transfer site")
            else:
                require(not r["branch"],"Stray jump site")
        groups = {tuple(sorted(v)) for v in touched.values() if len(v)>1}
        require(groups=={("sCec","sMhCec"),("sMhTool","sTool","sToolBase"),("sMhUnit","sUnit")},
                "Revisit shared publication slots")
    require(len(systems)==189 and len(marks)==48, "System region or marker count")
    expected = set()
    for g in REGIONS:
        for name,spots in (("sQuest",(0xad4c,0xad50,0xdd69,0xe571)),
                           ("sGameControl",(0x2f0d,0x2fb1)), ("sUserData",(0xca2e4,0xca2e8))):
            for state in ("empty","occupied"):
                for offset in spots:
                    expected.add((g,name,state,offset))
    for r in marks:
        g,name,state = r["region"],r["class_name"],r["phase"]
        off = directory.number(r["offset"],0,int(indexes[g,name]["size"])-1)
        require((g,name,state,off) in expected and (g,name) in public, "Unexpected or duplicate system marker")
        expected.remove((g,name,state,off))
        if name=="sQuest" and (state=="occupied" or off==(0xe571 if g=="jpn" else 0xdd69)):
            require(not any(r[k] for k in ("pc","begin","width","value")),"Unobserved byte gained a write")
            continue
        directory.pc(r["pc"],BASE,TEXT_END[REGIONS.index(g)])
        first = directory.number(r["begin"],0,off)
        width = directory.number(r["width"],1,4)
        val = directory.number(r["value"],0,(1<<(8*width))-1)
        require(first<=off<first+width and width in (1,2,4),"Write did not cover marker")
        if name=="sQuest" and off==0xad4c:
            require((first,width,val)==(off,4 if g=="jpn" else 2,0),"Quest-neighbor width changed")
        if name=="sGameControl" and off==(0x2f0d if g=="jpn" else 0x2fb1):
            require((first,width,val)==(off,1,0),"Wrong HUD admission byte")
    require(not expected, "Missing system writes")


def proposals(systems):
    by_type = defaultdict(dict)
    for r in systems:
        if r["constructor"]:
            by_type[r["class_name"]][r["region"]] = int(r["constructor"],16)
    out = {}
    for tag in sorted(TAILS):
        triple = tuple(by_type[tag][g] for g in REGIONS)
        require(triple[0] not in out,"Shared direct system constructor needs review")
        out[triple[0]] = triple,"constructor"
    require(all(len(set(x))==len(TAILS) for x in zip(*(item[0] for item in out.values()))),
            "Repeated regional system constructor")
    return out


def read(path):
    return list(records(path))


def validate(native):
    classes = read(directory.CLASSES)
    systems,marks,methods,matches = [read(p) for p,_ in FILES]
    for (p,keys),data in zip(FILES,(systems,marks,methods,matches),strict=True):
        require(p.read_bytes()==directory.render(keys,data), "Column or encoding error in " + p.name)
    check_construction(classes,systems,marks)
    check_methods(classes,methods,systems)
    check_peers(native,classes,methods,matches)
    return proposals(systems)

def reproduce(images):
    """Recreate both system profiles, each occupied marker and every descriptor accessor."""
    import system_construction
    classes = read(directory.CLASSES)
    systems,marks,methods = [],[],[]
    for g in REGIONS:
        events,trace = system_construction.experiment(g,images[g])
        systems.extend(strings(x,SYSTEM_KEYS) for x in events)
        marks.extend(strings(x,SPOT_KEYS) for x in trace)
    verified = actual_cells(systems)
    for g in REGIONS:
        names = {int(r["descriptor"],16):r["class_name"] for r in classes if r["region"]==g}
        methods.extend(accessors(g,images[g],names,verified))
    check_construction(classes,systems,marks)
    check_methods(classes,methods,systems)
    return systems,marks,methods


def replay(native,images,reference):
    systems,marks,methods = reproduce(images)
    return check_replay(native,reference,systems,marks,methods)


def check_replay(native,reference,systems,marks,methods):
    pairs = peers(native,read(directory.CLASSES),methods,reference)
    check_peers(native,read(directory.CLASSES),methods,pairs)
    for (p,keys),data in zip(FILES,(systems,marks,methods,pairs),strict=True):
        require(p.read_bytes()==directory.render(keys,data), "Replayed type results differ for "+p.name)
    return proposals(systems)


def main():
    import function_table
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path)
    p.add_argument("--dc-root",type=Path)
    args = p.parse_args()
    require(bool(args.config)==bool(args.dc_root),"Supply both private inputs for full replay")
    native = list(function_table.rows())
    offers = validate(native)
    if args.config:
        from compare_entries import Reference
        from verify_ports import images
        raw = images(args.config)
        reference = Reference(args.dc_root,[raw[g] for g in REGIONS])
        directory.proposals(raw)
        require(offers==replay(native,raw,reference),"Direct constructor evidence changed")
    print(json.dumps(dict(replayed=bool(args.config),extra_starts=len(read(PEERS)),
                          returned=sum(r["status"]=="returned" for r in read(SYSTEMS)),
                          accessors=len({(r["region"],r["getter"]) for r in read(METHODS)}),
                          direct_constructors=len(offers)),sort_keys=True))


if __name__=="__main__":
    main()
