"""Load the public research records. Keep address placement separate from role evidence."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
import re

import native_index as ni
from native_index import ROOT, STRUCTURE, address, function_key, require

TOPICS = (
    "Game Architecture", "Native Functions", "Memory Structures", "Player Systems",
    "Weapon Systems", "Combat and Damage", "Guard and Evasion", "Motion and Animation",
    "Collision and Hit Detection", "Monster AI", "Equipment and Appearance", "Items and Inventory",
    "Quest Systems", "Terrain and Collision", "Rendering and Graphics", "Effect Systems",
    "Audio Systems", "HUD and User Interface", "Input and Controls", "Save Data and Persistence",
    "Regional Differences", "Plugin and Runtime Architecture", "File Formats and Resources",
    "Research Tools and Validation", "Open Questions and Disproved Hypotheses",
)
COMPONENTS = {
    "01": "Fast Morph Slash GP", "02": "Charged Double Slash GP", "03": "Valor Charge Blade",
    "04": "Weapon Honing Life", "05": "Quality of Life", "06": "Layered Equipment",
    "07": "Terrain Editor", "08": "Flattened Terrain", "09": "Damage Display",
    "10": "Reverse Engineering Knowledge Base",
}
# Study series can span several components. A tag is a reading route, not a dependency.
SERIES = {
    "field_checks": ("03 05 06 08 09 10", "02 03 09 11 12 13 14 15 16 18 19 20 21 23 24 25"),
    "system_instances": ("10", "01 02 04 10 13 21 23 24"),
    "class_factory": ("10", "01 02 03 21"),
    "type_catalog": ("10", "01 02 03 21"),
    "item_bar": ("05 09 10", "03 04 12 15 18 21"),
    "frame_dispatch": ("05 07 09 10", "02 03 04 06 12 18 22"),
    "tool_awards": ("05 10", "03 04 11 12 13 17 18"),
    "sharpness_hud": ("05 09 10", "03 05 12 17 18"),
    "cue_events": ("03 05 06 10", "03 04 17 22"),
    "audio_publish": ("03 05 06 10", "03 17"),
    "actor_audio": ("03 05 06 10", "03 16 17"),
    "wystone_init": ("05 09 10", "03 04 05 11 12 16 17 18"),
    "item_grid": ("05 09 10", "02 03 12 13 15 18 19 21"),
    "ammo_hud": ("05 09 10", "02 03 04 05 06 11 12 18 21"),
    "weapon_hud": ("05 09 10", "02 03 04 05 12 15 18 21"),
    "battle_hud": ("05 07 09 10", "02 03 04 12 15 18 22"),
    "buttons": ("01 02 03 04 10", "02 04 05 07 13 19 21"),
    "root_motion": ("01 02 03 05 08 10", "02 04 08 14 23"),
    "companions": ("09 10", "02 03 06 08 09 13 21"),
    "palico": ("04 09 10", "02 03 06 09"),
    "discharge": ("02 03 04 09", "02 05 06 07 16 18"),
    "bursts": ("02 04 09", "02 05 06 16 18"),
    "ordnance": ("02 04 09", "02 05 06 16 18"),
    "envelopes": ("02 03 04", "02 03 08 16 18"),
    "cadence": ("02 03 04", "02 03 05 08 16"),
    "lighting": ("02 03 04 10", "02 03 08 16 18"),
    "tints": ("02 03 04", "02 03 08 16 18"),
    "particles": ("02 03 04 10", "02 03 08 15 16 18"),
    "keyframes": ("02 03 04 10", "02 03 05 08 12 16 18"),
    "basis": ("02 03 04 10", "02 03 05 08 12 15 16 18"),
    "textures": ("04 09 10", "02 03 15 18 21 23"),
    "packets": ("04 09 10", "02 03 15 16 18"),
    "registry": ("04 09 10", "02 03 15 16 18 23"),
    "eligibility": ("02 03 04 09", "02 03 04 05 06 07 09 16 17"),
    "preview": ("04 05 07 10", "02 03 04 11 15 18 19"),
    "coordinates": ("03 05 07 10", "02 03 15 16 21 23"),
    "curves": ("01 02 03 04 05 07 10", "02 03 05 07 08 11 21 23 25"),
    "timelines": ("05 07 09 10", "02 03 15 16 18 22"),
    "panels": ("05 07 09 10", "02 03 15 16 18 22"),
    "hudpool": ("05 07 09 10", "02 03 15 16 18 22"),
    "typeset": ("05 07 09 10", "02 03 15 16 18 22"),
    "notebook": ("05 07 09 10", "02 03 09 15 18"),
    "lexicon": ("05 07 09 10", "02 03 11 15 18"),
    "aftermath": ("05 09 10", "02 03 09 10 13"),
    "signals": ("05 09 10", "02 03 09 10"),
    "birth": ("05 09 10", "02 03 09 10"),
    "sensing": ("05 07 10", "03 09 10 14"),
    "routing": ("05 09 10", "03 06 09 10"),
    "decisions": ("05 09 10", "03 06 09 10"),
    "lifecycle": ("05 10", "03 09 10"),
    "partners": ("05 10", "03 09 10"),
    "inventory": ("05 10", "03 04 05 06 10 12 13 16 18 19 20"),
    "honing": ("04 06 10", "05 11"),
    "apparel": ("06 10", "03 11 15"),
    "sound": ("01 02 03 06 10", "05 07 16 17 21"),
    "movement": ("01 02 03 05 10", "03 04 05 06 07 08 09 12 14 19"),
    "rewards": ("05 09 10", "03 04 10 12 13 18 19 20 21"),
    "controls": ("01 02 03 05 10", "02 03 04 05 12 19"),
    "launch": ("01 02 03 04 05 06 08 09 10", "21 22"),
    "recipes": ("05 10", "12 18 22"),
    "keyboard": ("06 10", "11 18 19"),
    "digits": ("09 10", "06 15"),
    "projections": ("03 09 10", "15"),
    "combiner": ("03 09 10", "15"),
    "drawing": ("03 09 10", "15"),
    "letters": ("03 09 10", "18"),
    "filters": ("03 09 10", "15"),
    "screens": ("03 09 10", "15 18"),
    "optics": ("01 02 03 10", "15 16"),
    "mounts": ("03 04 05 10", "16"),
    "dependencies": ("03 04 05 09 10", "16"),
    "generators": ("03 04 05 09 10", "16"),
    "owners": ("02 03 04 05 09 10", "16"),
    "effects": ("04 05 09 10", "06"),
    "projectiles": ("05 09 10", "06"),
    "ailments": ("09 10", "06 10"),
    "impacts": ("04 09 10", "06 09"),
    "contacts": ("01 02 04 09 10", "09"),
    "notes": ("10", "03 15 18"),
    "timing": ("04 09 10", "03 15 18"),
    "placements": ("07 08 10", "10"),
    "exits": ("05 10", "10"),
    "families": ("10", "10"),
    "vitality": ("09 10", "06 10"),
    "ecology": ("10", "10"),
    "scores": ("09 10", "10"),
    "selection": ("10", "10"),
    "reviews": ("09 10", "24"),
    "programs": ("10", "10"),
    "motion": ("10", "08"),
    "quests": ("10", "13"),
    "layouts": ("10", "03"),
    "hunters": ("10", "03"),
    "file-types": ("10", "23"),
    "extensions": ("10", "23"),
    "regions": ("10", "02 21"),
    "history": ("10", "02"),
    "operations": ("10", "02"),
    "native": ("10", "02"),
    "guard": ("01 02", "05 07 09"), "valor": ("03", "04 05"),
    "life": ("04", "05 06"), "qol": ("05", ""), "appearance": ("06", "11"),
    "maps": ("07 08", "14"), "damage": ("09", "06"), "monsters": ("10", "10"),
    "ring": ("01 02 03", "16"), "adapter": ("10", "01 22"),
    "display": ("10", "15 18"), "renderer": ("09 10", "15 18"),
    "resources": ("10", "23"), "methods": ("10", "24"),
    "recovery": ("09", "15 18 22 24"), "performance": ("09", "15 18 22 24"),
}
OWNER = {
    "qol": "05", "cb-valor": "03", "layered-equipment": "06", "cb-gp-shared": "01 02",
    "damage-display": "09", "honing-life": "04", "shared-adapter": "10", "flattened-terrain": "08",
}
CLASSIC = {
    "charge-blade": ("01 02 03", "05"), "component-bridges": ("10", "01 24"),
    "damage-resolution": ("04 09", "06"), "honing-life": ("04", "05 06"),
    "monster-ai": ("10", "10"), "native-infrastructure": ("10", "01"),
    "open-research": ("10", "25"), "rendering": ("09 10", "15"),
}
METHODS = {
    "SA": "Static Analysis", "NF": "Native Function Analysis", "AR": "Offline ARM Replay",
    "RA": "Resource Analysis", "RO": "Runtime Observation", "AZ": "Azahar Testing",
    "HW": "Luma3DS Hardware Testing", "UR": "User-Reported Observation",
    "OF": "Other Offline Validation", "RE": "Report Review",
}
# These are search hints. The exact wording and scope of each finding take precedence.
HINTS = {
    "01": r"\b(?:abi|architecture|loader|boot|heap|dispatch table|scheduler)\b",
    "02": r"\b(?:function|callee|caller|wrapper|vtable|dispatch)\b",
    "03": r"\b(?:field|pointer|struct|offset|array|buffer|owner|stride)\b",
    "04": r"\b(?:player|hunter|stamina|movement|run|sheath|drink|heal\w*|sprint)\b",
    "05": r"\b(?:weapon|sword|axe|phial|honing|charge blade|sharpness|whetstone|kinsect|art[s]?)\b",
    "06": r"\b(?:damage|hp|phial|critical|hitzone|attack|weakness|combat|accumulator|recoil|healing)\b",
    "07": r"\b(?:gp|guard|guarding|guarded hit|evad\w*|evasion|dodge|blockstun|knockback|roll|readiness)\b",
    "08": r"\b(?:motion|animation|bone|pose|skeleton|timing|clip|ean|root motion)\b",
    "09": r"\b(?:collision|hitbox|contact|hurtbox|hit test|hdp|hts|hit records?|single-shape|shape directory|hit detection|overlap|projectile|hitstop)\b",
    "10": r"\b(?:monster|ai|aggro|ecology|wyvern|species|departure|despawn|perception)\b",
    "11": r"\b(?:appearance|equip\w*|layered|armor|outfit|smithy|transmog|upgrade|kinsect|gender)\b",
    "12": r"\b(?:item[s]?|inventory|gather\w*|reward[s]?|sharpen\w*|consum\w*|pouch|supply)\b",
    "13": r"\b(?:quest[s]?|guild|reward[s]?|caravan|expedition|subquest|hub|arena quest)\b",
    "14": r"\b(?:terrain|room|climb\w*|mesh|ground|wall|spawn|steppe|slope|area change|flatten\w*)\b",
    "15": r"\b(?:render\w*|draw\w*|shader|gpu|texture|brightness|material|stereo|pixel[s]?|atlas|uv|lighting)\b",
    "16": r"\b(?:efl|effect[s]?|particle[s]?|ring|vfx|emitter|glow|trail|spark[s]?)\b",
    "17": r"\b(?:sound|audio|sfx|voice|cwav|sound bank|soundbank|mixer|dsp|ndsp|volume)\b",
    "18": r"\b(?:hud|ui|menu|map|overlay|display|screen|font|text|glyph|ribbon|dialog|preview|panel)\b",
    "19": r"\b(?:input|button|chord|d-pad|touch|controls|keypad|typing|keyboard|pinyin|stick|cancel command|down plus x|q18|r3 target)\b",
    "20": r"\b(?:persist\w*|save[s]?|savedata|serializ\w*|storage|restore|checksum|savegame)\b",
    "21": r"\b(?:regional|region[s]?|western|porting|locali[sz]\w*)\b",
    "22": r"\b(?:ctrpf|3gx|cro|plugin|hook|luma\w*|loader|adapter|r2|r3|r4|register[s]?|trampoline)\b",
    "23": r"\b(?:format|resource[s]?|arc|file[s]?|asset[s]?|archive|parser|pack[ei]\w*|codec|binary)\b",
    "24": r"\b(?:verif\w*|test[s]?|replay|experiment|regression|collector|validator|audit|fixture|counterexample)\b",
    "25": r"\b(?:disprov\w*|reject\w*|unknown|counterexample|unresolved|retract\w*|withdraw\w*|supersed\w*)\b",
}
HINTS = {k: re.compile(v, re.I) for k, v in HINTS.items()}
FINDING = "id kind label grade scope method jpn usa eur object offset type claim limits sources page"
SOURCE = "id project label sha256"
ROLES = set("regional function entry block hook data virtual pointer object field table mechanism format "
            "experiment correction tool unresolved overlay".split())
CODE = {"function", "entry", "block", "hook", "virtual", "entry_in_range", "read", "write", "review"}
HEX = re.compile(r"0x[0-9a-fA-F]{6,8}")
HASH = re.compile(r"[a-f0-9]{64}")
KEY = re.compile(r"[A-Za-z0-9_.:-]+")
REGIONS = ("jpn", "usa", "eur")


def many(s):
    return [v for v in s.split(";") if v]


def strict(path, schema=None):
    """Read literal cells, preserving embedded quotes and rejecting short rows."""
    head = None
    with path.open(encoding="utf8", newline="") as f:
        for n, line in enumerate(f, 1):
            require(line.endswith("\n") and "\x00" not in line, f"Invalid line {path}:{n}")
            values = line.rstrip("\r\n").split("\t")
            if n == 1:
                head = values
                require(len(head) == len(set(head)) and all(head), f"Invalid columns in {path}")
                require(not schema or head == schema.split(), f"Header mismatch in {path}")
            else:
                require(len(values) == len(head), f"Bad columns {path}:{n}")
                yield dict(zip(head, values))
    require(head, f"Missing header in {path}")


def local(path):
    p = PurePosixPath(path)
    require(not p.is_absolute() and ".." not in p.parts and "\\" not in path and ":" not in path
            and str(p) == path and (ROOT / p).is_file(), f"Missing or nonlocal file {path}")
    return path


def hints(text):
    text = text.replace("_", " ")
    return {k for k, pattern in HINTS.items() if pattern.search(text)}


def catalog_methods(heading):
    # These are the original catalog classifications. Device attributions
    # come from the reviewed platform ledger even for a hardware observation.
    return {
        "static/documentary": {"SA", "RE"}, "offline/static": {"OF", "SA"},
        "runtime/observation": {"RO"}, "archived/mixed": {"RE"},
        "design/specification": {"RE"}, "hardware observation": {"RO"},
    }[heading]


def finding_methods(series):
    path = ROOT / "validation" / "methods" / (series + ".tsv")
    for row in strict(path, "id methods"):
        methods = many(row["methods"])
        require(methods and methods == sorted(set(methods)) and
                set(methods) <= METHODS.keys() - {"AZ", "HW"}, f"Bad methods in {path}: {row['id']}")
        yield row["id"], methods


@dataclass
class Item:
    key: str
    kind: str
    title: str
    grade: str
    path: str
    values: dict
    components: set = field(default_factory=set)
    topics: set = field(default_factory=set)
    methods: set = field(default_factory=set)


class Atlas:
    def __init__(self):
        self.native = list(ni.lines(STRUCTURE, "inventory"))
        self.bounds = ni.Boundaries(ni.basic(r) for r in self.native)
        self.items = {}
        self.sites = set()
        self.fields = set()
        self.edges = set()
        self.names = {}
        self.name_review = {}
        self.samples = defaultdict(set)
        self.sources = defaultdict(set)
        self.owners = defaultdict(set)
        self.by_site = defaultdict(set)
        self.pages = {}
        self.pages_by_id = {}

    def add(self, row, kind, label, path, components="10", topics="", grade="", key=None):
        key = key or row["id"]
        require(KEY.fullmatch(key) and key.casefold() not in self.used, f"Invalid or repeated ID {key}")
        require(grade in ("", "A", "B", "C", "U", "X") and label.strip(), f"Bad claim {key}")
        item = Item(key, kind, label, grade, path, row, set(components.split()), set(topics.split()))
        if grade in {"C", "U", "X"} or kind in {"correction", "unresolved"}:
            item.topics.add("25")
        self.items[key] = item
        self.used.add(key.casefold())
        return item

    def link(self, a, b, relation):
        if a != b:
            self.edges.add((a, b, relation))

    def site(self, key, region, literal, role):
        if not literal:
            return
        require(region in REGIONS and HEX.fullmatch(literal), f"Bad address {key}: {literal!r}")
        addr = int(literal, 16)
        require(addr != 0, f"Null address {key}")
        owner = self.bounds.owner(addr) if region == "jpn" and role in CODE else None
        placement = "unassigned"
        if owner:
            placement = "start" if self.bounds.low[owner-1] == addr else "inside"
            if role == "entry" and placement == "inside":
                role = "entry_in_range"
        elif region == "jpn" and role == "review" and addr in self.bounds.exact:
            # A review of the inverted final record is keyed to its recorded
            # start. No byte in an invalid range acquires an instruction owner.
            owner = self.bounds.exact[addr]
            require(self.bounds.high[owner-1] < addr, f"Unexpected boundary review {key}")
            placement = "identity_only"
        self.sites.add((key, region, addr, role, owner, placement))
        self.by_site[region, addr].add(key)
        if owner:
            self.owners[owner].add(key)
            self.items[key].topics.add("02")
            if role != "review":
                self.samples[owner].add(key)
        return owner

    def layout(self, key, obj, loc, storage):
        if not obj and not loc:
            return
        # Keep compound expressions intact. Only index an unambiguous byte offset.
        match = re.fullmatch(r"(?:event|SP|owner|source_record|monster_state|input|r[0-9]+)?\+(0x[0-9a-fA-F]+)", loc)
        if loc == "resolver-local [sp+0x24]":
            match = re.fullmatch(r"resolver-local \[sp\+(0x24)\]", loc)
        off = int(match[1], 16) if match else None
        # The legacy location prints both steps of a pointer chain. Search by the
        # second displacement from the body and retain the original expression.
        if key in {"mh4.field.player.current_hp", "mh4.field.player.maximum_hp"}:
            require(loc in {"+0xE30+0x34C", "+0xE30+0x34E"}, "Unexpected hunter HP path")
            off = int(loc.rsplit("+", 1)[1], 16)
            obj = "PlayerBody"
        self.fields.add((key, obj, off, loc, storage))
        self.items[key].topics.add("03")

    def status(self, index):
        """Only a reviewed exact entry can receive a preferred functional name."""
        if index in self.names:
            return "confirmed"
        if any(self.items[k].grade in {"A", "B"} for k in self.samples.get(index, ())):
            return "partial"
        return "unknown"

    def finish(self):
        for item in self.items.values():
            require(item.components <= COMPONENTS.keys(), f"Bad component {item.key}")
            require(item.topics and all(f"{int(x):02d}" == x and 1 <= int(x) <= len(TOPICS)
                                       for x in item.topics), f"Bad subject {item.key}")
        for a, b, rel in sorted(self.edges):
            require(a in self.items and b in self.items and rel, f"Dangling edge {a} {rel} {b}")


def read_native():
    world = Atlas()
    world.used = {r[0].casefold() for r in world.native}
    return world


MAPPING_ROLE = {
    "map.body.helper": "entry", "map.life.damage_accumulator": "function",
    "map.life.native_apply": "hook", "map.life.native_entry": "block",
    "map.life.update_hook": "hook", "map.presentation.timer_storage": "data",
    "map.cb.shared_cave": "overlay", "map.cb.charge_init": "hook",
    "map.cb.fast_contact": "hook", "map.cb.gp_window": "hook",
    "map.source.type11": "data", "map.source.type1c": "data", "map.source.type3": "data",
}


def legacy(w, catalog):
    extras = {}
    for name in ("functions/contracts", "objects/layouts", "fields/access", "regional/methods"):
        rows = list(strict(ROOT / (name + ".tsv")))
        for row in rows:
            require(row["id"] not in extras, "Duplicate historical projection")
            extras[row["id"]] = row
    for group, rows in catalog.items():
        for row in rows:
            key = row["id"]
            record = {**row, **extras.pop(key, {})}
            comps, topics = set(), set()
            for slug in many(row["topic"]):
                c, t = CLASSIC[slug]
                comps.update(c.split())
                topics.update(t.split())
            label = row.get("label", row.get("target_id", ""))
            path = row.get("page", "indexes/" + group + ".tsv")
            item = w.add(record, group, label, local(path), " ".join(comps), " ".join(topics), row["grade"])
            item.topics.update(hints(label))
            for ref in many(row.get("evidence_ids", "")):
                w.link(key, ref, "evidence")
            if group == "fields":
                w.layout(key, row["object_id"], row["location"], row["storage"])
                w.link(key, row["object_id"], "member")
            elif group == "objects":
                item.topics.add("03")
            elif group == "functions":
                item.topics.add("02")
            elif group == "events":
                for v in many(row["producer_move_ids"]):
                    w.link(key, v, "produced by")
            elif group == "evidence":
                item.methods.update(catalog_methods(row["evidence_class"]))
                for v in many(row["related_ids"]):
                    w.link(key, v, "discusses")
            elif group == "regional":
                item.topics.add("21")
                item.values["role"] = MAPPING_ROLE[key]
                w.link(key, row["target_id"], "regional identity")
                for reg in REGIONS:
                    w.site(key, reg, row[reg + ("_v12_alias" if reg == "jpn" else "_v11_alias")], MAPPING_ROLE[key])
    require(not extras, "Unknown extension in legacy tables")
    for row in strict(STRUCTURE / "associations.tsv"):
        key = row["id"]
        w.items[key].values.setdefault("placements", []).append(row)
        owner = w.site(key, "jpn", row["site"], row["role"])
        require((function_key(owner) if owner else "") == row["native_id"], f"Wrong association {key}")
    for row in catalog["fields"]:
        key = row["id"]
        for col, role in (("readers", "read"), ("writers", "write")):
            text = w.items[key].values[col]
            for other in re.findall(r"mh4\.fn\.[a-zA-Z0-9_.]+", text):
                if other.rstrip(".") in w.items:
                    w.link(key, other.rstrip("."), role)
            # The AI access ledger uses bare six-digit hex sites. Do not parse prose or sizes as sites.
            if key.startswith("mh4.field.ai."):
                for value in re.split(r"[;, /]+", text):
                    if re.fullmatch(r"[0-9A-F]{6}", value) and int(value, 16) in w.bounds.exact:
                        w.site(key, "jpn", "0x00" + value, role)
    path = "regional/symbols.tsv"
    for row in strict(ROOT / path):
        parent = w.items[row["target_id"]]
        item = w.add(row, "alias", row["name"], path, " ".join(parent.components), "21", row["grade"])
        item.topics.update(parent.topics)
        w.site(item.key, row["region"].lower(), row["address"], "alias")
        w.link(item.key, parent.key, "historic name")
        for ref in many(row["evidence_ids"]):
            w.link(item.key, ref, "evidence")
    path = "regional/hook-map.tsv"
    for row in strict(ROOT / path):
        item = w.add(row, "port", row["owner"], path, OWNER[row["component"]], "21 22")
        item.topics.update(hints(row["owner"] + " " + row["phase"]))
        item.methods.add("SA")
        for reg in REGIONS:
            w.site(item.key, reg, row[reg], "hook")


# Keep the type of the claim separate from the meaning of a cited location.
# Only these named observations refer to code. An offset, literal or object
# in the middle of a recorded extent is insufficient to infer a function.
SPECIAL_SITES = {
    "read": "LF017 TF074 TF144",
    "write": "GF005 LF003 LF041 MF048 MF092 XF071 XF076",
    "hook": "GF181",
    "block": ("HF049 IF060 IF061 IF062 IF063 IF064 IF065 IF066 IF067 IF099 IF116 "
              "IF124 IF151 IF152 IF159 IF167 IF176 IF194 TF180 XF029 XF070 CF061"),
    "review": ("GF015 GF018 GF043 GF076 GF107 GF108 GF112 GF179 GF186 IF068 IF166 "
               "VF046 VF047 VF048 VF073 TF039 TF060 XF003 XF004 XF012 XF013 XF014 XF019 XF020 XF021 XF028 "
               "XF030 XF031 XF034 XF037 XF042 XF045 XF048 XF050 XF051 XF059 XF068 XF073 XF074 CF013 CF099 CF109"),
    "overlay": "LF154 LF174",
    "data": "GF141 LF084 HF021 TF151",
    "experiment_site": "DF275 GF133",
    "historical_pointer": "GF020",
}
PLACEMENT = {k: rule for rule, group in SPECIAL_SITES.items() for k in group.split()}


def location_role(w, row, region):
    role = PLACEMENT.get(row["id"], row["kind"])
    if role in {"table", "object"}:
        return "data"
    if role in {"entry", "function", "regional"}:
        pc = int(row[region], 16)
        if region == "jpn" and pc not in w.bounds.exact and w.bounds.owner(pc):
            return "entry_in_range"
        return "entry"
    return role


def findings(w, folder):
    series = folder.name
    comps, topics = SERIES[series]
    sources = {}
    base = "research/" + series + "/"
    for row in strict(folder / "sources.tsv", SOURCE):
        key = row["id"]
        require(re.fullmatch(r"[A-Z]+S[0-9]{3,5}", key) and HASH.fullmatch(row["sha256"])
                and KEY.fullmatch(row["project"]), f"Bad source {key}")
        obj = w.add(row, "source", row["label"], base + "sources.tsv", comps, "24")
        obj.topics.update(topics.split())
        sources[key] = obj
        w.sources[row["sha256"]].add(key)
    seen = set()
    entries = strict(folder / "findings.tsv", FINDING)
    for r, (method_key, tagged) in zip(entries, finding_methods(series), strict=True):
        k = r["id"]
        require(re.fullmatch(r"[A-Z]+F[0-9]{3,5}", k) and r["kind"] in ROLES and r["grade"]
                and all(r[c] for c in ("scope", "method", "claim", "limits", "sources")), f"Bad finding {k}")
        require(re.fullmatch(r"[A-Za-z0-9_.-]+\.md", r["page"]), f"Bad study name {k}")
        doc = local(base + r["page"])
        if doc not in w.pages:
            title = (ROOT / doc).read_text(encoding="utf8").splitlines()[0].removeprefix("# ").strip()
            pkey = "study." + series + "." + r["page"][:-3]
            w.pages[doc] = w.add({"series": series, "page": doc}, "study", title, doc, comps, topics, key=pkey)
            w.pages_by_id[pkey] = doc
        page = w.pages[doc]
        item = w.add(r, r["kind"], r["label"], doc, comps, topics, r["grade"])
        item.topics.update(hints(" ".join([r["label"], r["claim"], r["object"]])))
        require(method_key == k, f"Method record out of order for {k}")
        item.methods.update(tagged)
        if r["usa"] or r["eur"]:
            item.topics.add("21")
        if item.kind in {"experiment", "tool"}:
            item.topics.add("24")
        if item.kind in {"function", "entry", "block", "virtual", "hook"}:
            item.topics.add("02")
        if item.kind in {"format", "table"}:
            item.topics.add("23")
        if item.kind == "hook":
            item.topics.add("22")
        if r["offset"]:
            require(re.fullmatch(r"\+0x[0-9A-Fa-f]+", r["offset"]), f"Bad offset {k}")
        w.layout(k, r["object"], r["offset"], r["type"])
        for region in REGIONS:
            if r[region]:
                w.site(k, region, r[region], location_role(w, r, region))
        w.link(k, page.key, "study")
        if not item.topics:
            item.topics.add("24")
        page.topics.update(item.topics)
        page.methods.update(item.methods)
        refs = many(r["sources"])
        require(len(refs) == len(set(refs)), f"Repeated sources {k}")
        for ref in refs:
            require(ref in sources and ref.rsplit("S", 1)[0] == k.rsplit("F", 1)[0], f"Bad reference {k} {ref}")
            w.link(k, ref, "source")
            sources[ref].topics.update(item.topics)
            seen.add(ref)
    for path in sorted(folder.glob("*.md")):
        doc = base + path.name
        text = path.read_text(encoding="utf8")
        if path.name == "README.md":
            guide = w.add({"series": series, "page": doc}, "guide", text.splitlines()[0].strip("# "),
                          doc, comps, (topics + " 24").strip(), key="guide." + series)
            for item in w.pages.values():
                if item.values["series"] == series:
                    w.link(guide.key, item.key, "includes")
        else:
            if doc not in w.pages:
                k = "study." + series + "." + path.stem
                w.pages[doc] = w.add({"series": series, "page": doc}, "study",
                                     text.splitlines()[0].strip("# "), doc, comps, topics + " 24", key=k)
                w.pages_by_id[k] = doc
            guide = w.pages[doc]
        cited = set(re.findall(r"\b[A-Z]+S[0-9]{3,5}\b", text))
        for first, low, high in re.findall(r"\b([A-Z]+S)(\d{3,5})[–-]\1(\d{3,5})\b", text):
            if first + low in sources and first + high in sources:
                require(int(low) <= int(high) and int(high) - int(low) < len(sources), f"Bad range in {doc}")
                for n in range(int(low), int(high) + 1):
                    ref = f"{first}{n:0{len(low)}d}"
                    require(ref in sources, f"Missing citation {ref}")
                    cited.add(ref)
        for ref in cited & sources.keys():
            w.link(guide.key, ref, "cites")
            seen.add(ref)
    require(seen == sources.keys(), f"Unused sources in {series}: {sorted(sources.keys() - seen)}")
