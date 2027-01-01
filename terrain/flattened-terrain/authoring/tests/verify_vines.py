"""Audit the five-area and solo packs against their published controls."""
import argparse
import csv
import json
import zipfile
from collections import Counter
from pathlib import Path

from field_routes import plane
from level_items import IPS, byte_check, read_items, nearest, surface
from steppe_data import signature, AREAS, area_id, members, read_archives
from verify_fields import MOD, SBC, LAYERS, TITLES, check_arc, read
from verify_patch import check, layout, sha, u
from verify_terraces import MODELS, BITS, SIS
import placement_audit as actors
import vine_geometry as vg


SHAPES = ((4, 6, 7, 8, 9), (9,))
STOCK = Path("exports/Steppe-Fields-v0.7.4")
PREVIOUS = "Fields-04-06-07-08-Terraces-Actors-Seltas-Azahar"
COMBINED = PREVIOUS.replace("08-", "08-09-")
SINGLE = "Fields-09-Terraces-Actors-Azahar"
MODELS = dict(MODELS)
MODELS[9] = vg.MODELS
BITS = dict(BITS)
BITS[9] = 64


def configure():
    actors.STEPS = SHAPES[0]
    actors.EXPECTED[9] = dict(Small=152, EMD=286)


def package(root, reg, stem=COMBINED):
    # The adaptive-light release keeps the same geometry tests and names
    # each export with a distinct suffix. Do not fall back to an unlit ZIP.
    index = root/"packs.json"
    if index.is_file() and read(index).get("version") == "0.8.0.0" and stem in (COMBINED, SINGLE):
        stem = stem.replace("-Azahar", "-Lit-Azahar")
    if index.is_file() and read(index).get("version") == "0.8.1.0" and stem == COMBINED:
        stem = stem.replace("-Azahar", "-Native04-Lit-Azahar")
    return root/(stem+"-all")/(reg+"-"+stem)


def union(base, left, right, merged):
    """Require the byte union of the two independent edits in every ARC member."""
    files = [base, left, right, merged]
    a, b, c, d = tables = list(map(layout.archive_members, files))
    check(all(list(t) == list(a) for t in tables), "Member order")
    touched = both = 0
    for key in a:
        def payload(zipfile, entry):
            _, start, n, flags = entry
            return flags, zipfile[start:start+n]
        x, y, z, out = [payload(file, t[key]) for file, t in zip(files, tables)]
        if x == y or x == z:
            check(out == (z if x == y else y), "Single writer difference "+str(key))
        else:
            both += 1
            buf, v, w, q = [layout.read_member(file, t[key]) for file, t in zip(files, tables)]
            check(len(buf) == len(v) == len(w) == len(q), "Unsupported shared resize")
            expected = bytearray(buf)
            for i, (s, l, r) in enumerate(zip(buf, v, w)):
                check(l == s or r == s, "Overlapping old and new edits")
                expected[i] = l if r == s else r
            check(bytes(expected) == q, "Combined coordinate records")
        touched += x != out
    return dict(changes=touched, twoWriters=both)


def compare_prior(root, region, files):
    old, solo, full = (package(path, region, label) for path, label in
                       ((STOCK, PREVIOUS), (root, SINGLE), (root, COMBINED)))
    prior = read(old/"manifest.json")
    results = {}
    for rec in prior["files"]:
        path = rec["path"]
        tag = Path(path).stem
        a, b = (old/path).read_bytes(), (full/path).read_bytes()
        check(sha(a) == rec["patchSha256"], "Prior package drift")
        if (solo/path).is_file():
            results[tag] = union(files[tag], a, (solo/path).read_bytes(), b)
        else:
            check(a == b, "Edited a previous scene "+tag)
    check(set(results) == {"m01", "em_data", "quest00", "quest01"}, "Shared archive set")
    current = read(full/"placements.json")["records"]
    check([r for r in current if r["area"] != 9] == read(old/"placements.json")["records"], "Previous actors")
    check(read(full/"manifest.json")["areas"][:-1] == prior["areas"], "Previous metadata")
    return results


