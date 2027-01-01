"""Check independent lifetime examples, channel ambiguity and input identities."""
from collections import Counter
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import gp_envelope as gp
finally:
    sys.path.pop(0)


class Envelopes(unittest.TestCase):
    def test_gain_and_last_visit(self):
        self.assertEqual(tuple(len(q)-1 for q in gp.ROWS),(8,10,20,7,11))
        self.assertEqual([gp.update(gp.u32(v),i,1)[3] for i,v in enumerate(gp.PRESENT)],[128,103,121,94,255])
        self.assertEqual([gp.update(gp.u32(gp.PRESENT[2]),2,t)[3] for t in range(20)],
                         [135,121,109,97,85,75,65,56,48,40,33,26,21,16,12,8,5,2,1,0])
        self.assertEqual([r[3] for r in gp.ROWS[2][-2:]],[1,0])
        self.assertEqual([r[2:] for r in gp.trajectory(1,1,2)],
                         [(1,1,0),(2,1,1),(3,1,0),(3,1,1),(4,0,0)])
        self.assertEqual(gp.clip_time(4,1),gp.single(.99999))
        self.assertGreater(gp.clip_time(4,2),1.27)
        self.assertLess(gp.clip_time(6,4),2)

    def test_non_unique_fit(self):
        rows = list(gp.examples())
        self.assertEqual([row[2] for row in rows],list(range(18)))
        self.assertEqual(len(set(st for st,_,_ in rows)),18)
        modes = Counter()
        for st,_,a in rows:
            base = gp.defaults(gp.PRIOR,st,a)
            self.assertEqual(base,list(map(gp.u32,gp.BASES)))
            self.assertEqual([gp.update(c,j,1) for j,c in enumerate(base)],list(map(gp.u32,gp.ENDPOINTS)))
            modes[gp.defaults(gp.PRESENT,st,a)[2][0]] += 1
        self.assertEqual(modes,{187:4,188:5,189:4,190:4,191:1})
        self.assertEqual([c[0] for c in gp.defaults(gp.PRIOR,gp.single(.008),0)],[252,227,252,252,252])

    def test_mixed_inputs(self):
        p = Mock()
        p.read_bytes.return_value = b"duplicate"
        with self.assertRaisesRegex(ValueError,"six different"):
            gp.survey({},[p]*6)
        with self.assertRaisesRegex(ValueError,"Release identity"):
            gp.load_release({"package_sha256":gp.digest(b"original")},b"other",None)
        with self.assertRaisesRegex(ValueError,"Historical input"):
            gp.historical(None,None,b"not the earlier list",{})

    def test_ledgers(self):
        data = gp.check()
        self.assertEqual(len(data),7)
        for name,count in (("cases",158),("owner_steps",3160),("live_visits",8046),("color_visits",8040),
                           ("generator_steps",8836),("early_removal",6),("first_writes",790)):
            self.assertEqual(sum(r[name] for r in data.values()),count)
        with patch.object(gp,"LEDGER") as f:
            data["archive-jpn"]["early_removal"] = 1
            f.read_text.return_value = json.dumps(data)
            with self.assertRaisesRegex(ValueError,"totals"):
                gp.check()
            del data["archive-jpn"]
            f.read_text.return_value = json.dumps(data)
            with self.assertRaisesRegex(ValueError,"coverage"):
                gp.check()
