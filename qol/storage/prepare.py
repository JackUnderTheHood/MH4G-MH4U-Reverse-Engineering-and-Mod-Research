"""Prepare an isolated source comparison. This never builds or installs a plugin."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOOKS = ROOT / "equipment/layered-equipment/linked-sets"
sys.path[:0] = [str(p) for p in (ROOT / "tools", HERE / "items", HERE / "sets", LOOKS)]
import assemble
import bind
import impact
import menu7
import menu25
import merged_menu
import relic
from stage import Sources, require

REGIONS = ("jpn", "usa", "eur")
STORAGE = "118683b9ad0ddbcb5f35561a904be86bba17cce576a022a1031126973104cb20"


def text(p):
    return p.read_text(encoding="utf8")


def once(value, old, new):
    require(value.count(old) == 1, "Changed or repeated anchor " + old[:70])
    return value.replace(old, new)


def storage():
    result = assemble.compose(text(HERE / "items/storage.template.inc"), LOOKS)
    for key in ("gear", "smith", "talisman"):
        result = once(result, "@" + key.upper() + "@", text(HERE / "gear" / (key + ".inc")).strip())
    require(hashlib.sha256(result.encode()).hexdigest() == STORAGE, "Storage source identity")
    return result


def records(p):
    return csv.DictReader(text(p).splitlines(), delimiter="\t")


def locations(region):
    result = {}
    for group, page in (("qol", ("08-item-storage.md", "09-gear-storage.md", "10-equipment-sets.md")),
                        ("appearance", ("linked-sets.md",))):
        for row in records(ROOT / "knowledge-base/research" / group / "findings.tsv"):
            if row["kind"] == "hook" and row["page"] in page:
                name = row["label"]
                require(name not in result, "Duplicate storage callback")
                result[name] = int(row[region], 16)
    verify_sites(region, result)
    return result


def verify_sites(region, sites):
    gate, weapons = relic.SITES[region][1:3]
    expected = {"LayerGlowGate": gate, **{"LayerGlowPre"+str(n): x-24 for n, x in enumerate(weapons[:3])}}
    labels = set(re.findall(r"case 0x([0-9a-f]{6}):", storage()))
    require(len(labels) == 111 and set(sites) == set(expected) | {"Store"+k.upper()+"Hook" for k in labels},
            "Unexpected storage site set")
    require(all(sites[name] == pc for name, pc in expected.items()), "Wrong material region")
    old = impact.hooks(region, "r2v128")
    require(not set(sites).intersection(row[2] for row in old), "Reused historical hook")
    for addr in sites.values():
        require(addr % 4 == 0 and addr >= 0x100000, "Invalid ARM address")
        require(all(abs(addr - int(row[0], 16)) >= 8 for row in old), "Historical site collision")
    order = sorted(sites.values())
    require(all(b-a >= 8 for a, b in zip(order, order[1:])), "New hooks overlap")


def scoped_source(region, raw, sites):
    target = json.loads(text(ROOT / "catalog/targets.json"))[region]
    require(hashlib.sha256(raw).hexdigest() == target["code_sha256"], "Wrong update image")
    addr = {name[5:11].lower(): pc for name, pc in sites.items() if name.startswith("Store")}
    for row in records(HERE / "calls.tsv"):
        require(row["key"] not in addr, "Call key collision")
        addr[row["key"]] = int(row[region], 16)
    require(addr["c01698"] == addr["c01684"]+0x14 and addr["c01e20"] == addr["c01684"]+0x79c,
            "Unexpected validator layout")
    code = storage()
    for key, number in {
        "LOAD_RETURN": addr["2a8110"]+4, "SAVE_RETURN": addr["2a4c28"]+4,
        "REGIONAL_SET_VALIDATOR": addr["c01684"], "REGIONAL_BOX_INSERT": addr["c03148"],
        "NATIVE_GEAR_PICK": addr["a59478"], "GEAR_COUNT_RETURN": addr["ad3af0"]+4,
        "RELIC_CHECK": relic.dest(raw, addr["9e34fc"]), "TAKE_MATERIAL": addr["c00cec"]
    }.items():
        code = code.replace(key, hex(number))
    return re.sub(r"FROM_([0-9a-f]{6})", lambda m: hex(addr[m[1]]+4), code)


# These keys identify callbacks in the common dispatcher, irrespective of region.
FIRST = set("""c03148 c08a20 c003fc c033ac c033d8 c07aa0 c093d8 c07b8c c01e20 c05670 c05718
a454e8 a599e0 c04e18 a3f22c 5882e0 a1ce74 9b3bd0 a5d7c0 a3eb98 a44af4 a5a254 a4fca4 c07a54
c0a820 996ba8 99ded0 a831ac c00cec c02cec 9cca24 9cce3c a8a9ec a83b34 9e34dc""".split())
RETURN = set("c03148 c003fc c033ac c033d8 c093d8 c07b8c a3eb98 a44af4 c07a54 c0a820".split())


def wrappers(sites, raw):
    asm = [".text", ".arm", ".align 2"]
    declarations = ['extern "C" { extern unsigned BoxReady120;']
    rows = []
    for name, pc in sites.items():
        if not name.startswith("Store"):
            continue
        key = name[5:11].lower()
        word = relic.word(raw, pc)
        require(word >> 28 == 14 and (word >> 25) & 7 != 5, "Unsupported displaced instruction")
        saved = f".word {word:#x}"
        if word & 0xff7f0000 == 0xe51f0000:
            displacement = (word & 4095) * (1 if word & 0x800000 else -1)
            value = relic.word(raw, pc+8+displacement)
            saved = f"ldr r{word>>12&15}, ={value:#x}"
        back = f"ldr pc, ={pc+4:#x}"
        declarations.append(f"void {name}();")
        rows.append(f"        {{{pc:#x},{word:#x},{name}}},")
        asm.append("entry "+name)
        if key not in FIRST:
            asm.append(saved)
        asm.extend(["save_frame", "add r0, sp, #72", "ldr r1, =0x"+key, "mov r4, sp",
                    "bic sp, sp, #7", "bl BoxPolicy", "mov sp, r4"])
        if key in RETURN or key == "c01e20":
            asm.extend(["cmp r0, #0", "beq 1f", "restore_frame"])
            asm.extend(["bx lr"] if key in RETURN else ["cmp r0, #120", back])
            asm.append("1:")
        asm.append("restore_frame")
        if key in FIRST:
            asm.append(saved)
        asm.extend([back, ".ltorg"])
    require(len(rows) == 111, "Incomplete dispatcher")
    body = """}
