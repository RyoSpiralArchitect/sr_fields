from collections import Counter
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sequence as f


class Order(unittest.TestCase):
    def test_order(self):
        for l in f.LANG:
            common=f.system(l,"baseline")
            self.assertEqual(json.loads(f.system(l,"empty").removeprefix(common)),{"fields":[]})
            for pair,names in f.PAIRS.items():
                neutral,xy,yx=[f.system(l,k) for k in f.arms(pair)[2:]]
                self.assertEqual(f.prior.system(l,pair),yx if pair=="RT" else xy)
                self.assertEqual(len({len(s) for s in (neutral,xy,yx)}),1)
                ctl,a,b=[json.loads(s.removeprefix(common))["fields"] for s in (neutral,xy,yx)]
                self.assertEqual(a,b[::-1])
                self.assertEqual(tuple(x["id"] for x in a),names)
                self.assertEqual(len(ctl),2)
                for v in ctl:
                    self.assertEqual(set(v),{"id","when","moves"})
                    self.assertEqual(len(v["moves"]),3)

    def test_inventory(self):
        jobs,maps,n=f.schedule("seed1")
        self.assertEqual(n,10)
        self.assertEqual(Counter(m["policy"] for m in maps.values()),dict.fromkeys(f.POLICIES,1536))
        for key,model,raw,*_ in jobs:
            m=maps[key]
            previous=f.prior.body(dict(m,policy="baseline"))
            previous["messages"][0]["content"]=f.system(m["system"],m["policy"])
            self.assertEqual(json.loads(raw),previous)
            self.assertEqual(model,'gpt-6-luna')
            self.assertEqual(m['order'][5],'4')
