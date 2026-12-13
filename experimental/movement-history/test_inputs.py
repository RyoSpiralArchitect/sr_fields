"""Check intervention boundaries on all six input variants, offline."""
from collections import Counter
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import history as h


class Inputs(unittest.TestCase):
    def test_panel(self):
        jobs,meta,checks = h.schedule("seed1")
        self.assertEqual(checks,6)
        self.assertEqual(Counter(m["variant"] for m in meta.values()),
                         {**dict.fromkeys(h.ARMS,4096),"number":1024})
        for key,model,raw,*_ in jobs:
            m = meta[key]
            arm = m["variant"]
            req = json.loads(raw)
            msgs = req["messages"]
            self.assertEqual(model,"gpt-6-luna")
            self.assertEqual(req["seed"],m["seed"])
            self.assertEqual(msgs[-3]["content"],h.prev.CUE["ja"])
            self.assertEqual(msgs[-2]["content"],h.prev.LINES[m["insert"]][m["condition"]])
            self.assertEqual(msgs[-1]["content"],h.en.menu(h.prev.NEXT[m["question"]],m["order"],h.prev.ITEMS["ja"]))
            self.assertEqual(m["order"][5:],"43")
            ref = h.prior.body(dict(m,history="ja",last_menu="ja",
                                   first_order=m["first_order"] or h.ORDERS["A"],
                                   first_menu="ja" if arm=="number" else m["first_menu"]))
            expected = ref["messages"]
            if arm=="number":
                self.assertEqual((m["first_menu"],m["arm"],m["first_order"]),("-","-",""))
                del expected[1]
            elif arm=="reword":
                expected[1]["content"] = h.en.menu(h.prev.FIRST["ja"],m["first_order"],h.ALT[m["first_menu"]])
                self.assertEqual(len(set(h.ALT[m["first_menu"]].values())),7)
                self.assertNotEqual(msgs[1]["content"],h.en.menu(h.prev.FIRST["ja"],m["first_order"],h.prev.ITEMS[m["first_menu"]]))
            elif arm.startswith("chat_"):
                expected[3:3] = [dict(role=r,content=t) for r,t in zip(("user","assistant"),h.CHAT[arm])]
            elif arm=="system_ja":
                expected[0]["content"] = h.prev.system("ja",m["policy"])
            self.assertEqual(req,ref)
            self.assertEqual(msgs[1 if arm=="number" else 2],dict(role="assistant",content="6"))


if __name__=="__main__":
    unittest.main()
