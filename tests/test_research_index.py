"""Exercise the public research catalog without a game, external files or a debugger."""
import argparse
from pathlib import Path
import shlex
import sqlite3
import sys
import tempfile
import unittest

KB = Path(__file__).resolve().parents[1] / "knowledge-base"
sys.path[:0] = [str(KB), str(KB / "tools")]
try:
    import atlas
    import browse
    import database
    import derive
    import native_index
    import query
    import sheets
    import verify_listing
finally:
    del sys.path[:2]


def args(command):
    parser = argparse.ArgumentParser()
    for name in ("topic", "grade", "kind", "evidence", "text"):
        parser.add_argument("--" + name)
    parser.add_argument("--id", dest="stable_id")
    browse.arguments(parser)
    return parser.parse_args(shlex.split(command))


class IntegratedIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep the tools importable for deferred checks even when this suite runs alone.
        before = sys.path[:]
        cls.addClassCleanup(sys.path.__setitem__,slice(None),before)
        sys.path[:0] = [str(KB),str(KB / "tools")]
        cls.w = sheets.load(query.load_catalog())
        cls.db = sqlite3.connect(":memory:")
        cls.addClassCleanup(cls.db.close)
        database.fill(cls.db, cls.w, full=True)

    def lookup(self, command):
        return browse.run(self.db, args(command))

    def results(self, command):
        return {row["id"]: row for row in self.lookup(command)["results"]}

    def test_coverage_counts_only_findings_within_studies(self):
        from collections import Counter
        import json

        rows = [row for path in sorted((KB / "research").glob("*/findings.tsv"))
                for row in native_index.records(path)]
        keys = {row["id"] for row in rows}
        self.assertEqual(len(keys), len(rows))
        selected = {v.key for v in self.w.items.values() if v.kind in atlas.ROLES}
        regional = {v.key for v in self.w.items.values() if v.path == "indexes/regional.tsv"}
        self.assertEqual(len(regional), 13)
        self.assertEqual(selected - keys, regional)
        self.assertFalse(regional & keys)
        report = json.loads((KB / "validation/coverage.json").read_text(encoding="utf8"))
        self.assertEqual(report["findings"]["total"], len(keys))
        self.assertEqual(report["findings"]["grades"], Counter(r["grade"] for r in rows))
        self.assertEqual(sum(s["findings"] for s in report["series"].values()), len(keys))
        for key in ("WCF105", "WCF116", "WCF117", "WCF120"):
            self.assertIn(key, keys)
            self.assertEqual(self.w.items[key].kind, "block")

    def test_native_type_registration_query_and_absent_peers(self):
        def group(term, key="types"):
            return self.lookup("--native-type " + term)["groups"].get(key, {"total": 0, "items": []})

        pairs = group("sQuest")
        self.assertEqual(pairs["total"], 3)
        for other in ("077f013d", "squest"):
            self.assertEqual(group(other), pairs)
        data = {r["region"]:r for r in pairs["items"]}
        self.assertEqual({k:r["size"] for k,r in data.items()}, {"jpn":60088, "usa":62144, "eur":62144})
        self.assertEqual(data["jpn"]["factory_id"], "J12-24176")
        self.assertEqual(data["jpn"]["call"], "0x00D06B54")
        self.assertTrue(data["jpn"]["slot"].startswith("0x"))
        # The Japanese listing has a containing span here, without an exact initializer entry.
        self.assertIsNone(data["jpn"]["initializer_id"])
        self.assertEqual(group('"different sizes"')["total"], 27)
        self.assertEqual(group('"Western only"')["total"], 86)
        self.assertEqual(group('"Western only" --region jpn')["total"], 0)
        self.assertEqual(group('MtObject', "subtypes")["total"], 662)
        self.assertEqual(group('MtObject --region jpn', "subtypes")["total"], 214)
        only = group("sSaveConvert")
        self.assertEqual(only["total"], 1)
        row = only["items"][0]
        self.assertEqual((row["factory_grade"], row["initializer_grade"]), ("U", "U"))
        for region in ("usa", "eur"):
            self.assertIsNone(row[region + "_size"])
            self.assertEqual(group("sSaveConvert --region " + region)["total"], 0)
            self.assertEqual(group("735FE9E2 --region " + region, "functions")["total"], 0)
        self.assertEqual(group('"Western only" --limit 1 --skip 86')["items"], [])
        with self.assertRaises(ValueError):
            self.lookup("--native-type sQuest --resource rMotionList")

    def test_class_address_is_scoped_to_the_requested_location(self):
        def at(pc):
            return self.lookup("--trace --address " + pc)["groups"]

        for pc, role, owner in (("0x00CE31D4","factory","J12-24176"),
                                ("0x00CE3200","request",None),
                                ("0x00D06B54","call",None),
                                ("0x010945B0","descriptor",None),
                                ("0x00E5C834","type_table",None)):
            g = at(pc)
            self.assertEqual(g["types"]["total"], 1)
            self.assertEqual(g["type_sites"]["total"], 1)
            item = g["type_sites"]["items"][0]
            self.assertEqual((item["class_name"], item["role"], item["pc"], item["native_id"]),
                             ("sQuest", role, pc, owner))
        self.assertEqual(self.lookup("--trace --id J12-24176")["groups"]["types"]["total"], 3)
        self.assertEqual(at("0x00CE31D8")["type_sites"]["total"], 0)
        self.assertEqual(at("0x001013B8")["startup_slots"]["total"], 940)
        last = at("0x001013B8 --region usa --skip 953")["startup_slots"]
        self.assertEqual((last["total"], len(last["items"])), (954,1))
        self.assertEqual(last["items"][0]["mode"], "Thumb")
        self.assertEqual(at("0x001013B9")["startup_slots"]["total"], 0)

    def test_partner_work_objects_remain_separate(self):
        data = query.load_catalog()
        cards = {r["id"]:r for r in data["objects"]}
        fields = {r["id"]:r for r in data["fields"]}
        self.assertEqual(len(cards), 27)
        for family, offset in (("queen", "+0x0"), ("seltas", "+0x50")):
            field = fields[f"mh4.field.ai.{family}_partner"]
            owner = f"mh4.obj.{family}_work"
            self.assertEqual((field["object_id"], field["location"], field["width"], field["grade"]),
                             (owner, offset, "4", "A"))
            self.assertEqual(cards[owner]["grade"], "U")

    def test_separate_type_starts_and_reference_support(self):
        def report(command):
            return self.lookup(command)["groups"]

        g = report("--trace --address 0x00CE3220")
        self.assertEqual(g["type_sites"]["items"][0]["role"], "getter")
        self.assertEqual(g["observed_starts"]["total"], 1)
        self.assertEqual(g["observed_starts"]["items"][0]["first_member"], "sQuest")
        self.assertEqual(g.get("functions", {"total":0})["total"], 0)
        self.assertEqual(g["accessors"]["items"][0]["observed"], "system")
        access = report("--trace --address 0x00E4547C")
        self.assertEqual(access["type_sites"]["items"][0]["role"], "accessor cell")
        self.assertEqual(access["observed_starts"]["total"], 0)
        self.assertEqual(access["accessors"]["items"][0]["getter"], "0x00CE3220")
        info = report("--native-type sQuest --region jpn")["extra_entries"]
        self.assertEqual(info["total"], 2)
        self.assertEqual({row["role"]:row["support"] for row in info["items"]},
                         {"initializer":"main and interval","getter":"interval only"})
        rows = report("--native-type aGameSys --region jpn --limit 30")["extra_entries"]["items"]
        ambiguous = [x for x in rows if x["role"]=="getter"]
        self.assertEqual(len(ambiguous),7)
        self.assertTrue(all(x["support"]=="multiple accessors" and
                            x["usa"] is None and x["eur"] is None for x in ambiguous))
        sizes = dict(self.db.execute("SELECT region,count(*) FROM additional_start GROUP BY region"))
        self.assertEqual(sizes,{"jpn":1254,"usa":1353,"eur":1353})
        self.assertEqual(self.db.execute("SELECT count(*) FROM extra_type").fetchone()[0],4043)

    def test_constructor_fallback_and_shifted_markers(self):
        def part(command, group):
            return self.lookup(command)["groups"][group]["items"]

        us = "--native-type sQuest --region usa"
        marks = {(x["phase"],x["offset"]):x for x in part(us+" --limit 12","initial_writes")}
        self.assertEqual(marks["empty","+0xad4c"]["width"],2)
        self.assertEqual(marks["empty","+0xad50"]["width"],4)
        self.assertEqual(marks["empty","+0xe571"]["value"],0)
        self.assertIsNone(marks["occupied","+0xe571"]["pc"])
        entry = part(us,"systems")[0]
        self.assertEqual((entry["touched"],entry["second_touched"],entry["repeat"]),
                         (24986,122,"kept"))
        self.assertEqual(entry["cell1"],"0x00FBEFFC")
        west = part("--trace --region usa --address 0x002B6048","type_sites")[0]
        self.assertEqual((west["role"],west["class_name"],west["native_id"]),
                         ("constructor","sGameControl",None))
        japan = part("--trace --address 0x002AE8F8","type_sites")[0]
        self.assertEqual(japan["native_id"],"J12-03654")
        self.assertEqual(part("--native-type sMhMain --region jpn","systems")[0]["status"],"CPU exception")
        self.assertEqual({v["class_name"] for v in part("--trace --address 0x01037C60","type_sites")},
                         {"sTool","sToolBase","sMhTool"})

    def test_all_native_ids_are_addressable(self):
        rows = self.db.execute("SELECT id,alias,start,end FROM native ORDER BY id")
        for i, row in enumerate(rows, 1):
            self.assertEqual(row["id"], native_index.function_key(i))
            self.assertEqual(row["alias"], f"FUN_{row['start']:08x}")
            self.assertEqual(row["start"], self.w.bounds.low[i-1])
            self.assertEqual(row["end"], self.w.bounds.high[i-1])
        self.assertEqual(i, 26246)
        self.assertEqual(self.lookup("--native --skip 26245")["native"][0]["id"], "J12-26246")

    def test_separate_historical_grade_and_current_role(self):
        row = self.lookup("--id FUN_00919598")["native"][0]
        self.assertEqual(row["id"], "J12-16091")
        self.assertEqual(row["inventory"]["semantic_status"], "U")
        self.assertEqual(row["status"], "confirmed")
        self.assertIn("LF067", row["marker"])
        self.assertEqual(self.lookup("--native --id J12-1402")["native"][0]["status"], "partial")
        self.assertEqual(self.lookup("--native --id J12-1")["native"][0]["status"], "unknown")
        self.assertEqual(sum(self.lookup("--status " + kind)["total"] for kind in
                             ("confirmed", "partial", "unknown")), 26246)

    def test_exact_entry_can_still_lack_a_supported_role(self):
        pending = self.lookup("--native --id J12-19220")["native"][0]
        self.assertEqual(pending["status"], "partial")
        self.assertIsNone(pending["name"])
        self.assertEqual(pending["name_review"]["records"], "XF022")
        self.assertTrue(pending["name_review"]["limit"])
        scoped = self.lookup("--native --id J12-16142")["native"][0]
        self.assertIn("candidate bit", scoped["name"])
        self.assertIsNone(scoped["name_review"])
        unresolved = {r["id"] for r in native_index.records(KB/"functions/name-review.tsv")}
        self.assertEqual(unresolved,{row[0] for row in self.db.execute(
            "SELECT id FROM native WHERE name_review IS NOT NULL")})

    def test_reversed_range_is_an_identity_only(self):
        out = self.lookup("--id J12-26246")
        self.assertEqual(out["native"][0]["end"], "0x00DFFFFA")
        self.assertEqual(out["native"][0]["start"], "0x0106C11E")
        self.assertEqual(out["native"][0]["status"], "unknown")
        self.assertEqual(out["results"][0]["locations"][0]["position"], "identity_only")
        self.assertNotIn("native", self.lookup("--address 0x0106C120"))
        self.assertIsNone(self.w.bounds.owner(0x0106C11E))

    def test_regional_entries_and_interiors(self):
        out = self.lookup("--address 919598")
        self.assertEqual(out["native"][0]["regional_entry"]["usa"], "0x0092FD6C")
        self.assertEqual(out["native"][0]["regional_entry"]["eur"], "0x0092FDA4")
        self.assertIn("map.life.damage_accumulator", {v["id"] for v in out["results"]})
        self.assertIn("LF067", self.results("--region USA --address 92fd6c"))
        other = self.lookup("--address 91959C")
        self.assertEqual(out["native"], other["native"])
        self.assertNotIn("LF067", {v["id"] for v in other["results"]})
        self.assertIn("LF067", {v["id"] for v in other["same_extent"]["items"]})
        registered = {r["native_id"] for r in native_index.records(KB/"regional/entries.tsv")}
        self.assertEqual(len(derive.entry_map(self.w)),len(registered))
        self.assertEqual({row[0] for row in self.db.execute("SELECT id FROM regions")},registered)
        self.assertEqual({row[0] for row in self.db.execute(
            "SELECT id FROM function_cross_reference WHERE grade='A'")},registered)
        self.assertEqual(self.results("--id map.life.native_apply --details")
                         ["map.life.native_apply"]["details"]["role"], "hook")

    def test_regional_fields_need_a_separate_record(self):
        self.assertIn("MF229", self.results("--offset D480 --region jpn"))
        self.assertNotIn("MF229", self.results("--offset D480 --region usa"))
        self.assertIn("MF230", self.results("--offset DC88 --region eur"))
        self.assertEqual(self.results("--id HF067")["HF067"]["details"]["regional_offsets"]["usa"], "U")
        self.assertEqual(self.lookup("--region USA --type offset_map")["total"], 65)
        key = "--type offset_map --object CharacterOwner --region usa --offset "
        self.assertIn("offset.AF002", self.results(key + "5C"))
        self.assertNotIn("offset.AF002", self.results(key + "58"))
        self.assertIn("offset.AF002", self.results(key.replace("usa", "jpn") + "58"))
        self.assertEqual(self.results("--id QF381")["QF381"]["details"]["regional_offsets"]["domain"], "plugin")

    def test_same_offset_has_different_owners(self):
        player = self.results('--object "player body" --offset +0x34C')
        monster = self.results("--object MonsterState --offset 34c")
        self.assertIn("mh4.field.player.current_hp", player)
        self.assertIn("IF147", monster)
        self.assertFalse(player.keys() & monster.keys())
        hp = self.results("--object monster_state --offset 0x3e8 --limit 100")
        self.assertTrue({"mh4.field.monster.hp_commit_3e8", "IF102", "DF032"} <= hp.keys())
        self.assertTrue(all(any(l["offset"] == 0x3E8 for l in r["layout"]) for r in hp.values()))
        self.assertTrue({"DF204", "HF065"} <= self.results('--object "camera slot" --offset 10').keys())
        self.assertIn("DF146", self.results("--object MonsterModel --offset 228"))
        self.assertNotIn("DF146", self.results("--object MonsterActor --offset 228"))

    def test_access_paths_and_revisions(self):
        refs = self.lookup("--id DF032 --limit 200")["related"]["items"]
        self.assertIn(("DF042", "read"), {(v["other"], v["link"]) for v in refs})
        self.assertIn("debugger", self.w.items["DF042"].values["claim"].lower())
        self.assertEqual(self.w.items["prior.TF117"].values["revision"], "TF117")
        changed = {dst for src, dst, choice in self.w.edges if src == "TF117" and choice == "corrects"}
        self.assertEqual(changed, {"prior.TF117"})
        self.assertIn("Q+0x0C", self.w.items["TB-ebcff5a4c234.8"].values["meaning_status"])
        self.assertEqual(self.w.items["TB-ebcff5a4c234.39"].values["writers"], "mh4.fn.render.seed.5ce4d0")
        self.assertIn(("mh4.field.render.registry_reset_44", "XF076", "write"), self.w.edges)

    def test_rejected_targets_are_never_matched_calls(self):
        for number in (402568, 402582):
            row = self.lookup(f"--xref {number}")["graph"]["items"][0]
            self.assertEqual(row["outcome"], "different target")
            self.assertEqual(row["target"], "0x0086678A")
            self.assertEqual(row["other_target"], "0x0086678C")
            self.assertEqual(row["typed_as"], "call")
            self.assertIsNone(self.db.execute("SELECT 1 FROM call_site WHERE xref=?", (number,)).fetchone())
        self.assertEqual(self.lookup("--xref 17")["graph"]["items"][0]["encoding"], "T32")
        self.assertEqual(self.db.execute("SELECT count(*) FROM ai_reason_call").fetchone()[0], 148)
        self.assertEqual(self.db.execute("SELECT count(*) FROM caller_pair").fetchone()[0], 99658)

    def test_direct_lookup_and_full_sql_graph_agree(self):
        opts = args("--id J12-16091 --links calls --direction out --limit 100")
        saved = browse.run(self.db, opts)["graph"]
        self.assertEqual(saved["total"], 17)
        self.assertEqual(saved["total"], self.lookup("--native --id J12-16091")["native"][0]["call_counts"]["matched_out"])
        selected = list(database.graph_subset(self.w, "J12-16091", 0x00919598))
        direct = {n for n, src, _, _, _, relation, outcome, *_ in selected
                  if src == "J12-16091" and relation in native_index.LINK and outcome == "match"}
        self.assertEqual(direct, {v["xref"] for v in saved["items"]})
        self.assertEqual(len(list(database.graph_subset(self.w, xref=402568))), 1)

    def test_candidate_id_is_not_the_packet_number(self):
        key = "mh4.fn.unknown.structural_high_fan_in_007"
        row = self.results("--id " + key)[key]
        self.assertEqual(row["details"]["packet"], "candidate_010")
        self.assertEqual(row["details"]["saved_digest"], "different")
        self.assertEqual(row["details"]["table_digest"], "matches")
        self.assertEqual(row["locations"][0]["native_id"], "J12-11470")
        current = self.lookup("--native --id J12-11470")["native"][0]
        self.assertEqual(current["status"],"confirmed")
        self.assertIn("type descriptor",current["name"])
        self.assertIn("FTF001",current["regional_entry"]["authority"])

    def test_historical_pointer_is_scoped(self):
        old = self.results("--id GF020")["GF020"]
        recent = self.results("--id SF007")["SF007"]
        self.assertTrue(all(r["role"] == "historical_pointer" for r in old["locations"]))
        self.assertNotEqual(old["details"]["usa"], recent["details"]["usa"])
        self.assertFalse(any(r["native_id"] for r in old["locations"]))

    def test_navigation_and_content_search(self):
        self.assertEqual(len(self.lookup("--list systems")["systems"]), 25)
        self.assertEqual(len(self.lookup("--list components")["components"]), 10)
        self.assertIn("group.monster-model", self.lookup("--list objects")["objects"])
        self.assertIn("study.guard.fast-morph",
                      self.results('--mechanic "Charge Blade Guard Point" --type study --limit 100'))
        self.assertIn("study.recovery.owner-lifetime", self.results('--project render-review --type study'))
        self.assertIn("study.recovery.owner-lifetime", self.results('--type study --search "same epoch"'))
        self.assertIn("QF381", self.results("--component QoL --id QF381"))
        series = sorted(p.parent.name for p in (KB/"research").glob("*/findings.tsv"))
        self.assertEqual(self.lookup("--list series")["series"],series)
        self.assertEqual(sorted(atlas.SERIES),series)
        self.assertTrue(self.lookup("--type report --project gp-effects")["total"] > 0)
        expected = {r["study"] for r in native_index.records(KB/"research/subjects.tsv")}
        self.assertEqual(set(self.results("--type study --limit 1000")),expected)

    def test_extent_ownership_and_unknown_members(self):
        self.assertIn("size.gq-row", self.results("--type extent --object GuildQuestRecord"))
        self.assertEqual(set(self.results("--type extent --object Quest_Row")), {"size.quest", "size.quest-invasion"})
        self.assertEqual(set(self.results("--type extent --object SoundRequestRow")), {"size.audio-request"})
        self.assertIn("size.audio-request", self.results("--type extent --object SoundRequest"))
        self.assertEqual(set(self.results('--type extent --object "quest row"')), {"size.quest", "size.quest-invasion"})
        self.assertEqual(self.w.items["QF377"].grade, "U")
        self.assertIn(("QF377", "size.gq-bank", "within span"), self.w.edges)
        self.assertNotIn(("RF140", "size.particle", "within span"), self.w.edges)
        self.assertIn(("RF097", "size.particle", "within span"), self.w.edges)
        attested = {r["id"] for r in native_index.records(KB/"objects/extents.tsv")}
        self.assertEqual(set(self.results("--type extent --limit 1000")),attested)

    def test_qol_stage_is_not_a_substring_or_setting_bit(self):
        self.assertEqual(list(browse.listings(self.db, "stages")), [f"Q{i}" for i in range(1, 26)])
        q1 = self.results("--stage q1 --limit 100")
        self.assertEqual(q1, self.results("--mechanic Q1 --limit 100"))
        self.assertIn("QF209", q1)
        self.assertNotIn("QF210", q1)
        self.assertNotIn("QF214", q1)
        self.assertNotIn("QF108", q1)
        self.assertEqual(set(self.results("--stage Q13 --type stage")), {"Q13"})
        self.assertEqual(self.lookup("--stage q22 --type hook --limit 1")["total"], 31)
        self.assertGreater(self.lookup("--stage Q9 --native")["total"], 0)
        self.assertEqual(self.lookup("--stage Q1 --mechanic q10")["total"], 0)

    def test_public_examples_and_subject_links(self):
        import re

        commands = set()
        tool_guide = (KB / "tools/README.md").read_text(encoding="utf8")
        for p in (KB.parent / "README.md", KB.parent / "docs/research-index.md",
                  *((KB.parent / "docs").glob("phase3*.md")), *KB.parent.glob("AI_DEVELOPMENT_GUIDE.md"),
                  *KB.rglob("*.md")):
            body = p.read_text(encoding="utf8")
            commands.update(re.findall(r"^python -B knowledge-base/query\.py (.+)$", body, re.MULTILINE))
        commands.update(re.findall(r"`(--[^`\n]+)`", "\n".join(
            line for line in tool_guide.splitlines() if line.startswith("|"))))
        for command in sorted(commands):
            if command.startswith(("--check", "--build-db")):
                continue
            spec = re.sub(r"^--db \S+ ", "", command).removesuffix(" --json")
            with self.subTest(command=command):
                selected = args(spec)
                if browse.integrated(selected):
                    result = browse.run(self.db, selected)
                    hits = result.get("total", 0) or result.get("graph", {}).get("total", 0)
                    if "groups" in result:
                        hits = sum(v["total"] for v in result["groups"].values())
                    self.assertGreater(hits, 0)
                else:
                    original = query.query(query.load_catalog(), kind=selected.kind, topic=selected.topic,
                                           grade=selected.grade, stable_id=selected.stable_id,
                                           evidence=selected.evidence, text=selected.text)
                    self.assertTrue(original)
        # Follow the recommended reading in the subject table through the same
        # classification used by --system. Other links are checked by tools/check.py.
        for line in (KB / "research/systems.md").read_text(encoding="utf8").splitlines():
            if re.match(r"^\| \d\d \|", line):
                topic = line[2:4]
                for path in re.findall(r"\]\(([^)]*)\)", line):
                    page = self.w.pages.get("research/" + path)
                    if page:
                        self.assertIn(topic, page.topics, path)

    def test_hardware_evidence_is_explicit(self):
        rows = {r["record"] for r in atlas.strict(KB / "validation/platforms.tsv") if "HW" in atlas.many(r["methods"])}
        actual = {v.key for v in self.w.items.values() if "HW" in v.methods and v.kind != "study"}
        self.assertEqual(rows, actual)
        self.assertIn("LF157", actual)
        self.assertNotIn("QF381", actual)
        self.assertNotIn("RO", self.w.items["DF001"].methods)
        self.assertNotIn("RO", self.w.items["TF072"].methods)
        self.assertNotIn("RO", self.w.items["CF141"].methods)
        self.assertIn("RO", self.w.items["CF136"].methods)

    def test_unpaired_sources_and_absent_grades_remain_empty(self):
        first = self.lookup("--xref 1")["graph"]["items"][0]
        self.assertNotIn("src", first)
        self.assertEqual(first["dst"], "J12-00001")
        port = self.lookup("--type port --region usa --address 00A46938")["results"][0]
        self.assertIsNone(port["grade"])
        self.assertEqual(len(port["locations"]), 3)

    def test_listing_profiles_explain_historical_row_counts(self):
        totals = self.db.execute(
            "SELECT count(*),sum(indexed_rows),sum(data_markers),sum(listing_only),sum(after_end) "
            "FROM listing_profile").fetchone()
        self.assertEqual(tuple(totals), (26246, 3379254, 162238, 40942, 2013))
        row = self.lookup("--native --id J12-21199")["native"][0]
        self.assertEqual(int(row["inventory"]["instruction_count"]), 3267)
        self.assertEqual(row["listing"]["data_markers"], 107)
        self.assertEqual(self.lookup("--native --id J12-00005")["native"][0]["listing"]["after_end"], 2)

    def test_first_indexed_row_does_not_move_an_entry(self):
        gaps = dict(self.db.execute("SELECT id,first_db_delta FROM listing_profile "
                                    "WHERE first_db_delta IS NULL OR first_db_delta > 0"))
        self.assertEqual(gaps, {"J12-26234": 2, "J12-26235": 2, "J12-26244": 2, "J12-26246": None})
        start = self.lookup("--address DD92DE --links none")["native"][0]
        self.assertEqual((start["id"], start["start"]), ("J12-26234", "0x00DD92DE"))
        self.assertEqual(start["listing"]["first_db_delta"], 2)
        self.assertIsNone(self.lookup("--native --id J12-26246")["native"][0]["listing"]["first_db_delta"])

    def test_listing_profiles_reject_a_changed_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = KB / "functions"
            for name in (verify_listing.REVIEW, verify_listing.TABLE):
                (folder / name).write_bytes((source / name).read_bytes())
            with (folder / verify_listing.TABLE).open("ab") as target:
                target.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                list(verify_listing.profiles(folder))

    def test_address_filters_cover_both_result_lists(self):
        key = "--address 0x00BD1BA8 --links none "
        rejected = self.lookup(key + "--grade X")
        self.assertEqual((rejected["total"], rejected["same_extent"]["total"]), (0, 0))
        self.assertEqual(rejected["related"]["total"], 0)
        hooks = self.lookup(key + "--type hook")
        self.assertEqual(hooks["total"], 0)
        self.assertEqual(hooks["same_extent"]["total"], 4)
        self.assertTrue(all(r["kind"] == "hook" for r in hooks["same_extent"]["items"]))
        page = self.lookup(key + "--type hook --limit 1 --skip 2")
        self.assertEqual(page["same_extent"]["items"], hooks["same_extent"]["items"][2:3])

    def test_neighbor_role_is_checked_inside_the_function(self):
        key = "--address 0x00BD1BA8 --role entry --grade A --links none"
        page = self.lookup(key)
        self.assertEqual(page["total"], 0)
        self.assertEqual(page["same_extent"]["total"], 5)
        for row in page["same_extent"]["items"]:
            self.assertEqual(row["grade"], "A")
            self.assertTrue(any(p["native_id"] == "J12-21199" and p["role"] == "entry"
                                for p in row["locations"]))

    def test_exact_references_do_not_silently_ignore_filters(self):
        self.assertEqual(self.lookup("--xref 402568 --region jpn")["graph"]["total"], 1)
        for selector in ("--grade A", "--type field", "--offset 0", "--stage Q22"):
            with self.subTest(selector=selector), self.assertRaisesRegex(ValueError, "--xref"):
                self.lookup("--xref 402568 " + selector)

    def test_paging_and_unknown_inputs(self):
        two = self.lookup("--native --limit 2")
        self.assertEqual(two["native"][1], self.lookup("--native --limit 1 --skip 1")["native"][0])
        for cmd in ("--address nope", "--region USA --native", "--tag impossible", "--xref 0",
                    "--id J12-26247", "--address 10 --xref 2", "--role nowhere", "--links calls",
                    "--search test --limit 0", "--related-skip -1", "--object=----", "--method imaginary"):
            with self.subTest(command=cmd), self.assertRaises(ValueError):
                self.lookup(cmd)

    def route(self, command):
        return self.lookup(command)["groups"]

    def test_routes_complete_callback_and_stage_coverage(self):
        import case_index
        import journey_sql
        self.assertEqual(journey_sql.verify(self.db)["released_site"],822)
        self.assertEqual(case_index.verify(self.db)["development_case"],40)
        ids = [r["id"] for r in self.route("--trace --limit 100")["cases"]["items"]]
        self.assertTrue({"case."+k for k in case_index.REQUIRED}.issubset(ids))
        links = list(self.db.execute("SELECT DISTINCT case_id,hook FROM case_hook"))
        self.assertEqual(len({h for _,h in links}),281)
        self.assertEqual(self.db.execute("SELECT count(*) FROM startup_loss").fetchone()[0],21993)
        for key in ("implementation","verification","record"):
            self.assertEqual(set(ids),{r[0] for r in self.db.execute(
                "SELECT case_id FROM case_link WHERE relation=?",(key,))})
        self.assertEqual({r[0] for r in self.db.execute("SELECT target FROM case_link WHERE relation='stage'")},
                         {f"Q{i}" for i in range(1,26)})
        guild = self.route("--trace --stage Q22 --links none --limit 100")
        self.assertEqual([r["id"] for r in guild["cases"]["items"]],["case.guild"])
        self.assertEqual(guild["hooks"]["total"],93)
        self.assertEqual(len({r["owner"] for r in guild["hooks"]["items"]}),31)
        self.assertEqual(guild["startup"]["total"],186)
        # Keep the 19 hook owners and three earlier support functions independently pinned.
        # The expanded case also cites six UI controls and four quest or user-data type paths.
        hooked = {11780,11953,12029,12072,17191,17655,17657,17712,17722,17821,17880,
                  17920,17953,18251,18283,21018,21850,21866,21901}
        previous = hooked | {13926,21860,21870}
        ui = {17353,17421,17902,18957,21081,21553}
        types = {14067,24176,24550,24867}
        self.assertEqual(len(previous), 22)
        self.assertEqual({r[0] for r in self.db.execute(
            "SELECT DISTINCT native_id FROM case_native WHERE case_id='case.guild' AND basis='released hook'")},
            {f"J12-{n:05d}" for n in hooked})
        expected = {f"J12-{n:05d}" for n in previous | ui | types}
        self.assertEqual(guild["functions"]["total"], len(expected))
        self.assertEqual({r["id"] for r in guild["functions"]["items"]}, expected)
        self.assertNotIn("callees",guild)

    def test_hook_versus_same_japanese_owner(self):
        g = self.route("--trace --address 0x00BD1BA8")
        self.assertEqual(g["exact_sites"]["items"][0]["id"],"LF188")
        self.assertEqual(g["exact_hooks"]["total"],0)
        self.assertIn("LifeApplyReplay",{r["owner"] for r in g["same_function_hooks"]["items"]})
        self.assertEqual(g["functions"]["items"][0]["id"],"J12-21199")
        self.assertIn("case.damage",{r["id"] for r in g["cases"]["items"]})
        at = self.route("--trace --address 0x00BD1C18")
        self.assertEqual(at["exact_hooks"]["items"][0]["owner"],"LifeApplyReplay")
        self.assertEqual(at["callees"],g["callees"])
        for anchor in ("--id FUN_00bcfbec","--id J12-21199"):
            other = self.route("--trace "+anchor)
            self.assertEqual(other["callers"],g["callers"])
            self.assertEqual(other["callees"],g["callees"])
        head = self.route("--trace --id J12-26246")["functions"]["items"][0]
        self.assertGreater(head["start"],head["end"])
        self.assertEqual(head["grade"],"U")

    def test_exact_callbacks_and_regional_scope(self):
        for suffix,number in (("Clear",18317),("Write",18318),("Move",18319)):
            name = "Outfit"+suffix+"Hook"
            q = self.route("--hook "+name+" --region USA")
            us = q["hooks"]["items"][0]
            self.assertEqual(us["region"],"usa")
            self.assertEqual(us["jpn_owner"],f"J12-{number}")
            self.assertEqual(q["contracts"]["items"][0]["hook_names"],name)
            self.assertEqual({r["test"] for r in q["startup"]["items"]},{"sdk","word"})
            self.assertEqual(q["startup"]["total"],2)
            at = self.route("--trace --address "+us["pc"]+" --region usa")
            self.assertEqual(at["exact_hooks"],q["hooks"])
            self.assertEqual({r["id"] for r in at["cases"]["items"]},{"case.outfits"})
        absent = self.route("--hook HanPanelHook6 --region eur")
        self.assertEqual(absent["cases"]["total"],0)
        self.assertEqual(self.route("--hook HanPanelHook6")["hooks"]["total"],1)
        self.assertEqual(self.route("--hook KeyPadHook6")["hooks"]["total"],3)
        self.assertEqual(self.route("--hook EditPollHook5")["hooks"]["total"],3)
        self.assertEqual(self.route("--hook FittingHook")["hooks"]["total"],3)
        west = self.db.execute("SELECT region,pc,owner FROM release_location WHERE jpn_owner IS NULL LIMIT 1").fetchone()
        g = self.route(f"--trace --address {west['pc']:X} --region {west['region']}")
        self.assertIsNone(g["exact_hooks"]["items"][0]["jpn_owner"])
        if not g["exact_starts"]["total"]:
            self.assertNotIn("functions",g)

    def test_scoped_access_and_conflicting_views(self):
        g = self.route("--structure --object MonsterState --offset 0x3E8 --limit 100")
        uses = {(r["record"],r["relation"]) for r in g["accesses"]["items"] if r["id"]=="DF032"}
        self.assertIn(("IF106","read"),uses)
        self.assertIn(("IF107","write"),uses)
        self.assertNotIn("IF102",{key for key,_ in uses})
        self.assertNotIn("untyped_displacements",g)
        self.assertNotIn("DF032",{r["id"] for r in self.route(
            "--structure --region USA --offset +0x3E8 --object MonsterState")["fields"]["items"]})
        self.assertIn("untyped_displacements",self.route("--structure --offset 0x3E8"))
        self.assertEqual(self.route("--trace --id IF106")["functions"]["total"],1)
        row = self.route("--trace --id AF018")["views"]["items"][0]
        self.assertEqual((row["src"],row["dst"],row["relation"]),("AF018","AF071","overlap"))
        a = self.route("--trace --id AF071")["fields"]["items"][0]
        self.assertEqual((a["bytes"],a["mask"]),(2,"0x0000C000"))
        for query in ("--trace --id prior.AF097","--history 'armor schedule'","--trace --id AF097"):
            issue = self.route(query)["history"]["items"][0]
            self.assertEqual((issue["earlier"],issue["decision"],issue["revision"]),("prior.AF097","rejects","AF097"))

    def test_regional_seeds_and_empty_intersections(self):
        g = self.route("--regional-starts --region usa --mode Thumb --address 0x100054")
        r = g["starts"]["items"][0]
        self.assertEqual((r["start"],r["native_id"],r["dc_mode"]),("0x00100054","J12-00002","thumb"))
        for query in ("--region usa --address 0x100055","--region usa --mode A32 --address 0x100054"):
            self.assertEqual(self.route("--regional-starts "+query)["starts"]["total"],0)
        open_row = self.route("--regional-starts --address 100056 --region usa --unpaired")["starts"]["items"][0]
        self.assertIsNone(open_row["native_id"])
        self.assertIsNone(open_row["grade"])
        group = self.route("--regional-starts --family "+r["family"])
        self.assertEqual({r["region"] for r in group["starts"]["items"]},{"usa","eur","jpn"})
        self.assertEqual(self.route("--regional-starts")["starts"]["total"],105453)
        for region,count in (("jpn",34861),("usa",35296),("eur",35296)):
            result = self.route("--regional-starts --region "+region)
            self.assertEqual(result["starts"]["total"],count)
        for bad in ("--mode A32","--regional-starts --unpaired --grade A",
                    "--trace --history old --feature bug","--trace --direction out --links calls",
                    "--trace --id J12-99999","--trace --tag impossible","--trace --stage Q2 --search intro"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.route(bad)

    def test_resource_identity_and_related_implementations(self):
        readers = self.route("--resource EFL --region usa")["resource_methods"]["items"]
        self.assertEqual({r["class_name"] for r in readers},{"rEffectList"})
        self.assertEqual({r["region"] for r in readers},{"usa"})
        self.assertTrue({"read","delete","factory"}<={r["method"] for r in readers})
        for request in ("rEffectList","6D5AE854",".efl"):
            self.assertEqual(self.route("--resource "+request+" --region USA")["resource_methods"]["items"],readers)
        self.assertEqual(self.route("--resource not-a-pinned-asset.arc")["cases"]["total"],0)
        self.assertEqual({r["id"] for r in self.route("--resource pl_w14.arc")["cases"]["items"]},
                         {"case.valor","case.guard","case.arts"})
        self.assertEqual(self.route("--resource VGQ1")["cases"]["items"][0]["id"],"case.guild")
        self.assertEqual(self.route("--trace 'GP ring'")["cases"]["total"],1)
        self.assertEqual(self.route("--feature 'GP  RING'")["cases"]["items"][0]["id"], "case.gp-ring")
        self.assertIn("case.guard", {r["id"] for r in self.route("--feature bearing")["cases"]["items"]})
        self.assertEqual(self.route("--trace --id Q1")["cases"]["items"][0]["id"],"case.whetstone")
        g = self.route("--enemy-family 001")
        self.assertEqual(g["enemy_families"]["items"][0]["native_id"],"J12-14281")
        self.assertEqual(g["enemy_methods"]["total"],85)
        self.assertEqual(self.route("--trace --id mh4.fn.ai.action_accept")["roles"]["items"][0]["native_id"],
                         "J12-15799")

    def test_route_pagination_and_directions(self):
        for command,key in (("--feature outfits","startup"),("--trace --id J12-21199","callees"),
                            ("--structure EquipmentRecord","fields"),("--regional-starts","starts"),
                            ("--history native","history"),("--resource EFL","resource_methods")):
            with self.subTest(command=command):
                a = self.route(command+" --limit 2")[key]
                b = self.route(command+" --limit 1 --skip 1")[key]
                self.assertEqual(a["total"],b["total"])
                self.assertEqual(a["items"][1],b["items"][0])
        route = self.route("--trace --id J12-21199 --direction in")
        self.assertIn("callers",route)
        self.assertNotIn("callees",route)

    def test_refuse_unsafe_output_and_stale_cache(self):
        with self.assertRaises(ValueError):
            database.build(KB / "index.sqlite", self.w)
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory) / "copy.sqlite"
            conn = sqlite3.connect(tmp)
            conn.execute("CREATE TABLE meta(key TEXT,value TEXT)")
            conn.execute("INSERT INTO meta VALUES('format',?)", (str(database.FORMAT),))
            conn.execute("INSERT INTO meta VALUES('catalog','old')")
            conn.commit()
            conn.close()
            before = native_index.file_hash(tmp)
            with self.assertRaises(ValueError):
                database.open_cache(tmp)
            with self.assertRaises(FileExistsError):
                database.build(tmp, self.w)
            self.assertEqual(before, native_index.file_hash(tmp))


if __name__ == "__main__":
    unittest.main()