def compare_trail(root, region, files):
    """Pin the untouched 0.7.5 work and check the two distinct k00m00 paths."""
    control = Path("exports/Steppe-Fields-v0.7.5")
    old, full = (package(p, region) for p in (control, root))
    prior, current = (read(p/"manifest.json") for p in (old, full))
    before, after = (read(p/"placements.json")["records"] for p in (old, full))
    counts = Counter()
    check(len(before) == len(after) == 1997, "Actor rows")
    for a, b in zip(before, after):
        check({key for key in a if a[key] != b[key]} <= {"result", "newBed", "newShell"} and
              a["result"][::2] == b["result"][::2], "Actor identity, rule or flags changed")
        if a["result"] != b["result"]:
            counts[str(b["area"])+" "+b["kind"]] += 1
    check(counts == {"4 Boss": 7, "4 EMD": 49 if read(root/"packs.json")["version"] == "0.7.8.0" else 47, "4 Small": 93, "7 EMD": 11, "7 Small": 46,
                     "8 Small": 33},
          "Unexpected changes to 0.7.5 targets")
    items = []
    for a, b in zip(prior["areas"], current["areas"]):
        n = int(a["area"][-1])
        if n in (6, 9):
            check(a == b, "Untouched floor changed")
        for s, t in zip(a["landings"], b["landings"]):
            check({k for k in s if s[k] != t[k]} <= {"outputFace"}, "Entrance moved")
        for s, t in zip(a["gathering"]["sites"], b["gathering"]["sites"]):
            if s["after"] != t["after"]:
                items.append(dict(area=n, site=s["label"], prior=s["after"], current=t["after"]))
    check([(r["area"], r["site"]) for r in items] == [(4,"G1.1"),(4,"G1.2"),(4,"G2.3"),(7,"G2.2")] and
          abs(items[-1]["prior"][1]-items[-1]["current"][1]) < .001, "Unexpected site change")
    maps = {}
    for rec in prior["files"]:
        path = rec["path"]
        tag = Path(path).stem
        if tag not in files or not tag.startswith("m01"):
            continue
        a, b = (old/path).read_bytes(), (full/path).read_bytes()
        check(sha(a) == rec["patchSha256"], "Comparison package drift")
        left, right = layout.archive_members(a), layout.archive_members(b)
        check(list(left) == list(right), "Changed member order")
        changed = []
        for key, d in left.items():
            _, pos, size, _ = d
            _, q, count, _ = right[key]
            if a[pos:pos+size] != b[q:q+count]:
                changed.append(key[0])
        maps[tag] = sorted(changed)
    base = "stage\\m01d\\m01a04d\\"
    expected = {"m01a0%dd-a-%s" % (n, k) for n in (4, 7, 8) for k in LAYERS}
    expected.update(("k00m00", "k01m00", "m01a04d-info", "m01d"))
    check(len(maps["m01"]) == len(expected) and
          {s.split("\\")[-1] for s in maps["m01"]} == expected and
          all(base+k in maps["m01"] for k in ("k00m00","k01m00")), "Shared map scope")
    for n, names in {4:["m01a04d","k00m00","k01m00"], 6:[], 7:["m01a07d"],
                    8:["m01a08d"], 9:["m01a09d-c00"]}.items():
        check(sorted(s.split("\\")[-1] for s in maps[area_id(n)]) == sorted(names), "Changed area scope")
    a, b = (package(p, region, SINGLE) for p in (control, root))
    for rec in read(a/"manifest.json")["files"]:
        path = rec["path"]
        expected_path = full/path if Path(path).stem == "m01a09" else a/path
        check((b/path).read_bytes() == expected_path.read_bytes(), "Solo root patch drift")
    return dict(changedModelsAndLayers=maps, sites=items, records=dict(counts))


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def survey(raw, sites, records, files):
    old, new = map(surface, raw[vg.BASE+"-a-g00"])
    shell = list(map(surface, raw[vg.BASE+"-a-g00-shell"]))
    ground = raw[vg.BASE+"-a-g00"][0]
    rows = []
    for (area, label), (p, q, (radius, height)) in sorted(sites.items()):
        if area != 9:
            continue
        x, y, z = p
        gap, i, bed = nearest(old, p)
        current = plane(new[i], x, z)
        contact = (x, z)
        if label == "F1":
            check(gap > 2000 and q == p, "Pillar edge site moved")
            contact = (870, -633)
            _, corner, bed = nearest(old, (contact[0], y, contact[1]))
            current = plane(new[corner], *contact)
            check(vg.slot(ground, corner) == 0 and current == bed and abs(y-bed) < height/2
                  and (x-contact[0])**2+(z-contact[1])**2 < radius**2, "F1 outside the intact pillar")
        else:
            check(gap < height/2 and abs((y-bed)-(q[1]-current)) < .005, "Item relative height "+label)
        check((p != q) == (label == "F2"), "Only the outer lip site may move")
        rows.append(dict(site=label, x=x, z=z, oldY=y, newY=q[1], delta=q[1]-y,
                         oldSupport=bed, newSupport=current, sampleX=contact[0], sampleZ=contact[1],
                         radius=radius, halfHeight=height/2))
    source = {(k, r.name, r.off): r for k, tag in enumerate(actors.TAGS)
              for r in actors.table(files[tag], tag)[1] if r.area == 9}
    out = []
    for key, s in sorted(source.items()):
        r = records[key]
        p, q = s.point, r["actual"]
        x, y, z = p
        gap, i, before = nearest(old, p)
        after = plane(new[i], x, z)
        check(r["source"] == "G00" and abs(before-r["oldBed"]) < .02 and
              abs(after-r["newBed"]) < .02 and p[::2] == q[::2], "Placement floor")
        for tri, field, point in zip(shell, ("oldShell", "newShell"), (p, q)):
            _, j, level = nearest(tri, point)
            check((j < 0 and r[field] is None) or
                  (j >= 0 and r[field] is not None and abs(r[field]-level) < .02), "Alternate support")
        check(r["reviewShell"] == (r["newShell"] is None or r["newShell"] > q[1]+100), "Shell marker")
        offset = y-before
        remote = s.kind == "EMD" and (offset < -100 or offset > 300)
        same = abs(before-after) <= .01
        nest = vg.slot(ground, i) in vg.NEST
        if remote or same:
            check(q == p, "Moved an unsupported or fixed placement")
        else:
            check(abs(q[1]-after-max(0, offset)) < .02, "Height policy")
        if nest:
            check(p == q, "Moved a placement in the nest")
        if s.kind == "Small":
            check(not r["reviewShell"] and not r["reviewPrimary"] and nest == (q == p),
                  "Quest placement drift")
        veto = q[1] < after-.02
        check(not veto or (q == p and y < before-.02), "Introduced a submerged placement")
        out.append(dict(archive=actors.TAGS[key[0]], member=s.name, offset=s.off, kind=s.kind,
                        species=s.species, index=s.slot, x=x, z=z, oldY=y, newY=q[1], oldSupport=before,
                        newSupport=after, oldShell=r["oldShell"], newShell=r["newShell"], inNest=nest,
                        remote=remote, reviewPrimary=r["reviewPrimary"], reviewShell=r["reviewShell"],
                        rule=r["rule"], changed=p != q))
    check(len(rows) == 15 and len(out) == 438, "Area 09 source coverage")
    stats = {}
    for kind in ("Small", "EMD"):
        part = [r for r in out if r["kind"] == kind]
        stats[kind] = dict(count=len(part), moved=sum(r["changed"] for r in part),
                           nest=sum(r["inNest"] for r in part), remote=sum(r["remote"] for r in part),
                           primaryReview=sum(r["reviewPrimary"] for r in part),
                           shellReview=sum(r["reviewShell"] for r in part),
                           uniqueSourcePositions=len({(r["x"], r["oldY"], r["z"]) for r in part}))
    check(stats["Small"]["moved"] == 133 and stats["Small"]["nest"] == 19 and
          stats["EMD"]["moved"] == 76 and stats["EMD"]["remote"] == 12, "Unexpected placement totals")
    return rows, out, stats