static void InstallExpansion() {
    if(BoxReady120 || !cabinetReady || !fittingReady)return;
    static CTRPluginFramework::Hook hooks[111];
    struct Gate { unsigned at,word; void(*fn)(); };
    static const Gate table[]={
%s
    };
    for(const auto& g:table)if(!SharedAdapter::NativeWord(g.at,g.word))return;
    unsigned i=0;
    for(const auto& g:table){
        if(!SharedAdapter::AttachReplay(hooks[i],g.at,g.word,reinterpret_cast<unsigned>(g.fn))){
            while(i)hooks[--i].Disable();
            return;
        }
        ++i;
    }
    BoxReady120=1;
}
""" % "\n".join(rows)
    return "\n".join(declarations)+"\n"+body, "\n".join(asm)+"\n"


def file_api(t, decl):
    names = "".join(line for line in t.splitlines(True) if "-outfits-v2-" in line)
    require(names.count(".bin") == 3, "Missing character filenames")
    t = once(t, names, names + names.replace("-outfits-v2-", "-box120-") + names.replace("-outfits-v2-", "-gear30-"))
    t = once(t, "code >= 6", "code >= 10")
    t = once(t, "bytes!=39568 : bytes!=5164",
             "bytes!=39568 : code<6 ? bytes!=5164 : code<8 ? bytes!=18216 : bytes!=59248")
    t = once(t, "static void InstallCabinet() {", decl+"static void InstallCabinet() {")
    t = once(t, "if (cabinetReady) return;", "if (cabinetReady) { InstallExpansion();return; }")
    return once(t, ")) cabinetReady=1;", ")) cabinetReady=1;\n    InstallExpansion();")


def rewards(t):
    require("BoxRewardBegin" not in t and "BoxRewardEnd" not in t, "Existing reward adapter")
    loop = "    for (unsigned i=0;i<48;++i) any |= send(p,save,first+4*i);"
    ptr = "reinterpret_cast<unsigned char*>(save)"
    t = once(t, loop, f"    const bool extended=BoxRewardBegin({ptr});\n"+loop+f"\n    if(extended)BoxRewardEnd({ptr});")
    return once(t, "static bool send(u32 p", 'extern "C" bool BoxRewardBegin(unsigned char*);\n'
                'extern "C" void BoxRewardEnd(unsigned char*);\nstatic bool send(u32 p')


def menu(t, region):
    return menu25.update(menu7.update(t, region), region)


def prepare(region, raw, target, config):
    """Emit just the source units touched by the two features, for offline inspection."""
    require(__debug__, "Run without -O to keep source assertions active")
    require(not target.resolve().is_relative_to(ROOT) and not target.exists(), "Choose a fresh external directory")
    sites = locations(region)
    extension = scoped_source(region, raw, sites)
    decl, asm = wrappers(sites, raw)
    vault = Path(config["inputs"])
    language = Path(config["pinyin"]) if region == "jpn" and config.get("pinyin") else None
    require(vault.is_absolute() and (not language or language.is_absolute()), "Use absolute private paths")
    files, missing = Sources().resolve("r2v128-"+region, vault, language)
    require(not missing, "Incomplete local source inputs")
    jp = region == "jpn"
    catalog = "menu.cpp" if jp else "box.hpp"
    start = "start_menu.hpp" if jp else "start.inc"
    names = {catalog, start, "q20_q21.inc", "hooks.S", "wardrobe.hpp", "transmog_file.hpp"}
    if not jp:
        names.update(["equipment.inc", "valor_box.inc", "grid_layout.inc", "visual.inc"])
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        folder = Path(work)
        for name in names:
            source = files["source/"+name].decode("utf8").replace("\r\n", "\n")
            if name == catalog:
                source = bind.apply(source, extension, once, re)
            elif name == start:
                source = menu(source, region)
            elif name == "q20_q21.inc":
                source = rewards(source)
            elif name == "transmog_file.hpp":
                source = file_api(source, decl)
            elif name == "hooks.S":
                source += "\n"+asm
            (folder/name).write_bytes(source.encode())
        merged_menu.apply(folder, region)
        actual = {pc: key for key, pc in sites.items() if key.startswith("Store")}
        relic.apply(folder, region, raw, actual)
        require(actual == {pc: key for key, pc in sites.items()}, "Different component hooks")
        require(all("FROM_" not in text(folder/n) and "@styles@" not in text(folder/n) and "@JP:" not in text(folder/n) for n in names),
                "Unresolved storage substitutions")
        target.mkdir()
        for name in sorted(names):
            with (target/name).open("xb") as stream:
                stream.write(text(folder/name).encode())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region", required=True, choices=REGIONS)
    p.add_argument("--config", type=Path, help="Private input configuration for the clean r2v128 sources")
    p.add_argument("--out", type=Path, help="New external directory for source comparison only")
    a = p.parse_args()
    if not __debug__ or bool(a.config) != bool(a.out):
        p.error("Keep assertions enabled and supply --config and --out together")
    sites = locations(a.region)
    print(a.region, len(sites), "component sites. Historical hook bank unchanged.")
    if a.config:
        cfg = json.loads(text(a.config))
        image = Path(cfg["code"][a.region])
        require(image.is_absolute(), "Use an absolute update path")
        prepare(a.region, image.read_bytes(), a.out, cfg)
        print("Comparison units only. No SDK, loader, binary or installation.")


if __name__ == "__main__":
    main()
