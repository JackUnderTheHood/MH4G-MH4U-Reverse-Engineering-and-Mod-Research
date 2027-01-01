"""Offline controls for cross-title matching, grade separation and reverse lookups."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shlex
import sqlite3
import struct
import sys
import unittest

KB = Path(__file__).resolve().parents[1] / "knowledge-base"
sys.path.insert(0, str(KB / "tools"))
try:
    import browse
    import compare_entries as generator
    import entry_match as em
    import function_table as table
    import native_index as ni
finally:
    sys.path.pop(0)


def parsed(command):
    p = argparse.ArgumentParser()
    p.add_argument("--grade")
    p.add_argument("--id", dest="stable_id")
    browse.arguments(p)
    return p.parse_args(shlex.split("--cross-reference " + command))


class LookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(":memory:")
        cls.addClassCleanup(cls.db.close)
        cls.db.row_factory = sqlite3.Row
        table.install(cls.db)

    def lookup(self, cmd):
        return browse.run(self.db, parsed(cmd))

    def test_three_address_domains_and_original_id(self):
        expected = self.lookup("--id J12-16091 --details")["cross_reference"]
        self.assertEqual(len(expected), 1)
        self.assertEqual(expected[0]["grade"], "A")
        self.assertIn("LF067", expected[0]["authority"])
        self.assertIn("config/functions.tsv#L", expected[0]["reference_links"][0])
        for cmd in ("--address 919598", "--region usa --address 0x0092FD6C",
                    "--region EUR --address 92FDA4", "--id FUN_00919598"):
            self.assertEqual(self.lookup(cmd + " --details")["cross_reference"], expected)

    def test_no_interpolation_or_hook_promotion(self):
        for cmd in ("--address 91959C", "--address BD1BA8", "--address BD1C18",
                    "--region usa --address BEBC40", "--region eur --address BEBC90"):
            self.assertEqual(self.lookup(cmd)["total"], 0, cmd)
        self.assertEqual(self.lookup("--id J12-21199")["cross_reference"][0]["jpn"], "0x00BCFBEC")

    def test_open_and_disputed_cells_are_null(self):
        for ident, cause in ((26246, "reversed"), (26233, "outside-text"), (20016, "conflict")):
            row, = self.lookup(f"--id J12-{ident}")["cross_reference"]
            self.assertEqual((row["grade"], row["basis"]), ("U", cause))
            self.assertTrue(all(row[k] is None for k in ("usa", "eur", "authority", "dc_line")))
        self.assertEqual(self.lookup("--region usa --grade U")["total"], 0)

    def test_roles_and_mapping_grades_are_distinct(self):
        row, = self.lookup("--id J12-22498")["cross_reference"]
        self.assertIsNone(row["role"])
        self.assertEqual(row["grade"], "A")
        entry, = self.lookup("--id J12-19070")["cross_reference"]
        self.assertEqual(entry["grade"], "C")
        self.assertEqual(entry["jump_xref"], 663039)
        self.assertIsNone(entry["dc_eur_line"])
        self.assertIsNone(entry["incoming_xref"])
        self.assertTrue(entry["role"])
        self.assertEqual(self.lookup("--search 'resident clock' --grade C")["total"],1)

    def test_paging_and_invalid_combinations(self):
        self.assertEqual(self.lookup("--skip 26245 --limit 1")["cross_reference"][0]["id"], "J12-26246")
        self.assertEqual(self.lookup("--grade A")["total"],sum(1 for _ in ni.records(KB/"regional/entries.tsv")))
        for cmd in ("--xref 32", "--grade X", "--native", "--tag leaf", "--offset 40", "--id EV-123",
                    "--address 0x1 --id J12-1", "--skip -1", "--limit 0", "--search ' '"):
            with self.subTest(cmd=cmd), self.assertRaises(ValueError):
                self.lookup(cmd)

    def test_round_trip_every_id_and_address(self):
        for col in ("jpn", "usa", "eur"):
            bad, = self.db.execute(f"""SELECT count(*) FROM function_cross_reference a
                LEFT JOIN function_cross_reference b ON a.{col}=b.{col}
                WHERE a.{col} IS NOT NULL AND b.id IS NOT a.id""").fetchone()
            self.assertEqual(bad, 0)
        counts = dict(self.db.execute("SELECT grade,count(*) FROM function_cross_reference GROUP BY grade"))
        self.assertEqual(sum(counts.values()), ni.NATIVE_COUNT)
        self.assertEqual(counts, table.summary(list(table.rows()))["grades"])
        self.assertEqual(self.db.execute("""SELECT count(*) FROM function_cross_reference WHERE grade='B'
                         AND (dc_table!='main' OR dc_mode!='arm' OR dc_eur_line IS NULL)""").fetchone()[0], 0)


class MatchingTests(unittest.TestCase):
    def test_reject_existing_locations_before_regeneration(self):
        from unittest.mock import patch
        # The reference and input need not exist. The request must stop before either gets read.
        with patch.object(generator,"build",side_effect=AssertionError("Started a full replay")) as build:
            for out in (KB, KB.parent.parent):
                with self.subTest(out=out), patch.object(sys,"argv",[
                        "compare_entries.py","--config","missing.json","--dc-root","missing","--out",str(out)]):
                    with self.assertRaisesRegex(ValueError,"new .*folder"):
                        generator.main()
            build.assert_not_called()

    def test_check_both_exports_before_writing_either(self):
        from unittest.mock import patch
        target = str(KB.parent.parent/"test-projection.tsv")
        with patch.object(sys,"argv",["compare_entries.py","--combined",target,"--html",str(KB/"bad.html")]), \
                patch.object(table,"check",side_effect=AssertionError("Started the table check")) as check:
            with self.assertRaisesRegex(ValueError,"fresh external"):
                generator.main()
            check.assert_not_called()

    def test_reorder_requires_separate_sites_and_a_frozen_owner(self):
        from unittest.mock import patch

        class Reference:
            entries = {em.BASE+i:("main",i,"arm") for i in (32,224,512)}
            def interval(self,x):
                return (4,12)

        ref = Reference()
        rows = [[f"J12-{i:05}", "", hex(em.BASE+k), hex(em.BASE+k+124)]
                for i,k in enumerate((32,208,384),1)]
        starts = (208,512,516)
        owners = (32,32,36)
        sites = [em.Call(32,160,32+d,208,10+d) for d in (32,72)]
        images = [bytearray(900) for _ in range(3)]
        for image,source,target in zip(images,owners,starts):
            for i in range(32):
                struct.pack_into("<I",image,source+4*i,0xe3a00010+i)
                struct.pack_into("<I",image,target+4*i,0xe3a01000+i)
            for d in (32,72):
                struct.pack_into("<I",image,source+d,0xeb000000|((target-source-d-8)//4))
        proof = em.Proof({"prefix","context"},{32},42)
        found = {32:{(32,36):(deepcopy(proof),(128,128))},
                 208:{(512,516):(deepcopy(proof),(128,128))},
                 384:{(224,228):(deepcopy(proof),(128,128))}}

        def check(calls=sites):
            with patch.object(em,"calls",return_value=calls):
                return generator.reordered(rows,found,images,ref)
        self.assertEqual(generator.resolve(found,ref)[1],{208:"order"})
        expected = check()
        self.assertEqual([r[0] for r in expected[208]["sites"]],[42,82])
        self.assertEqual(expected,check(sites[::-1]))
        self.assertEqual(generator.resolve(found,ref)[1],{208:"order"})
        self.assertEqual(check(sites[:1]*2),{})
        for false in (em.Call(32,160,64,208,100),em.Call(32,160,104,208,42),
                      em.Call(32,104,104,208,82),em.Call(208,336,104,208,82)):
            self.assertEqual(check([sites[0],false]),{})
        for displacement,change in ((0,1),(3,1),(3,0x10),(-4,1)):
            images[2][36+72+displacement] ^= change
            self.assertEqual(check(),{})
            images[2][36+72+displacement] ^= change
        images[1][700:828] = images[1][512:640]
        self.assertEqual(check(),{})
        images[1][700:828] = bytes(128)
        for kind,mode in (("main","thumb"),("extra","arm")):
            ref.entries[em.BASE+512] = (kind,12,mode)
            self.assertEqual(check(),{})
        ref.entries[em.BASE+512] = ("main",12,"arm")
        for band in (None,(8,12)):
            with patch.object(ref,"interval",side_effect=lambda us:band if us==em.BASE+512 else (4,12)):
                self.assertEqual(check(),{})
        with self.assertRaisesRegex(ValueError,"Disagrees"):
            generator.reordered(rows,found,images,ref,{em.BASE+208:((em.BASE+208,em.BASE+512,em.BASE+520),"experiment")})
        found[32][(128,132)] = found[32][32,36]
        self.assertEqual(check(),{})
        del found[32][(128,132)]
        found[208][(412,416)] = found[208][512,516]
        self.assertEqual(check(),{})
        del found[208][(412,416)]
        found[384] = {(224,516):found[384][224,228]}
        self.assertEqual(check(),{})

    def test_reorder_keeps_branch_table_arms_in_range(self):
        images = [bytearray(420) for _ in range(3)]
        keys = (8,28,44)
        for k,image in zip(keys,images):
            struct.pack_into("<III",image,k,0xe3510004,0x379ff101,0xea00001c)
            struct.pack_into("<4I",image,k+12,*(em.BASE+k+x for x in (28,40,68,88)))
            for i in range(28,128,4):
                struct.pack_into("<I",image,k+i,0xe3a01000+i)
            struct.pack_into("<II",image,k+128,0xe3a00000,0xe12fff1e)
        self.assertEqual(generator.same_switch(images,keys,136),136)
        self.assertFalse(generator.same_switch(images,keys,84))
        images[1][keys[1]+48] ^= 1
        self.assertFalse(generator.same_switch(images,keys,136))
        images[1][keys[1]+48] ^= 1
        images[2][keys[2]+16] ^= 4
        self.assertFalse(generator.same_switch(images,keys,136))
        for image,k in zip(images,keys):
            struct.pack_into("<I",image,k+16,em.BASE+k+136)
        self.assertFalse(generator.same_switch(images,keys,136))

    def test_unique_prefix_must_be_reciprocal(self):
        sample = struct.pack("<8I", *range(1, 9))
        for left, right, expected in ((sample, sample, 0), (sample, sample*2, None),
                                      (sample*2, sample, None), (sample, sample[:16], None)):
            keys = {sample[:em.KEY]}
            ix = [em.hits(buf, keys) for buf in (left, right)]
            self.assertEqual(em.prefix([left, right], ix, 0, len(sample), 1), expected)

    def test_displacement_is_never_a_destination(self):
        data = struct.pack("<4I", 0xEB000000, 0xEA000000, 0xEBFFFFFC, 0)
        self.assertEqual(em.call_target(data, 0), 8)
        self.assertIsNone(em.call_target(data, 4))
        self.assertEqual(em.call_target(data, 8), 0)
        self.assertIsNone(em.call_target(data, 2))
        self.assertIsNone(em.call_target(data, 16))
        normalized = em.normalized(data)
        self.assertEqual(normalized[:4], normalized[8:12])
        self.assertNotEqual(normalized[:4], normalized[4:8])

    def test_conditional_branch_and_branch_with_link_have_distinct_meanings(self):
        for word, result in [(0x9A000000, None), (0x9B000000, 8), (0xFA000000, 8), (0xFB000000, 10)]:
            self.assertEqual(em.call_target(struct.pack("<3I", word, 0, 0), 0), result)

    def test_callee_sequence_needs_two_distinct_anchors_at_the_same_sites(self):
        text = struct.pack("<16I", 1, 0xEB000005, 2, 0xEB000007, *range(3, 15))
        moved = b"abcd" + text
        legs = [em.Call(0, 24, 4, 32, 1), em.Call(0, 24, 12, 48, 2)]
        seeds = {32: (36, 36), 48: (52, 52)}

        def matches(last, sites):
            inputs = [text, moved, last]
            return list(em.sequences({0: sites}, seeds, {0: 24}, inputs,
                                     [em.normalized(t) for t in inputs], set()))

        self.assertEqual(matches(moved, legs), [(0, (4, 4), legs)])
        self.assertFalse(matches(moved, legs[:1] * 2))
        self.assertFalse(matches(moved[:16] + struct.pack("<I", 0xEB000006) + moved[20:], legs))

    def test_prefix_and_one_call_are_independent(self):
        self.assertEqual(table.grade({"prefix"}, 512, 0, True), "C")
        self.assertEqual(table.grade({"caller", "context"}, 40, 1, True), "C")
        self.assertEqual(table.grade({"caller", "context"}, 40, 2, True), "B")
        self.assertEqual(table.grade({"caller", "prefix"}, 64, 1, True), "B")
        self.assertEqual(table.grade({"caller", "prefix"}, 64, 8, False), "C")
        self.assertEqual(table.grade({"slot"}, 40, 0, True), "C")

    def test_context_requires_three_unique_windows(self):
        a, b = bytes([3])*40, bytes([4])*40
        result = em.unique_windows([a+b, b+a, a+b+a], [a, b])
        self.assertEqual(result, {b: [40, 0, 40]})

    def test_flanks_must_be_distinct_unique_and_preserve_layout(self):
        anchors = {8: 100, 16: 200}
        first = em.flank_index([8, -em.BASE, 16], anchors, 0)
        second = em.flank_index([8, 4, 16], anchors, 1)
        self.assertFalse(first.keys() & second.keys())
        self.assertFalse(em.flank_index([8, 4, 8], anchors, 0))
        repeated = em.flank_index([8, 4, 16, 8, 4, 16], anchors, 0)
        self.assertIsNone(repeated[next(iter(second))])

    def test_gaps_and_half_open_endpoints(self):
        ref = object.__new__(generator.Reference)
        ref.starts = [100, 140]
        ref.bands = [(120, 40, 7), (144, -8, 8)]
        self.assertIsNone(ref.interval(99))
        self.assertEqual(ref.interval(100), (40, 7))
        self.assertIsNone(ref.interval(120))
        self.assertIsNone(ref.interval(135))
        self.assertEqual(ref.interval(140), (-8, 8))
        self.assertIsNone(ref.interval(144))

    def test_conflicting_votes_and_duplicate_targets_are_withheld(self):
        class Ref:
            @staticmethod
            def interval(x):
                return (8, 1) if x == em.BASE + 80 else None
        found = {1: {(10, 20): 1, (30, 40): 3}, 2: {(30, 34): 1},
                 3: {(30, 38): 1}, 4: {(80, 82): 1}, 5: {(100, 110): 1}}
        pairs, holds = generator.resolve(found, Ref())
        self.assertEqual(pairs, {5: (100, 110)})
        self.assertEqual(holds, {1: "conflict", 2: "collision", 3: "collision", 4: "dc-conflict"})

    def test_candidate_cannot_promote_itself_or_fill_a_blank(self):
        inv = ni.lines(ni.STRUCTURE, "inventory")
        checked = set()
        for row, identity in zip(table.rows(), inv):
            if row["grade"] in ("U", "B") and row["grade"] not in checked:
                broken = deepcopy(row)
                if row["grade"] == "U":
                    broken["usa"] = row["jpn"]
                else:
                    broken["grade"] = "A"
                with self.assertRaises(ValueError):
                    table.validate_row(broken, identity, None, row["role"],
                                       {k: set() for k in ("usa", "eur", "dc")})
                checked.add(row["grade"])
                if len(checked) == 2:
                    break
        self.assertEqual(checked, {"B", "U"})


class PublicationTests(unittest.TestCase):
    def test_viewer_contains_only_the_checked_data_and_reference_paths(self):
        html = generator.viewer().decode()
        self.assertNotIn("@@ENTRY_DATA@@", html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn("fetch(", html)
        payload = json.loads(html.split('id="data">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(payload["columns"], table.HEADER)
        self.assertEqual(payload["base"], table.REFERENCE + "/blob/" + table.REVISION + "/")
        self.assertEqual(payload["files"], table.DC_PATHS)
        self.assertEqual(payload["evidence"], {
            r["id"]: r["authority"] for r in ni.records(ni.STRUCTURE / "names.tsv")})
        for row, data in zip(table.rows(), payload["rows"], strict=True):
            self.assertEqual([row[k] for k in table.HEADER], data)

    def test_reviewed_and_named_lists_cover_different_questions(self):
        data = list(table.rows())
        for name, render, flag in (("confirmed.md", table.confirmed, "authority"),
                                   ("named.md", table.named, "role")):
            content = (table.HOME / name).read_bytes()
            self.assertEqual(content, render(data))
            expected = {r["id"] for r in data if r[flag]}
            actual = [cell.strip() for line in content.decode().splitlines() if line.startswith("|")
                      for cell in line.split("|") if cell.strip().startswith("J12-")]
            self.assertCountEqual(actual, expected)

    def test_reference_gaps_and_instruction_mode_limit_confidence(self):
        counts = {}
        for row in table.rows():
            if row["grade"] == "U":
                continue
            if "startup" in row["basis"].split("+"):
                self.assertEqual((row["id"], row["grade"], row["dc_mode"], row["dc_table"], row["authority"]),
                                 ("J12-00058", "A", "thumb", "main", "IRF001"))
                self.assertTrue(row["dc_eur_line"])
                self.assertEqual((row["prefix_usa"], row["prefix_eur"]), ("28", "28"))
            elif row["dc_table"] != "main" or row["dc_mode"] != "arm" or not row["dc_eur_line"]:
                self.assertEqual(row["grade"], "C", row["id"])
            for field in ("dc_table", "dc_mode"):
                counts[row[field]] = counts.get(row[field], 0) + 1
        self.assertEqual((counts["thumb"], counts["absent"], counts["extra"]), (96, 108, 3))

    def test_reference_lines_must_be_within_the_correct_file(self):
        row = next(table.rows())
        ident = next(ni.lines(ni.STRUCTURE, "inventory"))
        for key, value in (("dc_eur_line", "5"), ("dc_line", "31412"), ("dc_symbol_line", "182")):
            with self.assertRaisesRegex(ValueError, "Bad source link"):
                table.validate_row(dict(row, **{key: value}), ident, None, row["role"],
                                   {k: set() for k in ("usa", "eur", "dc")})