def verify(root, editor, report):
    configure()
    index=read(root/"packs.json")
    check(index["version"] in ("0.7.5.0","0.7.6.0","0.7.7.0","0.7.8.0"), "Unexpected version")
    revision=index["version"][:-2]
    trail=revision in ("0.7.6", "0.7.7", "0.7.8")
    models=dict(MODELS)
    if trail:models[9]=tuple(models[9])+("m01a09d-c00",)
    check(index["version"]==revision+".0" and not index["draft"] and
          index["editorSha256"]==sha(editor.read_bytes()), "Pinned editor")
    packs={i["pack"]:i["sha256"] for i in index["packs"]}
    check(len(packs)==len(index["packs"])==4,"Pack index")
    inputs={reg:read_archives(reg) for reg in TITLES}
    source={reg:members(value) for reg,value in inputs.items()}
    original=source["JPN"]
    stock=read_items(inputs["JPN"]["m01"])
    anchor={area_id(n):signature(original,n) for n in AREAS}
    for reg,files in inputs.items():
        check(read_items(files["m01"])==stock and
              anchor=={area_id(n):signature(source[reg],n) for n in AREAS},"Original geometry and gathering")
        files.update(actors.original(reg))
    placements={reg:{} for reg in TITLES}
    results={}
    audit=dict(evidence="Offline release and decoded geometry checks. EMD points are candidate targets, "
                        "not confirmed monster spawns. No gameplay, rendering or platform result.",
               editorSha256=index["editorSha256"],packsSha256=sha((root/"packs.json").read_bytes()),
               streams=results,packages=[],stockItemLists=stock[1])
    seen,contents,positions,details,shared,images={},{},{},{},{},{}
    comparison={}
    for variant,numbers in enumerate(SHAPES):
        use=7 in numbers
        ids=[area_id(n) for n in numbers]
        name="Fields-"+"-".join(k[-2:] for k in ids)+"-Terraces-Actors"+("-Seltas" if use else "")
        mask=sum(BITS[n] for n in numbers)+16*use+32
        allow={(key+"d-a-"+layer,SBC) for key in ids for layer in LAYERS}
        allow.update((key+"d-info",SIS) for key in ids)
        allow.add(("m01d",IPS))
        if 6 in numbers:allow.add(("m01d_tuto",IPS))
        grow={"m01a07d-a-"+layer for layer in LAYERS}|{"m01a07d"} if 7 in numbers else set()
        bridge="stage\\m01d\\m01a04d\\"
        if trail and use:
            allow.update((bridge+key,MOD) for key in ("k00m00","k01m00"))
        allow.add(("k00m00",MOD))
        grow.add("m01a09d-a-g00-shell")
        if use:
            grow.update({"m01a06d-a-g00-shell","m01a08d","m01a04d","m01a07d-nolight"})
            grow.update(area_id(n)+"d-a-"+key for n in (4,8) for key in LAYERS)
        for platform in ("Azahar","Luma3DS"):
            stem=name+"-"+platform
            path=root/(stem+"-all")
            check(packs.pop(path.name,None)==sha((path/"fields.json").read_bytes()),"Batch manifest")
            batch=read(path/"fields.json")
            project=(path/"Steppe.mhfield").read_bytes()
            plan=json.loads(project)
            payload=str(mask)+"\n"+json.dumps(plan["Areas"],separators=(",",":"))
            check(plan["LevelMask"]==batch["levelMask"]==mask and plan["Format"]=="MH4T/field/1" and
                  plan["Revision"]==batch["revision"]==revision and batch["stage"]=="m01" and batch["target"]==platform
                  and plan["Checksum"]==sha(("MH4T/field/1\n"+revision+"\n"+payload).encode()) and
                  batch["projectSha256"]==sha(project),"Plan checksum")
            chosen=sorted([p for p in plan["Areas"] if p["Include"]],key=lambda v:v["Area"])
            check(len(plan["Areas"])==7 and [p["Area"] for p in chosen]==ids and chosen==batch["selection"] and
                  all(p["Geometry"]==anchor[p["Area"]] and p["Strength"]==100 and
                      not p["Marks"] and p["Route"]==(p["Area"]=="m01a07") for p in chosen),"Recipe selection")
            check([row["region"] for row in batch["regions"]]==list(TITLES) and len(list(path.glob("*.zip")))==3,
                  "Missing title")
            print("Checking",path.name,flush=True)
            for row in batch["regions"]:
                region=row["region"]
                title,version,code=TITLES[region]
                base=region+"-"+stem
                folder=path/base
                document=(folder/"manifest.json").read_bytes()
                info=json.loads(document)
                target=path/(base+".zip")
                check(row["archive"]==target.name and row["manifest"]==base+"/manifest.json" and
                      row["title"]==title and row["version"]==version and sha(target.read_bytes())==row["sha256"]
                      and sha(document)==row["manifestSha256"],"Package hash")
                check(info["stage"]=="m01" and info["target"]==platform and info["titleId"]==title
                      and info["update"]==version and info["updateCodeSha256"]==code and
                      info["normalSeltasTargets"]==([8,9] if use else []),"Regional metadata")
                check([rec["area"] for rec in info["areas"]]==ids,"Areas")
                prefix=("load/mods/" if platform=="Azahar" else "luma/titles/")+title+"/romfs/"
                names=["m01"]+ids+["em_data","quest00","quest01"]
                audit_path=folder/"placements.json"
                check(info["monsterHeights"]=="placements.json", "Placement log")
                pl=read(audit_path)
                log={(p["archive"],p["member"],p["offset"]):p for p in pl["records"]}
                check(all(p["reviewPrimary"]==(p["newBed"]>p["result"][1]+100) for p in log.values()),"Primary floor warnings")
                check(all({"oldShell","newShell","reviewShell"}<=p.keys() for p in log.values()),"Missing alternate floor report")
                check(len(log)==len(pl["records"])==pl["selected"]==sum(sum(actors.EXPECTED[n].values()) for n in numbers) and
                      pl["adjusted"]==sum(p["changed"] for p in log.values()),"Placement coverage")
                check((pl["selected"],pl["adjusted"])==((1997,1639) if use else (438,209)),"Placement totals")
                paths=[prefix+("data/" if region=="JPN" or k=="em_data" else "loc/data/")+k+".arc" for k in names]
                check([rec["path"] for rec in info["files"]]==paths,"File layout")
                check(pl["archives"]==[s[len(prefix):] for s in paths[-2:]+[paths[-3]]],"Placement sources")
                untouched=0
                raw={}
                with zipfile.ZipFile(target) as z:
                    check(z.namelist()==paths,"ZIP file set")
                    for tag,rec in zip(names,info["files"]):
                        data=z.read(rec["path"])
                        old=inputs[region][tag]
                        check((folder/rec["path"]).read_bytes()==data and rec["sourceSha256"]==sha(old) and
                              rec["patchSha256"]==sha(data),"Expanded file identity")
                        if tag in actors.TAGS:
                            mods,count,accepted=actors.compare(tag,old,data,rec,numbers,log,placements[region],use)
                            check(accepted>0 and images.setdefault((region,tuple(numbers),tag),sha(data))==sha(data),"Placement package drift")
                            untouched+=count
                            if tag=="em_data":raw.update(mods)
                            continue
                        permitted=allow if tag=="m01" else {(model,MOD) for model in models[int(tag[-2:])]}
                        mods,count=check_arc(old,data,rec,permitted,grow)
                        check(len(mods)==len(permitted),"Missing change")
                        if tag=="m01":
                            pillar=mods["k00m00"]
                            if trail and use:copies={k:mods[bridge+k] for k in ("k00m00","k01m00")}
                        if tag=="m01a04" and trail:
                            check(all(mods[k]==value for k,value in copies.items()),"Bridge copy mismatch")
                        if tag=="m01a09":
                            check(mods["k00m00"]==pillar,"Inconsistent regional pillar")
                        raw.update(mods)
                        untouched+=count
                        for key,(_,updated) in mods.items():
                            if key in ("m01d","m01d_tuto"):continue
                            digest=sha(updated)
                            check(contents.setdefault((region,tag,key),digest)==digest,"Selection-dependent asset")
                        key=(region,tuple(numbers) if tag=="m01" else tag)
                        check(images.setdefault(key,sha(data))==sha(data),"Variant drift")
                        if tag!="m01":continue
                        check(sha(data)==row["mainSha256"],"Common file")
                        shared[region]=sha(data)
                        coords=byte_check(stock,data,info["areas"])
                        for site,pair in coords.items():check(positions.setdefault(site,pair)==pair,"Item drift")
                check(not log, "Extra placement records")
                check((len(coords),sum(p!=q for p,q,_ in coords.values()))==((74,54) if use else (15,1)),
                      "Gathering totals")
                for rec in info["areas"]:
                    tag=rec["area"]
                    check(anchor[tag]==rec["geometrySha256"] and rec["strength"]==100 and rec["marks"]==0 and
                          rec["residual"]<.001 and details.setdefault(tag,rec)==rec,"Metadata drift")
                design=info["areas"][-1]["design"]
                check(design["floorFaces"]==461 and design["height"]==-344 and design["movedGatePeers"]==[],
                      "Clearing metadata")
                if not variant and platform=="Azahar":
                    data={k:v[1] for k,v in raw.items()}
                    geom=signature(data,9)
                    streams={s:sha(data[s][u(data[s],56):]) for s in models[9]}
                    check(seen.setdefault(9,(geom,streams))==(geom,streams),"Regional output geometry drift")
                    results[region]=vg.inspect(raw)
                    comparison[region]=survey(raw,coords,placements[region],inputs[region])
                audit["packages"].append(dict(name=target.name,sha256=row["sha256"],shared=row["mainSha256"],
                    arcCount=len(names),stockUnchangedMembers=untouched))
            check(shared["JPN"]!=shared["USA"]==shared["EUR"],"Regional repacking")
    check(not packs and len(audit["packages"])==12, "Package inventory")
    items, rows, stats=comparison["JPN"]
    # The localized quest tables put the same records at different offsets.
    for reg,(local,other,summary) in comparison.items():
        check(local==items and summary==stats and len(rows)==len(other), "Regional ground drift")
        for j,rec in enumerate(other):
            check(all(v==rows[j][k] for k,v in rec.items() if k!="offset"), "Regional actor drift")
    for j,row in enumerate(rows):
        offsets={reg+"Offset":test[1][j]["offset"] for reg,test in comparison.items()}
        del row["offset"]
        row.update(offsets)
    audit["stages"] = {"m01a07":{"items":[dict(label=key[1], edited=v[1]) for key,v in positions.items() if key[0]==7]}}
    check(len(audit["stages"]["m01a07"]["items"])==14, "Area 07 gathering context")
    audit.update(geometrySha256=seen[9][0], vertexIndexStreams=seen[9][1], actors=stats, items=items,
                 previous={reg:(compare_trail if trail else compare_prior)(root,reg,files) for reg,files in inputs.items()})
    marker = read(root/"sightlines.json")
    check(marker["editorSha256"] == audit["editorSha256"] and
          marker["views"] == len(marker["records"]) == 209 and marker["totalEmpty"] == 0 and
          all(i["empty"] == 0 for i in marker["records"]), "Incomplete editor depth survey")
    report.parent.mkdir(parents=True,exist_ok=True)
    output = report.with_name("sightlines.json")
    if output.resolve() != (root/"sightlines.json").resolve():
        output.write_bytes((root/"sightlines.json").read_bytes())
    write(report.with_name("placements.csv"), rows)
    write(report.with_name("items.csv"), items)
    report.write_text(json.dumps(audit,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PASS", len(audit["packages"]), "packages,", len(rows), "placements,",len(items),"sites")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--editor", type=Path, default=Path("dist/0.7.8/TerrainEditor.exe"))
    args=parser.parse_args()
    verify(args.root,args.editor,args.report)
