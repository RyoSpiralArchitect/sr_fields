"""Unit tests on constructed response cubes, no provider calls."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as a


class Contrasts(unittest.TestCase):
    def test_reversed_effect(self):
        for axis in a.AXES:
            pos = a.AXES.index(axis)
            counts = Counter({(x,i,t):int(x[pos]=="E" and ((i=="J") == (t=="ready")))
                              for x,i,t in a.FIELDS})
            for other in a.AXES:
                r = a.contrast(counts,a.CONTRASTS[other],1)
                self.assertEqual(r["R"],200 if other==axis else 0)
                if other==axis:
                    self.assertEqual((r["D_J"],r["D_E"]),(-100,100))
            self.assertEqual(a.reversal(counts,a.CONTRASTS["M_minus_Q"]),
                             {"M":2,"Q":-2}.get(axis,0))
            self.assertEqual(a.reversal(counts,a.CONTRASTS["MxQ"]),0)

    def test_joint(self):
        counts = Counter({(x,i,t):int(x[2:]=="EE" and i=="J" and t=="ready")
                          for x,i,t in a.FIELDS})
        for term,v in [("M",0.5),("Q",0.5),("MxQ",1),("M_at_QE",1),("Q_at_MJ",0)]:
            self.assertEqual(a.reversal(counts,a.CONTRASTS[term]),v)

    def test_paths_count_and_sum(self):
        counts = Counter({(x,i,t):int(x in ("EEEE","JEJJ") and i=="J" and t=="ready")
                          for x,i,t in a.FIELDS})
        rows = list(a.paths(a.AXES,lambda x,y:a.contrast(counts,{x:-1,y:1},100),a.pp,1))
        self.assertEqual(len(rows),4)
        self.assertAlmostEqual(sum(r["R"] for r in rows),100,places=5)

    def test_missing(self):
        counts = Counter({("EEEE","E","checked"):1})
        missing = Counter({("JJJJ","E","checked"):1,("EEEE","J","ready"):1})
        self.assertEqual(a.bounds(counts,missing,a.CONTRASTS["HLMQ"],1),
                         dict(R_min=0,R_max=200))
        self.assertEqual(a.bounds(counts,missing,a.CONTRASTS["M_minus_Q"],1),
                         dict(R_min=0,R_max=0))

    def test_matched(self):
        b = {(o,"baseline","0",s):dict.fromkeys(a.FIELDS,"F")
             for o in a.ORDERS for s in (134001,134002)}
        b["BA","baseline","0",134001][a.FIELDS[3]] = ""
        split = a.parts(b)
        for o in a.ORDERS:
            self.assertEqual(len(split["matched",o]),1)
            self.assertEqual(len(split["order",o]),2)


if __name__ == "__main__":
    unittest.main()
