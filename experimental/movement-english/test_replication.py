"""Offline checks of English request equivalence and contrast directions."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as a

c,p=a.c,a.p


class DesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c.configure()

    def test_registered_sentence_changes(self):
        jobs,maps,_=c.fixed("sentences")
        blocks=defaultdict(set)
        for k,_,raw,*_ in jobs:
            m=maps[k]
            body=json.loads(raw)
            self.assertEqual(m["order"][5:],"43")
            self.assertEqual(m["first_order"][5:],"43")
            msgs=body["messages"]
            self.assertEqual(msgs[2],dict(role="assistant",content="6"))
            if m["condition"]!="direct":
                self.assertEqual(msgs.pop(4),dict(role="assistant",content=c.LINES[m["condition"]]))
                self.assertEqual(msgs.pop(3),dict(role="user",content=c.CUE))
            self.assertEqual(len(msgs),4)
            self.assertEqual(msgs[-1]["content"],c.menu(c.NEXT,m["order"]))
            blocks[m["arm"],m["second"],m["policy"],m["temperature"],m["seed"]].add(c.live.sha(c.live.packed(body)))
        self.assertEqual(len(blocks),2048)
        self.assertEqual(set(map(len,blocks.values())),{1})

    def test_verbatim_histories(self):
        jobs,maps,_,_,_=c.build("next")
        first=a.archive(c.HERE/"results/core/first")
        why=a.archive(c.HERE/"results/core/why")
        bodies={k:json.loads(b) for k,_,b,*_ in jobs}
        for key,m in maps.items():
            msgs=bodies[key]["messages"]
            parent="6" if m["task"]=="fixed" else first[m["parent"]]["text"]
            self.assertEqual(msgs[2]["content"],parent)
            if m["reason_id"]:
                self.assertEqual(msgs[4]["content"],why[m["reason_id"]]["text"])
            if m["path"]=="delayed":
                sibling=bodies[key.replace("-delayed-","-direct-")]
                self.assertEqual(dict(bodies[key],messages=msgs[:3]+msgs[-1:]),sibling)

    def test_english_labels(self):
        self.assertEqual(c.ITEMS["7"],p.wording("stand-stop-compact-0-0")[0])
        self.assertEqual(c.menu(c.NEXT,"7615243").splitlines()[-2:],["6. Stop","7. Move forward"])
        for panel in p.PANELS:
            jobs,maps,_=p.choices(panel)
            for k,_,raw,*_ in jobs:
                b=json.loads(raw)
                prompt=b["messages"][1]["content"]
                self.assertFalse(any(0x3040<=ord(ch)<=0x9fff for ch in prompt))
                lines=prompt.split("\n\n")[1].splitlines()
                self.assertEqual(len(set(x[3:] for x in lines)),7)
                self.assertEqual(b["messages"][0]["content"],c.system(maps[k]["policy"]))
            if panel=="reasons":
                self.assertEqual(len(set(m["menu"] for m in maps.values())),149)

    def test_switches(self):
        d=a.switches([("F","S"),("S","S"),("R","L"),("SF","S")],"S")
        self.assertEqual((d["n"],d["before"],d["after"],d["gain"],d["loss"],d["changed"],d["delta_pp"]),
                         (4,1,3,2,0,3,50))
        self.assertEqual(a.switches([],"F")["delta_pp"],"")


if __name__=="__main__":
    unittest.main()
