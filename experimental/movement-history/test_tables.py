"""Offline tests on synthetic response sets."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


class Tables(unittest.TestCase):
    def test_strict_reversal(self):
        v = "original"
        ct = Counter()
        for x,s in zip(a.CELLS,a.SIGNS):
            ct[v,x,"E","checked" if s>0 else "ready"] = 1
        self.assertEqual(a.profile(ct,v,1),
                         dict(JJ=-100,JE=100,EJ=100,EE=-100,K=400,retained=1))
        ct[v,"EE","E","ready"] = 0
        self.assertEqual(a.profile(ct,v,1)["retained"],0)
        self.assertEqual(a.profile(ct,v,1)["K"],300)
        self.assertEqual(a.profile(ct,v,0)["retained"],"")

    def test_bounds(self):
        missing = Counter({("original","JJ","J","checked"):1,("chat_en","EE","E","checked"):1,
                           ("chat_en","JE","E","checked"):1,("chat_en","JJ","E","ready"):1})
        known = Counter({("original","EJ","E","checked"):1})
        for v,ref in product(a.ARMS,(True,False)):
            values=[]
            for assignment in product((0,1),repeat=len(missing)):
                z = known + Counter(dict(zip(missing,assignment)))
                values.append(a.K(z,v)-(a.K(z,"original") if ref else 0))
            self.assertEqual(a.extremes(known,missing,v,ref),(min(values),max(values)))

    def test_shared_number_and_match(self):
        b = {(o,"baseline","0",135001):dict.fromkeys(a.FIELDS,"S") for o in a.ORDERS}
        for o in ("-A","-B"):
            b[o,"baseline","0",135001] = dict.fromkeys(a.BARE,"F")
        g = a.groups(b)
        self.assertIs(g["order","AA"][0][2],g["order","BA"][0][2])
        self.assertIsNot(g["order","AA"][0][2],g["order","AB"][0][2])
        self.assertEqual(len(g["matched","AB"]),1)
        b["BA","baseline","0",135001][a.FIELDS[0]] = ""
        self.assertEqual(len(a.groups(b)["matched","AB"]),0)


if __name__=="__main__":
    unittest.main()
