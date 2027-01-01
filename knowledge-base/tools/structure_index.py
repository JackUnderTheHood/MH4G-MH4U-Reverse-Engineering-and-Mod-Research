"""Build a coordinate-aware field index from existing claims, bounds and explicit access evidence."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from native_index import ROOT, address, function_key, records, require

FIELDS = ("id record structure category kind owner name grade place expression offset bytes storage mask "
          "known_values jpn usa eur readers writers evidence scope description limits path").split()
STRUCT = "structure series owner coordinate rows fields confirmed measured groups lifetime example before_use".split()
USE = "id record relation grade region site native_id role position".split()
LINK_ROWS = 10000
VALUE_PAGES = (
    "actor_audio-values", "aftermath-values", "ailments-values", "ammo_hud-values", "apparel-values",
    "audio_publish-values", "basis-values", "battle_hud-values", "birth-values", "bursts-values",
    "buttons-values", "cadence-values", "combiner-values", "companions-values", "contacts-values",
    "controls-values", "coordinates-values", "cue_events-values", "curves-values", "decisions-values",
    "dependencies-values", "digits-values", "discharge-values", "drawing-values", "ecology-values",
    "effects-values", "eligibility-values", "envelopes-values", "field_checks-values", "exits-values", "families-values",
    "filters-values", "frame_dispatch-values", "generators-values", "honing-values", "hudpool-values",
    "hunter-values", "impacts-values", "inventory-values", "item_bar-values", "item_grid-values",
    "keyboard-values", "keyframes-values", "letters-values", "lexicon-values", "lifecycle-values",
    "lighting-values", "motion-values", "mounts-values", "movement-values", "notebook-values",
    "notes-values", "optics-values", "ordnance-values", "owners-values", "packets-values",
    "palico-values", "panels-values", "particles-values", "partners-values", "placements-values",
    "preview-values", "programs-values", "projectiles-values", "projections-values", "quest-values",
    "recipes-values", "registry-values", "rewards-values", "root_motion-values", "routing-values",
    "scores-values", "screens-values", "selection-values", "sensing-values", "sharpness_hud-values",
    "signals-values", "sound-values", "textures-values", "timelines-values", "timing-values",
    "tints-values", "tool_awards-values", "type_catalog-values", "typeset-values", "values",
    "vitality-values", "weapon_hud-values", "wystone_init-values",
)
EDGES = {"read","write","access","listed reader","listed writer"}
METADATA = ("objects/registry.tsv","fields/registry/links.tsv","fields/registry/summary.json")
COORD = re.compile(r"^(event|owner|monster_state|source_record|input|SP|r\d+)\+0x")
SIZES = {"pointer":4,"u32 pointer":4,"pointer32":4,"ptr32":4,"32-bit":4,"word":4,"u32 mask":4,
         "u32 flags":4,"u32 file offset":4,"u32 raw timer":4,"u64 bytes":8,"UTF-16":2,
         "float":4,"float32":4,"byte":1,"ascii":1,"Look":14,"OutfitExtra":80,"NativePreset":86,
         "WardrobeItem":30,"EquipmentRecord":28,"u8 pair":2,"u16 pair":4,"u16-pair":4,
         "i32 pair":8,"3 u32":12,"4 binary32":16,"4 u32 masks":16,"packed u32":4,
         "u32 words":4,"u32 bytes":4,"u32 vertices":4,
         "string64":64,"8xs16":16,"3-byte":3,"s16 payload":2,"12-byte record":12}
DIRECT = {"entry","function","entry_in_range","virtual","read","write","hook","block"}
ALSO = {"file.ARC.directory-row":"size.arc","file.SBC-FF.header":"size.sbc-header",
        "file.SBC-FF.part":"size.sbc-part","file.emd.room-row":"size.emd",
        "file.MOD.draw":"size.mod-draw","file.lfd.glyph":"size.lfd"}
EXTENSIONS = {"VGQ1":"size.gq-bank","GuildQuestRecord":"size.gq-row","WardrobeItem":"size.witness",
              "MTG1":"size.bank1","MTG2":"size.bank2","VLS1":"size.looks-old","VLS2":"size.looks",
              "Look":"size.look","OutfitExtra":"size.outfit","VFT1":"size.vft-header",
              "VftRecord":"size.vft-record","VftEdit":"size.vft-edit"}
STRIDES = {"QF057":148,"QF066":4,"QF263":4,"QF264":4,"QF358":304,"QF359":304,
           "QF360":304,"QF361":304,"QF381":304,"QF382":304}


def joined(values):
    return ";".join(sorted(set(filter(None,values))))


def width(key,storage):
    """Only explicit scalar types, fixed arrays and individually checked strides give byte spans."""
    kind = storage.split(" in ",1)[0]
    if kind.startswith("u8 mask "):
        return 1
    if found := re.fullmatch(r"(\d+)(?: bytes|B)",kind):
        return int(found[1])
    base,_,suffix = kind.partition("[")
    if base=="bytes" and suffix:
        size = 1
    elif base=="record":
        size = STRIDES.get(key)
    elif re.fullmatch(r"[uisf](8|16|32|64)",base):
        size = int(base[1:])//8
    else:
        size = SIZES.get(base)
    if not size or "[" in kind and not re.fullmatch(r"[^\[]+(\[[0-9]+\])+",kind):
        return None
    for count in re.findall(r"\[([0-9]+)\]",kind):
        size *= int(count)
    return size


def category(obj):
    if obj.kind in {"field","fields"}:
        return "claim"
    if obj.kind=="extent":
        return "bound"
    if obj.kind=="fact":
        if obj.values.get("base_status"):
            status = obj.values["base_status"]
            if status=="proven_S":
                return "write"
            require((status,obj.grade) in {("different_object","X"),("unresolved","U")},
                    "Unknown store base at "+obj.key)
            return "rejected" if status=="different_object" else "collision"
        return "contract"
    return "context"


def frame(owner,off,loc):
    if not owner:
        return "unknown"
    if loc.startswith("resolver-local"):
        return "resolver-SP"
    if found := COORD.match(loc):
        return found[1]
    if off is None and loc:
        if loc.startswith("register ") or "[caller SP]" in loc:
            return "call-state"
        if loc.startswith("[0x"):
            return "global"
        return "expression"
    return "base"


def identifier(item,owner,axis):
    if not owner:
        return "",""
    prefix = item.path.split("/")
    source = prefix[1] if prefix[0]=="research" else "catalog"
    if item.kind=="fact":
        source = prefix[-1].split(".")[0]
    if item.kind=="extent":
        source = "bound"
    slug = re.sub(r"[^a-zA-Z0-9_.-]+","-",owner).strip("-")
    if item.kind=="extent":
        slug = item.key
    return source,"struct."+source+"."+slug+("."+axis if axis!="base" else "")


def digits(n):
    return f"+0x{n:X}" if n is not None else ""


def bounds(w):
    sizes = {r["id"]:r for r in records(ROOT/"objects/extents.tsv")}
    memberships = defaultdict(set)
    for ident,r in sizes.items():
        for key in r["fields"].split(";"):
            memberships[key].add(ident)
    checked = defaultdict(list)
    for r in records(ROOT/"formats/extensions.tsv"):
        label = EXTENSIONS[r["layout"]]
        off = int(r["offset"][1:],16)
        end = off+int(r["stride"])*int(r["count"])
        require(r["bytes"]==sizes[label]["bytes"] and 0<=off<end<=int(r["bytes"])
                and r["evidence"] in w.items, "Extension bounds or evidence "+r["layout"])
        checked[label].append((off,end))
    require(set(checked)==set(EXTENSIONS.values()),"Lost an extension")
    for key,spans in checked.items():
        last = 0
        for start,end in sorted(spans):
            require(last==start,"Unexpected extension overlap or hole in "+key)
            last = end
        require(last==int(sizes[key]["bytes"]),"Incomplete extension "+key)
    return sizes,memberships


def resources(w,bounded,member):
    files = {}
    for r in records(ROOT/"formats/native.tsv"):
        key = r["record"]
        obj = w.items[key]
        owner = r["layout"]
        require(key not in files and obj.kind=="field" and obj.values["object"]==owner and
                obj.values["offset"]==r["offset"] and all(s in w.items for s in r["access"].split(";")),
                "Resource field drift "+key)
        if r["extent"]:
            bound = ALSO.get(owner,"size."+owner.lower())
            require(bounded[bound]["bytes"]==r["extent"] and
                    (owner in ALSO or bound in member[key]),
                    "Review the measured base "+key)
            member[key].add(bound)
        files[key] = r
    return files


def offsets(key,item,off,rule,resource):
    """A blank has no portable offset here. Preserve the source expression separately."""
    v = item.values
    if v.get("regional_offsets"):
        return [v["regional_offsets"][reg] for reg in ("jpn","usa","eur")]
    here = digits(off)
    if rule.get("usa"):
        return ["" if v.get("scope","").startswith("MH4U") else here,rule["usa"],rule["eur"]]
    if resource:
        return ["" if v["scope"].startswith("MH4U") else here,here,here]
    if key.startswith(("LYF","EXF")) and item.kind=="field":
        return [here]*3
    if item.kind=="fields" and "JPN" in v.get("scope",""):
        return [here,"",""]
    if item.kind=="field" and v.get("scope","").startswith("MH4G JPN") and "MHXX" not in v["scope"]:
        return [here,"",""]
    return ["","",""]


def access(w,fields,files):
    places = defaultdict(set)
    for key,region,pc,role,i,pos in w.sites:
        if role in DIRECT and pos!="identity_only":
            places[key].add((region,address(pc),function_key(i) if i else "",role,pos))
    links = set()
    def relate(src,ref,kind):
        if src not in fields:
            return
        for site in places[ref] or [("","","","","")]:
            links.add((src,ref,kind,w.items[ref].grade,*site))
    for src,dst,rel in w.edges:
        if rel in EDGES:
            relate(src,dst,rel)
    for key in fields:
        item = w.items[key]
        if item.kind=="fact" and item.values.get("base_status")=="proven_S":
            relate(key,key,"write")
        if key in files:
            for ref in files[key]["access"].split(";"):
                relate(key,ref,"format context")
    return sorted(links)


def attach(w):
    """A link preserves the original grades and does not copy offsets or access directions."""
    source = {key:(owner,off,loc,tp) for key,owner,off,loc,tp in w.fields}
    done = set()
    for r in records(ROOT/"fields/views.tsv"):
        a,b,relation = r["source"],r["target"],r["relation"]
        pair = tuple(sorted((a,b)))
        require(a!=b and a in source and b in source and r["scope"] and pair not in done and
                relation in {"same","separate","conditional","nested","overlap","clarifies"},
                "Field comparison "+a+" "+b)
        if relation in ("same","clarifies"):
            require(source[a][1] is not None and source[a][1]==source[b][1],"Offset disagreement "+a+" "+b)
        done.add(pair)
        for key in pair:
            w.items[key].values.setdefault("comparisons",[]).append(r)
        w.link(a,b,"field "+relation)
    for path,measured in (("widths",True),("width-questions",False)):
        for r in records(ROOT/f"fields/{path}.tsv"):
            key,ref = r["field"],r["corroboration"]
            require(key in source and r["scope"].strip() and ref in w.items and key!=ref
                    and (w.items[ref].grade=="A" or w.items[ref].kind=="extent")
                    and "checked_span" not in w.items[key].values,"Invalid or duplicate width review "+key)
            require((measured and r.get("bytes","").isdecimal() and int(r["bytes"])>0)
                    or (not measured and "bytes" not in r),"Missing or unexpected byte length "+key)
            w.items[key].values["checked_span"] = r
            w.link(key,ref,"measured width" if measured else "open width")
    for page in VALUE_PAGES:
        for r in records(ROOT/f"fields/{page}.tsv"):
            w.items[r["field"]].values["checked_values"] = r


def assemble(w):
    source = {key:(owner,num,loc,storage) for key,owner,num,loc,storage in w.fields}
    require(len(source)==len(w.fields),"One evidence ID covers several base expressions")
    sizes,spans = bounds(w)
    files = resources(w,sizes,spans)
    notes = {}
    for page in VALUE_PAGES:
        for r in records(ROOT/f"fields/{page}.tsv"):
            k = r["field"]
            require(k in source and k not in notes and w.items[k].kind=="field","Unknown or duplicate field "+k)
            notes[k] = r
    links = access(w,source,files)
    users = defaultdict(set)
    for k,ref,rel,grade,region,pc,native,role,pos in links:
        if rel in ("read","write") and native:
            users[k,rel].add(native if pos=="start" and role in ("entry","function","virtual")
                             else native+"@"+pc)
    tracker = {}
    views = defaultdict(list)
    rows = []
    for key,(owner,off,loc,storage) in sorted(source.items()):
        item = w.items[key]
        v = item.values
        kind = category(item)
        axis = frame(owner,off,loc)
        group,ident = identifier(item,owner,axis)
        if ident:
            require(tracker.setdefault(ident,(group,owner,axis))==(group,owner,axis),
                    "Ambiguous coordinate "+ident)
            views[ident].append(key)
        rule = notes.get(key,{})
        r = files.get(key,{})
        amount = r.get("bytes") or rule.get("bytes") or v.get("width")
        amount = int(amount) if amount else width(key,storage)
        review = v.get("checked_span")
        if review:
            other = int(review["bytes"]) if review.get("bytes") else None
            require(not amount or amount==other,"Width review disagrees with field "+key)
            amount = other
        if kind=="bound":
            amount = int(sizes[key]["bytes"])
        if off is not None and amount:
            for span in spans[key]:
                require(off+amount<=int(sizes[span]["bytes"]),"Member overrun "+key)
        mask = r.get("mask") or rule.get("mask","")
        if mask:
            require(amount and re.fullmatch("0x[0-9A-Fa-f]+",mask)
                    and 0<int(mask,16)<1<<(amount*8),"Bad mask "+key)
        known = rule.get("values") or r.get("rule","")
        positions = offsets(key,item,off,rule,r)
        references = v.get("sources") or v.get("evidence_ids") or v.get("authority") or key
        description = (v.get("claim") or v.get("meaning") or v.get("effect") or v.get("meaning_status")
                       or v.get("scope") or item.title)
        scope = v.get("scope") or v.get("base_provenance") or v.get("base_status") or ""
        warning = v.get("limits") or v.get("lifetime_scope") or ""
        if review:
            support = review["corroboration"]
            detail = review["scope"] if amount else "Size open. "+review["scope"]
            warning = f"{warning} {detail} See {support}.".strip()
        rows.append((key,key,ident,kind,item.kind,owner,item.title,item.grade,axis,loc,digits(off),
                     amount or "",storage,mask,known,*positions,joined(users[key,"read"]),
                     joined(users[key,"write"]),references,scope,description,warning,item.path))
    structures = []
    outlines = {r["id"]:r for r in records(ROOT/"objects/layouts.tsv")}
    guidance = {}
    for r in records(ROOT/"objects/recheck.tsv"):
        k = r["structure"]
        require(k in views and k not in guidance and r["before_use"].strip(),
                "Missing base or duplicate review advice "+k)
        guidance[k] = (r["example"],r["before_use"])
    for ident,keys in sorted(views.items()):
        series,owner,axis = tracker[ident]
        claims = [k for k in keys if category(w.items[k])=="claim"]
        stored = set()
        for k in keys:
            stored.update(spans[k])
            if k in sizes:
                stored.add(k)
        groups = joined(w.items[k].values.get("group") for k in keys)
        lifetime = outlines.get(owner,{}).get("lifetime","")
        example,advice = guidance.get(ident,("",""))
        confirmed = [k for k in claims if w.items[k].grade=="A"]
        require((not confirmed or lifetime or advice) and (not advice or example in confirmed),
                "Check the lifetime and example for "+ident)
        structures.append((ident,series,owner,axis,len(keys),len(claims),
                           len(confirmed),joined(stored),groups,lifetime,example,advice))
    by_id = {r[0]:r for r in rows}
    for relation in records(ROOT/"fields/views.tsv"):
        if relation["relation"] in ("same","clarifies"):
            a,b = (by_id[relation[k]] for k in ("source","target"))
            require(not a[11] or not b[11] or a[11]==b[11],"Width disagreement "+a[0]+" "+b[0])
    return structures,rows,links


def link_pages(count):
    """Keep the original page first. Use the same order for the SQL import."""
    return [METADATA[1] if i==0 else f"fields/registry/links-{i//LINK_ROWS+1:02}.tsv"
            for i in range(0,count,LINK_ROWS)]


def totals(data):
    structures,rows,links = data
    named = [dict(zip(FIELDS,r,strict=True)) for r in rows]
    claims = [r for r in named if r["category"]=="claim"]
    confirmed = [r for r in claims if r["grade"]=="A"]
    return dict(structures=len(structures),categories=dict(Counter(r["category"] for r in named)),
                grades=dict(Counter(r["grade"] for r in claims)),
                claims=len(claims),confirmed=len(confirmed),confirmed_offsets=sum(bool(r["offset"]) for r in confirmed),
                confirmed_sized=sum(bool(r["offset"] and r["bytes"]) for r in confirmed),
                confirmed_masks=sum(bool(r["mask"]) for r in confirmed),
                confirmed_region_rows=sum(all(r[k] and r[k]!="U" for k in ("jpn","usa","eur")) for r in confirmed),
                confirmed_with_native=sum(bool(r["readers"] or r["writers"]) for r in confirmed),
                link_pages=link_pages(len(links)),links=len(links),link_types=dict(Counter(r[2] for r in links)),
                accesses=len({(r[0],r[1],r[2]) for r in links if r[2] in {"read","write"}}))


def render(columns,rows):
    def line(values):
        require(len(values)==len(columns) and not any(re.search(r"[\t\r\n]",str(x)) for x in values),
                "Invalid field index row")
        return "\t".join(map(str,values))+"\n"
    return (line(columns)+"".join(line(r) for r in rows)).encode()


def outputs(data):
    structures,rows,links = data
    yield METADATA[0],render(STRUCT,structures)
    for i,name in enumerate(link_pages(len(links))):
        yield name,render(USE,links[i*LINK_ROWS:(i+1)*LINK_ROWS])
    yield METADATA[2],(json.dumps(totals(data),indent=2,sort_keys=True)+"\n").encode()
    for i in range(0,len(rows),750):
        yield f"fields/registry/{i//750+1:02}.tsv",render(FIELDS,rows[i:i+750])


def check(w):
    data = assemble(w)
    paths = set()
    for name,raw in outputs(data):
        p = ROOT/name
        require(p.read_bytes()==raw,"Field index differs at "+name)
        if name.startswith("fields/registry/"):
            paths.add(p)
    require(set((ROOT/"fields/registry").glob("*"))==paths,"Unexpected field shards")
    return totals(data)


def add_sql(db):
    def create(table,fields,pages,integers):
        columns = ",".join(name+(" INTEGER" if name in integers else " TEXT") for name in fields)
        db.execute(f"CREATE TABLE {table}({columns})")
        def convert(row):
            for name in fields:
                val = row[name]
                yield None if val=="" else int(val.lstrip("+"),0) if name in integers else val
        for p in pages:
            entries = (tuple(convert(row)) for row in records(p))
            db.executemany(f"INSERT INTO {table} VALUES ({','.join('?'*len(fields))})",entries)
    folder = ROOT/"fields/registry"
    create("structure_card",STRUCT,[ROOT/METADATA[0]],{"rows","fields","confirmed"})
    create("field_card",FIELDS,sorted(folder.glob("[0-9][0-9].tsv")),{"offset","bytes","mask"})
    info = json.loads((ROOT/METADATA[2]).read_text(encoding="utf8"))
    expected = link_pages(info["links"])
    require(info["link_pages"]==expected and set(folder.glob("links*.tsv"))=={ROOT/p for p in expected},
            "Unexpected field access pages")
    create("field_use",USE,[ROOT/p for p in expected],{"site"})
    db.executescript("""
    CREATE UNIQUE INDEX known_structure ON structure_card(structure);
    CREATE UNIQUE INDEX known_member ON field_card(id);
    CREATE INDEX member_base ON field_card(structure,offset);
    CREATE INDEX member_offset ON field_card(offset);
    CREATE INDEX field_use_direct ON field_use(id,relation);
    CREATE INDEX field_use_reverse ON field_use(record,relation);
    CREATE INDEX field_use_native ON field_use(native_id,relation);
    """)
    require(not db.execute("SELECT 1 FROM field_card c LEFT JOIN record r ON c.record=r.id WHERE r.id IS NULL LIMIT 1").fetchone(),
            "Lost field evidence")

    db.execute("CREATE TABLE field_region(id TEXT,region TEXT,offset INTEGER,PRIMARY KEY(id,region))")
    db.executemany("INSERT INTO field_region VALUES (?,?,?)",(
        (row[0],region,int(val[1:],16)) for row in db.execute("SELECT id,jpn,usa,eur FROM field_card")
        for region,val in zip(("jpn","usa","eur"),row[1:]) if val and val!="U"))
    db.execute("CREATE INDEX regional_member ON field_region(region,offset,id)")
    db.execute("CREATE TABLE field_comparison(src TEXT,dst TEXT,relation TEXT,scope TEXT,PRIMARY KEY(src,dst))")
    db.executemany("INSERT INTO field_comparison VALUES (?,?,?,?)",
                   (tuple(r.values()) for r in records(ROOT/"fields/views.tsv")))
    db.execute("CREATE INDEX compare_back ON field_comparison(dst,src)")


def verify(db):
    info = json.loads((ROOT/METADATA[2]).read_text(encoding="utf8"))
    for table,expected in (("structure_card",info["structures"]),("field_card",sum(info["categories"].values())),
                           ("field_use",info["links"])):
        require(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]==expected,"Wrong table "+table)
    tests = [
        "SELECT 1 FROM structure_card WHERE confirmed>0 AND lifetime IS NULL AND before_use IS NULL",
        "SELECT 1 FROM structure_card s LEFT JOIN field_card f ON f.id=s.example AND f.structure=s.structure "
        "WHERE s.before_use IS NOT NULL AND (f.id IS NULL OR f.category!='claim' OR f.grade!='A')",
        "SELECT 1 FROM layout l LEFT JOIN field_card c USING(id) WHERE c.id IS NULL OR c.owner IS NOT nullif(l.owner,'')",
        "SELECT 1 FROM field_card c LEFT JOIN structure_card s USING(structure) WHERE c.structure IS NOT NULL AND s.structure IS NULL",
        "SELECT 1 FROM field_use u LEFT JOIN record r ON r.id=u.record WHERE r.id IS NULL",
        "SELECT 1 FROM field_use u LEFT JOIN field_card c USING(id) WHERE c.id IS NULL OR c.category IN ('collision','rejected')",
        "SELECT 1 FROM field_use u LEFT JOIN native n ON n.id=u.native_id WHERE u.native_id IS NOT NULL "
        "AND (n.id IS NULL OR u.region!='jpn' OR u.site NOT BETWEEN n.start AND n.end)",
        "SELECT 1 FROM field_card c WHERE c.category='collision' AND (c.structure IS NOT NULL OR c.grade!='U')",
        "SELECT 1 FROM field_card c WHERE c.category='rejected' AND (c.structure IS NOT NULL OR c.grade!='X')",
        "SELECT 1 FROM field_card c JOIN field_comparison b ON b.src=c.id JOIN field_card d ON d.id=b.dst "
        "WHERE b.relation='same' AND (c.offset IS NOT d.offset OR c.bytes!=d.bytes)",
    ]
    for sql in tests:
        require(db.execute(sql+" LIMIT 1").fetchone() is None,"Inconsistent field database at "+sql)


def main():
    import sys
    sys.path.insert(0,str(ROOT))
    import query
    import sheets
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,help="Write a fresh external comparison directory")
    a = p.parse_args()
    w = sheets.load(query.load_catalog())
    if a.out:
        require(not a.out.resolve().is_relative_to(ROOT.parent),"Use an external directory")
        a.out.mkdir(parents=True,exist_ok=False)
        data = assemble(w)
        for name,raw in outputs(data):
            path = a.out/name
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as out:
                out.write(raw)
        result = totals(data)
    else:
        result = check(w)
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
