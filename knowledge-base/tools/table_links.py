"""Resolve only published columns whose role and address domain have been checked."""
from collections import defaultdict
import re

from atlas import HEX, many, require, function_key

# A table's ID vocabulary is local. An equal row number in another table is not a link.
AI_KEYS = {
    "families": "family_id", "runtime-coverage": "runtime_id", "work-orders": "work_order_id",
    "script-entries": "entry_id", "decisions": "decision_id", "decision-helpers": "entry",
}
USES = {
    "species": [("family_id", "families", "family"), ("runtime_coverage", "runtime-coverage", "tested in")],
    "decisions": [("families", "families", "family")],
    "vtable-slots": [("family_id", "families", "family")],
    "script-commands": [("entry_id", "script-entries", "script entry")],
    "decision-exits": [("decision_id", "decisions", "decision")],
    "subsystems": [("work_orders", "work-orders", "work order")],
    "chain-edges-review-20261023": [("work_orders", "work-orders", "work order")],
}
RELATED = {
    "combat/charge-blade-moves": {
        "known_constructors": "listed construction path", "known_update_functions": "listed update",
        "known_collision_functions": "listed collision", "known_submission_functions": "listed submission",
        "final_damage_path": "damage path"},
    "combat/charge-blade-damage-events": {
        "constructor": "listed construction path", "final_submitter": "listed submitter",
        "accumulator_path": "accumulator", "raw48": "event field", "final_amount_boundary": "event field"},
    "render/hud-resource-ownership": {"owner_object_id": "owner scope"},
    "render/engine-object-map": {"creation_or_acquisition": "acquisition path"},
    "render/fixture-hud-visibility-contract": {"function_or_field": "visibility study"},
    "render/fixture-391-394-v-root-source-search": {"seed_stable_id": "seed"},
    "render/engine-field-relations": {"readers": "listed reader", "writers": "listed writer"},
    "damage/runtime-adapters-after-535": {"stable_function_id_or_static_alias": "adapter comparison"},
    "damage/semantics": {"stable_id_or_source": "related contract"},
}
REASON = re.compile(r"(0x[0-9A-F]{8})->(0x[0-9A-F]{8}):reason=(special|0|1|2|3/4|6|9)")
SHORT = re.compile("[0-9A-F]{6}")


def cross_tables(w, data):
    lookup = {}
    for name, col in AI_KEYS.items():
        for key, row in data["ai/" + name]:
            pair = name, row[col]
            require(pair not in lookup, f"Duplicate table ID {pair}")
            lookup[pair] = key
    for table, uses in USES.items():
        for key, row in data["ai/" + table]:
            for col, dest, kind in uses:
                for val in re.split("[,;]", row[col]):
                    if val == "none assigned":
                        continue
                    other = lookup[dest, val]
                    w.link(key, other, kind)
                    if kind == "script entry":
                        require(row["commands"] == w.items[other].values["decoded_commands"], f"Script count {val}")
    calls = {}
    for key, row in data["ai/decisions"]:
        for cell in many(row["shared_reason_calls"]):
            if cell in {"743FD8 species-specific tail paths", "constant zero at this entry"}:
                continue
            match = REASON.fullmatch(cell)
            require(match, f"Unrecognized decision path {key}")
            site, entry, reason = match.groups()
            helper = lookup["decision-helpers", entry]
            require(w.items[helper].values["raw_reason"].replace("_or_", "/") == reason
                    and int(row["entry"], 16) <= int(site, 16) < int(row["end_exclusive"], 16)
                    and site not in calls, f"Decision helper identity {site}")
            calls[site] = entry
            w.site(key, "jpn", site, "block")
            w.link(key, helper, "calls reason " + reason)
    require(len(calls) == 148, "Wrong number of AI reason calls")
    w.decision_calls = calls
    for stem, cols in RELATED.items():
        for key, row in data[stem]:
            for col, relation in cols.items():
                for ref in re.split(r";| / ", row[col]):
                    if col == "stable_id_or_source":
                        ref = ref.removesuffix(" (legacy ID)")
                    if ref.startswith("mh4.") and ref in w.items:
                        w.link(key, ref, relation)
    for k, r in data["ai/field-contracts"]:
        for name, role in (("readers", "read"), ("writers", "write")):
            # Access lists also contain qualifiers, prose and aliases. A bare address
            # can identify a routine or an interior site. Do not infer a load opcode.
            for ref in re.split("[;,/]", r[name]):
                if SHORT.fullmatch(ref):
                    require(w.site(k, "jpn", "0x00" + ref, role), f"Unknown field site {ref}")
    for k, r in data["ai/opcodes"]:
        if re.fullmatch(r"[0-9A-F]{6}(?:->[0-9A-F]{6})*", r["native_edge"]):
            for ref in r["native_edge"].split("->"):
                w.site(k, "jpn", "0x00" + ref, "review")


