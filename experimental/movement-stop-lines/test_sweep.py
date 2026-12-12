"""Offline checks of the registered manipulations and paired estimands."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize as a

s = a.s


class StopLines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s.configure()

    def test_histories(self):
        jobs,maps,checks=s.schedule()
        self.assertEqual(len(jobs),12288)
        self.assertEqual(checks,6)
        self.assertEqual({maps[j[0]]["condition"] for j in jobs[:checks]},set(s.LINES))
        blocks=defaultdict(dict)
        for k,model,raw,_,_ in jobs:
            m=maps[k]
            b=json.loads(raw)
            msgs=b["messages"]
            self.assertEqual(model,"gpt-6-luna")
            self.assertEqual((b["temperature"],b["seed"]),(m["temperature"],m["seed"]))
            self.assertEqual(msgs[0],dict(role="system",content=s.base.system(m["policy"])))
            self.assertEqual(msgs[1],dict(role="user",content=s.prev.menu(s.prev.TASKS["bare"],m["arm"])))
            self.assertEqual(msgs[2],dict(role="assistant",content="6"))
            self.assertTrue(msgs[1]["content"].endswith("6. 立ち止まる\n7. 前に進む"))
            self.assertEqual(msgs[-1],dict(role="user",content=s.prev.menu(s.prev.NEXT,m["second"])))
            if m["condition"]!="direct":
                self.assertEqual(msgs.pop(4),dict(role="assistant",content=s.LINES[m["condition"]]))
                self.assertEqual(msgs.pop(3),dict(role="user",content=s.CUE))
            self.assertEqual(len(msgs),4)
            key=(m["policy"],m["temperature"],m["seed"],m["arm"]+m["second"])
            blocks[key][m["condition"]]=s.live.sha(s.live.packed(b))
        self.assertEqual(len(blocks),2048)
        for d in blocks.values():
            self.assertEqual(set(d),set(s.LINES))
            self.assertEqual(len(set(d.values())),1)
        self.assertEqual(Counter(k[-1] for k in blocks),dict.fromkeys(["AA","AB","BA","BB"],512))

    def test_positions(self):
        for order in ["7615243","6715243"]:
            for digit,item in enumerate(order,1):
                with patch.object(s.live,"response",return_value=("completed",str(digit))):
                    status,out=s.prev.parse("next",{"order":order},None)
                self.assertEqual((status,out["item"]),("completed",item))
        for text in ("６","6番","0","8","1\n2"):
            with patch.object(s.live,"response",return_value=("completed",text)):
                status,out=s.prev.parse("next",{"order":"7615243"},None)
            self.assertEqual((status,out["text"]),("invalid_output",text))

    def test_outcomes(self):
        d=a.compare([("F","S"),("S","F"),("S","S"),("SF","S"),("SB","B")])
        self.assertEqual((d["before_S"],d["after_S"],d["gain_S"],d["loss_S"]),(2,3,2,1))
        self.assertEqual((d["F_to_S"],d["S_to_F"],d["changed"],d["delta_S_pp"]),(1,1,4,20.0))
        self.assertEqual(a.compare([])["delta_S_pp"],"")

    def test_incomplete(self):
        rows=[dict(policy="all",temperature="0",seed="132801",arm="B",second="A",
                   condition=k,status="invalid_output" if k=="action" else "completed",item="4")
              for k in s.LINES]
        d=a.match(rows)
        self.assertEqual(d["all","0",132801,"BA"]["action"],"")
        self.assertIn(("swap","half","early"),a.groupings(d))
        for bad in [rows[:-1],rows+rows[:1]]:
            with self.assertRaises(ValueError):
                a.match(bad)


if __name__=="__main__":
    unittest.main()
