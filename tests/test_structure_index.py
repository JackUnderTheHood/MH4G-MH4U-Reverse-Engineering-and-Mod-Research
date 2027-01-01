"""Verify structure views, field lifetimes and evidence boundaries without private files."""
import csv
import json
from pathlib import Path
import sqlite3
import sys
import unittest

KB = Path(__file__).resolve().parents[1]/"knowledge-base"


class StructureIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path[:0] = [str(KB),str(KB/"tools")]
        try:
            import database
            import query
            import sheets
            import structure_index as si
            cls.si = si
            w = sheets.load(query.load_catalog())
            cls.summary = si.check(w)
            cls.db = sqlite3.connect(":memory:")
            cls.addClassCleanup(cls.db.close)
            database.fill(cls.db,w)
            si.verify(cls.db)
        finally:
            del sys.path[:2]

    def test_count_claims_instead_of_equal_addresses(self):
        meta = json.loads((KB/"fields/registry/summary.json").read_text(encoding="utf8"))
        self.assertEqual(self.summary,meta)
        for category,n in meta["categories"].items():
            self.assertEqual(self.db.execute("SELECT count(*) FROM field_card WHERE category=?",
                                             (category,)).fetchone()[0],n)
        row = self.db.execute("SELECT count(*),count(offset),count(CASE WHEN offset IS NOT NULL THEN bytes END),count(mask) "
                              "FROM field_card WHERE category='claim' AND grade='A'").fetchone()
        self.assertEqual(tuple(row),(meta["confirmed"],meta["confirmed_offsets"],meta["confirmed_sized"],
                                     meta["confirmed_masks"]))

    def test_access_pages_match_sql_including_the_split(self):
        expected = self.summary["link_pages"]
        self.assertEqual(expected[0],"fields/registry/links.tsv")
        self.assertGreater(len(expected),1)
        self.assertEqual(self.si.link_pages(self.si.LINK_ROWS),expected[:1])
        self.assertEqual(self.si.link_pages(self.si.LINK_ROWS+1),expected[:2])
        source = []
        for name in expected:
            with (KB/name).open(encoding="utf8",newline="") as stream:
                rows = csv.reader(stream,delimiter="\t",quoting=csv.QUOTE_NONE)
                self.assertEqual(next(rows),self.si.USE)
                for row in rows:
                    if row[5]:
                        row[5] = int(row[5],0)
                    source.append(tuple(v if v!="" else None for v in row))
        stored = self.db.execute("SELECT * FROM field_use ORDER BY rowid")
        for position,(record,result) in enumerate(zip(source,stored,strict=True),1):
            self.assertEqual(record,tuple(result),f"Access row {position}")

    def test_review_advice_has_an_example_on_the_same_base(self):
        self.assertFalse(self.db.execute(
            "SELECT 1 FROM structure_card s LEFT JOIN field_card f "
            "ON f.id=s.example AND f.structure=s.structure WHERE s.confirmed>0 AND s.lifetime IS NULL "
            "AND (s.before_use IS NULL OR f.id IS NULL OR f.grade!='A')").fetchone())
        row = self.db.execute("SELECT lifetime,before_use FROM structure_card WHERE "
                              "structure='struct.motion.motion-layer'").fetchone()
        self.assertIsNone(row[0])
        self.assertIn("clip",row[1])

    def test_same_label_different_bases(self):
        rows = self.db.execute("SELECT structure,bytes FROM field_card WHERE id IN ('QF260','QNF046') "
                               "AND owner='QuestResult' AND offset=4")
        self.assertEqual(dict(rows),{"struct.qol.QuestResult":1,"struct.quests.QuestResult":4})
        self.assertTrue(self.db.execute("SELECT 1 FROM field_comparison WHERE src='QNF046' "
                                        "AND dst='QF260' AND relation='separate'").fetchone())

    def test_quest_word_and_profile_input(self):
        for field,here,west in (("QNF031",0xAD4C,0xAD50),("QNF032",0xAD48,0xAD4C),
                                ("MF228",0xAD4C,0xAD4C),("QNF033",0xD480,0xDC88)):
            self.assertEqual(dict(self.db.execute("SELECT region,offset FROM field_region WHERE id=?",(field,))),
                             {"jpn":here,"usa":west,"eur":west})
        rows = set(tuple(r) for r in self.db.execute(
            "SELECT relation,native_id FROM field_use WHERE id='QNF031' AND region='jpn'"))
        self.assertTrue({("write","J12-14064"),("write","J12-13786"),("read","J12-01458")}<=rows)
        self.assertNotIn(("write","J12-13957"),rows)
        self.assertTrue(self.db.execute("SELECT 1 FROM field_use WHERE id='QNF032' AND relation='write' "
                                        "AND native_id='J12-13957'").fetchone())

    def test_no_ownership_from_displacement_or_listing(self):
        self.assertIsNone(self.db.execute("SELECT 1 FROM field_card WHERE category IN ('collision','rejected') "
                                          "AND (structure IS NOT NULL OR readers IS NOT NULL OR writers IS NOT NULL)"
                                          " LIMIT 1").fetchone())
        self.assertIsNone(self.db.execute("SELECT 1 FROM field_use WHERE position='identity_only'").fetchone())
        self.assertIsNone(self.db.execute("SELECT 1 FROM field_card WHERE id='QF377' AND grade='A'").fetchone())
        self.assertTrue(self.db.execute("SELECT 1 FROM field_card WHERE id='EXF003' AND grade='A'").fetchone())

    def test_header_stride_and_observer_stay_separate(self):
        def sizes(key):
            return tuple(self.db.execute("SELECT offset,bytes FROM field_card WHERE id=?",(key,)).fetchone())
        header,window = sizes("HF035")
        index,width = sizes("HF036")
        first,rows = sizes("WCF055")
        self.assertEqual((header+first,header+window,index,width),(0xC0,0x180,0x180,4))
        self.assertEqual(first+rows,window)
        self.assertEqual(sizes("HF101"),(26,2))
        self.assertEqual(set(map(tuple,self.db.execute(
            "SELECT relation,native_id FROM field_use WHERE id='HF101' AND region='jpn'"))),
            {("write","J12-17281")})
        self.assertEqual(sizes("QF157"),(0x236,184))
        self.assertEqual(sizes("WSF028"),(0x236,182))

    def test_capacity_bases_and_list_end(self):
        field = dict(self.db.execute("SELECT id,offset FROM field_card"))
        size = dict(self.db.execute("SELECT id,bytes FROM field_card"))
        self.assertEqual(field["AF002"]+field["WCF051"],field["QF268"])
        self.assertEqual(field["QF268"]+size["QF268"],field["AF004"])
        self.assertEqual(field["AF005"]+field["AF010"],field["AF007"])
        self.assertEqual(size["AF007"],28*1500)
        self.assertEqual(size["WCF051"],4*1400)
        self.assertEqual(field["WCF069"]+size["WCF069"],field["MF133"])
        self.assertEqual(size["WCF069"],148*128)
        self.assertIsNone(size["AF002"])
        self.assertIsNone(size["GF070"])
        self.assertEqual(size["DF120"],152)
        self.assertEqual(size["RF158"],4)

    def test_width_limits_and_masks_reach_sql(self):
        self.assertEqual(tuple(self.db.execute(
            "SELECT offset,bytes,mask FROM field_card WHERE id='HF146'").fetchone()),(84,4,0x07FF07FF))
        self.assertEqual(tuple(self.db.execute(
            "SELECT bytes,mask FROM field_card WHERE id='HF161'").fetchone()),(4,0xFFF))
        for path in ("widths","width-questions"):
            with (KB/"fields"/(path+".tsv")).open(encoding="utf8",newline="") as f:
                for item in csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE):
                    length,limits = self.db.execute("SELECT bytes,limits FROM field_card WHERE id=?",
                                                  (item["field"],)).fetchone()
                    self.assertIn(item["scope"],limits)
                    self.assertIn(item["corroboration"],limits)
                    self.assertEqual(length,int(item["bytes"]) if "bytes" in item else None)
                    self.assertEqual("Size open." in limits,length is None)

    def test_scalar_widths_and_shapes(self):
        self.assertEqual(self.si.width("sample","u16[3][4]"),24)
        self.assertEqual(self.si.width("sample","pointer"),4)
        self.assertIsNone(self.si.width("sample","u16[]"))
        self.assertIsNone(self.si.width("sample","record[4]"))
        self.assertEqual(self.si.width("QF263","record[48]"),192)


if __name__=="__main__":
    unittest.main()
