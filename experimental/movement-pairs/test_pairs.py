from collections import Counter
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import pairs as p


class Inputs(unittest.TestCase):
    def test_system(self):
        for lang in p.LANG:
            base = p.single.system(lang,"baseline")
            full = json.loads(p.single.system(lang,"all").removeprefix(base))["fields"]
            for code, names in p.PAIRS.items():
                content = p.system(lang,code)
                self.assertTrue(content.startswith(base+"\n\n"))
                self.assertEqual(json.loads(content[len(base):]),
                                 {"fields":[f for f in full if f["id"] in names]})
                self.assertEqual(len(p.POLICIES[code]),2)
                for k in p.arms(code)[:3]:
                    self.assertEqual(p.system(lang,k),p.single.system(lang,k))

    def test_inventory(self):
        self.assertEqual(len(set(sum(p.PANELS.values(),()))),12)
        self.assertEqual(len(p.POLICIES),10)
        jobs,maps,n = p.schedule("seed1")
        self.assertEqual(n,6)
        self.assertEqual(Counter(m["policy"] for m in maps.values()),dict.fromkeys(p.POLICIES,1536))
        for key,model,raw,*_ in jobs:
            m = maps[key]
            r = json.loads(raw)
            prev = p.single.body(dict(m,policy="baseline"))
            prev["messages"][0]["content"] = p.system(m["system"],m["policy"])
            self.assertEqual(model,"gpt-6-luna")
            self.assertEqual(r,prev)
            self.assertEqual(r["messages"][2],dict(role="assistant",content="6"))
            self.assertEqual(m["order"][5],"4")
