from collections import Counter
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import placement as f


class Inputs(unittest.TestCase):
    def test_invariants(self):
        for l in f.LANG:
            common=f.sequence.system(l,"baseline")
            for pair in f.PAIRS:
                blocks={}
                for arm in f.ARMS:
                    raw=f.system(l,pair+"_"+arm)
                    self.assertTrue(raw.startswith(common+"\n\n"))
                    blocks[arm]=json.loads(raw[len(common):])["fields"]
                for a,b in (("XY","XY"),("YX","YX"),("UV","neutral")):
                    self.assertEqual(f.system(l,pair+"_"+a),f.sequence.system(l,pair+"_"+b))
                lookup=dict(zip("XYUV",blocks["XY"]+blocks["UV"]))
                for arm,vals in blocks.items():
                    expected=[lookup[k].copy() for k in arm[:2]]
                    if arm.endswith("swap"):
                        for i in (0,1):
                            expected[i]["id"]=lookup[arm[1-i]]["id"]
                    self.assertEqual(vals,expected)
                self.assertEqual(blocks["XYswap"][::-1],blocks["YXswap"])

    def test_jobs(self):
        jobs,maps,n=f.schedule("seed1")
        self.assertEqual(n,20)
        self.assertEqual(Counter(m["policy"] for m in maps.values()),dict.fromkeys(f.POLICIES,768))
        for key,model,raw,*_ in jobs:
            m=maps[key]
            self.assertEqual(m['arm'],'B')
            previous=f.sequence.body(dict(m,policy="baseline"))
            previous["messages"][0]["content"]=f.system(m["system"],m["policy"])
            self.assertEqual(json.loads(raw),previous)
            self.assertEqual(model,'gpt-6-luna')
