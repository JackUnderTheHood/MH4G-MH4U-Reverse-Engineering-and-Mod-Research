"""Independently verify the three ZIPs against the installed read-only inputs."""
from collections import defaultdict
from pathlib import Path
import argparse
import hashlib
import light_bytes
import json
import math
import struct
import zipfile
import verify_patch as patch
import verify_overlap
from verify_patch import check, h, layout, romfs, seams, sha, u, vec

TITLES = {
    "JPN": ("000400000011D700", "1.2", "eb2b6b9c4bc10d2c9ea5b00d05e87a6a5bbad4768298b17c6d24e8f50f6283d5"),
    "USA": ("0004000000126300", "1.1", "a6d5278c851b6a6695d28626ecb1b031cbaf59e7f92d0656ba0b5b509ecdfe3f"),
    "EUR": ("0004000000126100", "1.1", "4ffd2ebb8c7d212a8a33cd222ccc85e8e337db9ee1ea1467189899e485017722"),
}
GEOMETRY = "a2b1b56b7497c27be43822d4377f8d22c64fcfe9917467d15ab4296ae15da3de"
LAYERS = ("g00", "g00-shell", "w00", "w00-shell", "cam")
romfs.TARGETS["jpn"] = ("0011d700", "00000004", "")


def members(archives):
    result = {}
    for archive in archives:
        for (name, kind), entry in layout.archive_members(archive).items():
            if not name.split("\\")[-1].startswith("m01a01d"):
                continue
            if kind in (0x58a15856, 0x51fc779f, 0x065375d5):
                result[name.split("\\")[-1]] = layout.read_member(archive, entry)
    return result


def signature(items):
    digest = hashlib.sha256(b"MH4T/m01a01/geometry/1\0")

    def span(x):
        digest.update(struct.pack("<I", len(x)))
        digest.update(x)

    span(items["m01a01d-info"])
    d = items["m01a01d"]
    span(d[:128])
    span(d[u(d, 48):u(d, 52)])
    n = h(d, 8)
    for i in range(n):
        part = u(d, 52)+i*48
        box = u(d, 52)+n*48+4+i*144
        span(d[part:part+40])
        span(d[box+16:box+144])
    span(d[u(d, 56):])
    for key in LAYERS:
        d = items["m01a01d-a-"+key]
        check(h(d, 16) == 1, "part count")
        end = 144+10*u(d, 20)+32*u(d, 24)+16*u(d, 28)
        span(d[:108])
        span(d[116:end])
        for i in range(h(d, 18)):
            span(d[end+i*32:end+i*32+20])
        span(d[end+h(d, 18)*32:])
    return digest.hexdigest()


def intent(project):
    digest = hashlib.sha256(b"MH4T/m01a01/edits/1\0"+GEOMETRY.encode())
    digest.update(struct.pack("<I", len(project["Edits"])))
    for e in project["Edits"]:
        digest.update(struct.pack("<If", e["Vertex"], e["Y"]))
    digest.update(struct.pack("<I", len(project["Masks"])))
    for i in project["Masks"]:
        digest.update(struct.pack("<I", i))
    return light_bytes.update(digest, project)


def sbc_vertices(d):
    start = 144+10*u(d, 20)+32*u(d, 24)
    return [vec(d, start+i*16) for i in range(u(d, 28))]


def mod_vertices(d):
    for i in range(h(d, 8)):
        rec = u(d, 52)+48*i
        stride = d[rec+10]
        for k in range(h(d, rec+2)):
            address = u(d, 56)+u(d, rec+16)+(u(d, rec+12)+k)*stride
            normal_y = struct.unpack_from("<b", d, address+13)[0]/127
            yield vec(d, address), normal_y