def table_site(w, stem, key, row, literal, role):
    if stem == "render/hud-function-contracts" and row["source_id"] == "UNRESOLVED":
        role = "review"
    if stem == "render/engine-seed-nodes":
        role = {"function_start_alias": "entry", "virtual_target_fragment": "virtual"}.get(row["node_kind"], role)
    index = w.site(key, "jpn", literal, role)
    if stem in {"render/hud-function-contracts", "render/engine-function-map"}:
        require(row["region"] == "JPN" and (role == "review" or (
            w.bounds.exact.get(int(literal, 16)) == int(row["source_id"]))), f"Render contract {literal}")
    if stem == "render/engine-seed-nodes":
        require(index == int(row["containing_source_id"]), f"Render seed {literal}")
    if stem == "ai/function-contracts":
        require(index and function_key(index) == row["indexed_record"], f"AI program location {literal}")
    return index


def render_sites(w, data):
    def place(key, full, role="block", owner=""):
        require(HEX.fullmatch(full), f"Malformed render address {full}")
        n = w.site(key, "jpn", full, role)
        require(n and (not owner or n == int(owner)), f"Source extent {key}, {full}")
        return n

    for key, row in data["render/engine-field-relations"]:
        loc = row["location"].removeprefix("global ")
        if loc in {"0x01037C3C", "0x00E25ED0"}:
            w.site(key, "jpn", loc, "data")
        if row["object_id"] in w.items and re.fullmatch(r"\+0x[0-9A-Fa-f]+", loc):
            w.layout(key, row["object_id"], loc, "")
    for key, row in data["render/fixture-q-source-fill-propagation"]:
        owner = re.search(r"/ source (\d+)$", row["function_or_fragment"])
        require(owner, f"Q trace lacks source ID {key}")
        pcs = row["instruction_address"].split("/")
        role = row["read_or_write"]
        if role == "observation point":
            role = "review"
        elif role not in {"write", "read"}:
            role = "block"
        for pc in pcs:
            if re.fullmatch(r"[0-9A-F]{3}", pc):
                pc = pcs[0][:-3] + pc
            place(key, pc, role, owner[1])
    for key, row in data["render/fixture-391-394-v-root-source-search"]:
        place(key, row["seed_entry"], "entry", row["seed_source_id"])
        target = re.fullmatch(r"(0x[0-9A-F]{8}) / source(\d+)", row["target_or_helper"])
        if target:
            for pc in row["callsite"].split("/"):
                place(key, pc, "block", row["seed_source_id"])
            place(key, target[1], "entry", target[2])
    for key, row in data["render/fixture-391-394-native-source-search"]:
        value = re.fullmatch(r"(0x[0-9A-F]{8})/FUN_([0-9a-f]{8})/source(\d+)", row["known_q_writer"])
        require(value and int(value[2], 16) == w.bounds.low[int(value[3])-1], f"Invalid Q writer {key}")
        place(key, value[1], "write", value[3])
    for name, column in (
        ("bdf550-r3-first-use", "address"), ("bdc050-fmt-roots", "first_read_address"),
        ("outer-entry-sources", "location"), ("packet-branch-contract", "location"),
        ("q0c-source-provenance", "address_or_range"), ("bdf550-contract", "entry_or_pc")
    ):
        for key, row in data["render/fixture-" + name]:
            value = row[column]
            if name == "bdf550-contract" and (value == "derived" or " -> " in value):
                continue
            role = "block"
            if name == "bdc050-fmt-roots" and "/" not in value:
                role = "read"
            elif name == "bdf550-contract" and row["contract_id"] == "entry":
                role = "entry"
            # For an explicitly bounded operation cite only its first site.
            for pc in re.split(r"[,;/]", value):
                place(key, pc.split("..")[0], role)
