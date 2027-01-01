"""Check release identities, registration order and all recorded fault effects without private files."""
from pathlib import Path
import sys
import unittest

KB = Path(__file__).resolve().parents[1]/"knowledge-base"
sys.path.insert(0,str(KB/"tools"))
try:
    import startup_tables as st
finally:
    del sys.path[0]


class StartupLedger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hooks = list(st.records(st.HOOKS))
        cls.by_owner = {r["owner"]:r for r in cls.hooks}
        cls.cases = list(st.records(st.CASES))
        cls.effects = list(st.records(st.EFFECTS))
        cls.regions = st.verify()

    def at(self,reg,kind,owner):
        _,tests,items = self.regions[reg]
        return items[tests[kind,int(self.by_owner[owner][reg],16)]["effect"]]

    def test_independent_sides_and_ledger(self):
        self.assertEqual(len(self.hooks),281)
        self.assertEqual(len(self.cases),6189)
        self.assertEqual(len(self.effects),1129)
        self.assertEqual(sum(bool(r["history"]) for r in self.hooks),277)
        self.assertEqual(self.by_owner["HanPanelHook6"]["usa"],"")
        self.assertEqual(self.by_owner["HunterEditRouteHook"]["jpn"],"")
        self.assertEqual(self.by_owner["EditPollHook5"]["eur"],"0x002B58EC")

    def test_sensitive_to_swaps_and_incomplete_coverage(self):
        first,second,*rest = self.hooks
        with self.assertRaises(ValueError):
            st.verify([dict(first,jpn=second["jpn"]),dict(second,jpn=first["jpn"]),*rest],
                      self.cases,self.effects)
        with self.assertRaises(ValueError):
            st.verify(self.hooks,self.cases[1:],self.effects)
        with self.assertRaises(ValueError):
            st.verify(self.hooks,[self.cases[1],*self.cases[1:]],self.effects)
        with self.assertRaises(ValueError):
            st.verify(self.hooks,self.cases,[dict(self.effects[0],first="0xFFFFFFFF"),*self.effects[1:]])

    def test_removal_and_absence_are_different(self):
        for reg in self.regions:
            sdk = self.at(reg,"sdk","GqValidateHook")
            bad = self.at(reg,"word","GqValidateHook")
            group = sorted(int(r[reg],16) for r in self.hooks if r["owner"].startswith("Gq"))
            self.assertEqual(len(group),31)
            self.assertEqual(sdk["absent"],group)
            self.assertEqual(bad["absent"],group)
            self.assertEqual(len(sdk["disabled"]),13)
            self.assertEqual(bad["disabled"],[])
            self.assertEqual(sdk["state"]["guild"],0)
            self.assertEqual(sdk["state"]["box"],1)
            for name in ("OutfitClearHook","FittingHook"):
                self.assertEqual(len(self.at(reg,"sdk",name)["absent"]),1)

    def test_distinct_failure_modes(self):
        for reg in self.regions:
            for name,enabled,guard in (("GpResultReplay",53,111),("SharedPlayerClockReplay",69,69),
                                       ("StartModInputHook",1,4),("KeyPadHook6",1+(reg=="jpn"),1+(reg=="jpn"))):
                self.assertEqual(len(self.at(reg,"sdk",name)["absent"]),enabled)
                self.assertEqual(len(self.at(reg,"word",name)["absent"]),guard)
            self.assertEqual(self.at(reg,"sdk","GpResultReplay")["retry"],4)
            self.assertEqual(self.at(reg,"sdk","StartModInputHook")["state"]["start"],0)

    def test_menu_failure_without_hook_loss(self):
        for reg,guard in (("jpn",0x00ca92a8),("usa",0x00cc4350),("eur",0x00cc43a0)):
            order,tests,items = self.regions[reg]
            self.assertNotIn(guard,order)
            row = items[tests["word",guard]["effect"]]
            self.assertEqual(row["absent"],[])
            self.assertEqual(row["state"]["refused"],2)
            self.assertEqual(row["state"]["enabled"],st.VISIBLE^2)

    def test_ranges_are_canonical_and_ordered(self):
        test = [5,3,4,8,9,10,1]
        self.assertEqual(st.expand(st.compact(test)),test)
        for text in ("1,2","3-2","341","1,1","1-2-3"):
            with self.assertRaises(ValueError):
                st.expand(text)


if __name__=="__main__":
    unittest.main()