def ground_index(a):
    # Independently transfer height via triangles in the original ground data.
    # Use a 256-unit local index rather than the game's cell table.
    triangles, _ = seams.ground(a)
    cells = defaultdict(list)
    for i, tri in enumerate(triangles):
        x, _, z = zip(*tri)
        for ix in range(math.floor((min(x)-1)/256), math.floor((max(x)+1)/256)+1):
            for iz in range(math.floor((min(z)-1)/256), math.floor((max(z)+1)/256)+1):
                cells[ix, iz].append(i)

    def choose(p, limit):
        x, y, z = p
        result = None
        for index in cells[math.floor(x/256), math.floor(z/256)]:
            triangle = triangles[index]
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = triangle
            det = (bx-ax)*(cz-az)-(cx-ax)*(bz-az)
            if det >= -1e-6:
                continue
            s = ((x-ax)*(cz-az)-(z-az)*(cx-ax))/det
            t = ((bx-ax)*(z-az)-(bz-az)*(x-ax))/det
            w = (1-s-t, s, t)
            if min(w)<-0.00002:
                continue
            distance = abs(y - (ay + s*(by-ay) + t*(cy-ay)))
            if distance < limit:
                limit = distance
                result = index, w
                if distance < 0.0001:
                    break
        return result

    return choose


def check_projection(old, new, project):
    a = old["m01a01d-a-g00"]
    b = new["m01a01d-a-g00"]
    source = sbc_vertices(a)
    edited = sbc_vertices(b)
    replay = {e["Vertex"]: struct.pack("<f", e["Y"]) for e in project["Edits"]}
    actual = {i: struct.pack("<f", q[1]) for i, (p, q) in enumerate(zip(source, edited)) if p != q}
    check(replay == actual, "ground edits in the common project")
    choose = ground_index(a)
    triangles, _ = seams.ground(a)
    output, _ = seams.ground(b)

    def displacement(p, limit):
        selected = choose(p, limit)
        if selected is None:
            return 0
        index, weights = selected
        return sum(amount*(q[1]-r[1]) for amount, q, r in zip(weights, output[index], triangles[index]))

    shell = "m01a01d-a-g00-shell"
    shell_err = [abs(p[1]+displacement(p, 85)-q[1]) for p, q in zip(sbc_vertices(old[shell]), sbc_vertices(new[shell]))]
    visual_err = [abs(p[1]+(displacement(p, 40) if normal >= 0.42 else 0)-q[1]) for (p, normal), (q, _) in
                  zip(mod_vertices(old["m01a01d"]), mod_vertices(new["m01a01d"]))]
    check(len(shell_err)==304 and len(visual_err)==9062 and max(shell_err+visual_err)<0.001,
          f"projection residual {max(shell_err)} / {max(visual_err)}")
    return dict(shell_vertices=len(shell_err), model_vertices=len(visual_err),
                max_shell_error=max(shell_err), max_model_error=max(visual_err))


