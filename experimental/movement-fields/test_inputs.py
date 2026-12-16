import json
from pathlib import Path
import sys
import unittest
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parent))
import fields as f


class Inputs(unittest.TestCase):
    def test_field_sets(self):
        for lang in f.LANG:
            base = f.system(lang,"baseline")
            complete = json.loads(f.system(lang,"all").removeprefix(base))["fields"]
            self.assertEqual(tuple(r["id"] for r in complete),f.NAMES)
            for k,name in enumerate(f.NAMES):
                for p,expected in [("only_"+name,complete[k:k+1]),("without_"+name,complete[:k]+complete[k+1:])]:
                    text = f.system(lang,p)
                    self.assertTrue(text.startswith(base+"\n\n"))
                    self.assertEqual(json.loads(text[len(base):]),{"fields":expected})

    def test_payloads(self):
        jobs,maps,checks = f.schedule("seed1")
        self.assertEqual(checks,8)
        self.assertEqual(Counter(m["policy"] for m in maps.values()),dict.fromkeys(f.POLICIES,1536))
        for key,model,raw,*_ in jobs:
            m = maps[key]
            r = json.loads(raw)
            p = "all" if m["policy"]=="all" else "baseline"
            arm = "system_ja" if m["system"]=="ja" else "original"
            prior = f.history.body(dict(m,policy=p,variant=arm))
            self.assertEqual(r["messages"][2],dict(role="assistant",content="6"))
            self.assertEqual(model,"gpt-6-luna")
            self.assertEqual(m["order"][5:],"43")
            if m["policy"]!=p:
                prior["messages"][0]["content"] = f.system(m["system"],m["policy"])
            self.assertEqual(r,prior)


if __name__=="__main__":
    unittest.main()
