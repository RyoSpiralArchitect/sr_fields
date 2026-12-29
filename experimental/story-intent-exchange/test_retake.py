"""Recount prior observations and check all denominators with synthetic choices."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retake as b
from test_exchange import fixture

s,x,a=b.s,b.x,b.a


class Repeats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=b.historical()
        cls.mock={j[0][2:]:dict({k:str(v) for k,v in x.schedule(w)[1][j[0]].items()},item="Q")
                  for w in ("focal","partners") for j in x.schedule(w)[0]}
        cls.overlap=list(b.overlap(cls.mock,cls.before))

    def test_receipt_origins(self):
        for l,n in (("ja",7549),("en",7606)):
            r,=[r for r in self.overlap if r["lang"]==l and r["scene"]==r["variant"]=="all"]
            self.assertEqual((r["planned"],r["previous_valid"],r["untouched"]),(28800,6917,28800-n))
            self.assertEqual(r["new_from_untouched"]+r["new_from_failures"],21883)
            self.assertEqual(r["common"],6917)

    def test_coverage_of_direct_order_pairs(self):
        data=list(b.opening_summary(self.before,self.mock,fixture()))
        for l in s.LANG:
            for src,n in (("interim",8 if l=="ja" else 7),("retake",120),("fresh",240)):
                r,=[r for r in data if r['lang']==l and r['source']==src and r['comparison']=='order']
                self.assertEqual(r['n'],n)
                self.assertEqual(r['after_named'],5 if src=='interim' and l=='ja' else 0)

    def test_all_arms_identical(self):
        grid={k:{v:{b.old.CODE.get(t,t):("S" if v=="single" else "Q") for t in s.arms(k[3],v)}
                 for v in s.VARIANTS} for k in s.blocks()}
        one,two=b.old.tables(grid)["tests"]
        self.assertAlmostEqual(one['contrast'],0.)
        self.assertEqual(two['contrast'],0)
        self.assertEqual((one['n'],two['n']),(288,864))
        self.assertEqual((one['gate'],two['gate']),('fail','fail'))
        allrows=[r for r in b.six(grid) if r['scene']==r['lang']==r['arm']=='all']
        self.assertEqual((allrows[0]['n'],allrows[0]['ask_three']),(4320,4320))


if __name__=="__main__":
    unittest.main()