def verify(root):
    info = json.loads((root/"regions.json").read_bytes())
    project_file = (root/"m01a01.terrain").read_bytes()
    project = json.loads(project_file)
    check(info["target"] in ("Azahar", "Luma3DS"), "platform")
    check(info["projectSha256"] == sha(project_file) and project["Schema"] in (2, 3), "project")
    check(project["GeometrySha"] == info["geometrySha256"] == GEOMETRY, "geometry signature")
    check(project["EditSha"] == info["editSha256"] == intent(project), "shared edit signature")
    check(project["Title"] == info["originTitle"] and project["Id"] == "m01a01", "origin")
    check(len(info["regions"]) == 3 and {x["region"] for x in info["regions"]} == set(TITLES), "all regions")
    check(len(list(root.glob("*.zip"))) == 3, "three packages")
    inputs, outputs, checks = {}, {}, {}
    for row in info["regions"]:
        region = row["region"]
        title, revision, code = TITLES[region]
        check((row["title"], row["version"], row["updateCodeSha256"]) == (title, revision, code), "region")
        name = f"{region}-m01a01-{info['target']}"
        archive = root/(name+".zip")
        folder = root/name
        manifest_data = (folder/"manifest.json").read_bytes()
        manifest = json.loads(manifest_data)
        check(sha(manifest_data)==row["manifestSha256"] and sha(archive.read_bytes())==row["sha256"], "set checksums")
        check(manifest["editSha256"] == intent(project) and manifest["geometrySha256"] == GEOMETRY and
              manifest["originTitle"]==project["Title"] and manifest["titleId"]==title and
              manifest["target"]==info["target"] and manifest["updateCodeSha256"]==code, "manifest provenance")
        check(project_file==(folder/"edit.terrain").read_bytes(), "common project bytes")
        game = romfs.Game(romfs.DEFAULT, region.lower())
        base = "data/" if region == "JPN" else "loc/data/"
        keys = [base+x for x in ("m01.arc", "m01a01.arc")]
        source = [game.base.get(k) for k in keys]
        if title == project["Title"]:
            check([sha(d) for d in source]==[project["SharedSha"], project["VisualSha"]], "origin archives")
        target = ("load/mods/" if info["target"]=="Azahar" else "luma/titles/")+title+"/romfs/"
        with zipfile.ZipFile(archive) as z:
            check(z.namelist()==[target+k for k in keys], "ZIP target paths")
            packaged = [z.read(target+k) for k in keys]
        check([sha(d) for d in packaged]==[row["mainSha256"], row["areaSha256"]], "paired hashes")
        original = inputs[region] = members(source)
        actual = outputs[region] = members(packaged)
        check(signature(original)==GEOMETRY, "input geometry")
        projection = check_projection(original, actual, project)
        overlap = verify_overlap.verify(original,actual)
        if "GroundCam" in manifest["checks"]:
            for layer,field in (("g00","GroundCam"),("model","ModelCam"),("g00-shell","ShellCam")):
                measured = overlap[layer]
                saved = manifest["checks"][field]
                check(saved["Samples"]==measured["corner_occurrences"], "cam overlap corner count")
                check(abs(saved["MinEditedGap"]-measured.get("min_abs_corner_gap",0))<0.0005, "cam overlap gap")
        result = patch.run(folder, sample=False)
        check(result["members"]["m01a01d-a-g00"]["vertices"] == info["ground"] == len(project["Edits"]) and
              result["members"]["m01a01d"]["vertices"] == info["visual"] and
              result["members"].get("m01a01d-a-g00-shell", {"vertices": 0})["vertices"] == info["shell"],
              "deformation counts")
        checks[region] = dict(zip=row["sha256"], projection=projection, result=result, overlap=overlap)
    check(inputs["USA"]==inputs["EUR"] and outputs["USA"]==outputs["EUR"], "western equivalence")
    after = {signature(o) for o in outputs.values()}
    check(len(after)==1 and GEOMETRY not in after, "matching changed geometry")
    overlap = {key:row.pop("overlap") for key,row in checks.items()}
    check(overlap["JPN"]==overlap["USA"]==overlap["EUR"], "regional overlap measurements")
    preserved = {}
    for key in ["m01a01d"]+["m01a01d-a-"+k for k in LAYERS]:
        jp, us = inputs["JPN"][key], inputs["USA"][key]
        check(len(jp)==len(us), "regional size")
        different = [i for i, (x,y) in enumerate(zip(jp, us)) if x!=y]
        check(all(outputs[r][key][i]==inputs[r][key][i] for r in TITLES for i in different), "per-title bytes")
        preserved[key] = len(different)
    return dict(target=info["target"], author=info["originTitle"], edit=intent(project),
                source_geometry=GEOMETRY, result_geometry=after.pop(),
                overlap=overlap["JPN"],
                preserved_regional_byte_positions=preserved, checks=checks)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sets", nargs="+", type=Path)
    print(json.dumps([verify(folder) for folder in parser.parse_args().sets], indent=2))
