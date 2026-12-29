"""Missing replies can move scheduled changes but cannot repair eligibility."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_missing as missing
import test_wish_tables as fixture


class Missing(unittest.TestCase):
    def test_bounds_attained(self):
        before,after=("en","en","original","inline"),("en","uk","original","inline")
        cases=[("N","Q"),("U","N"),("N",""),("","N"),("",""),("Q","Q")]
        grid={k:{before:x,after:y} for k,(x,y) in enumerate(cases)}
        r=missing.interval("main",grid,"plain","en","uk","original","inline",cutoff=10)
        values=[]
        for repl in product("NQ",repeat=4):
            fill=iter(repl)
            pairs=[(x or next(fill),y or next(fill)) for x,y in cases]
            values.append(100*sum((y=="N")-(x=="N") for x,y in pairs)/len(cases))
        self.assertEqual((r["lower_points"],r["upper_points"]),(min(values),max(values)))
        self.assertEqual((r["observed_pairs"],r["before_only"],r["after_only"],r["neither"]),(3,1,1,1))

    def test_counts_and_ambiguity(self):
        data=fixture.synthetic()
        rows=list(missing.components(data))
        self.assertEqual(Counter(x["test"] for x in rows),{"bilingual":24,"plain":25,"formats":64})
        for r in rows:
            expected=4320 if r["form"]=="mean" else 1440 if r["axis"]=="all" else 720
            self.assertEqual((r["planned"],r["observed_pairs"]),(expected,expected))
            self.assertEqual((r["lower_points"],r["upper_points"]),(100,100))
        empty=fixture.synthetic("missing")
        for r in missing.components(empty):
            self.assertEqual(r["neither"],r["planned"])
            self.assertEqual((r["lower_points"],r["upper_points"]),(-100,100))

    def test_concentrated_failures(self):
        base=dict(panel="fresh",seed="1",temp="1.0",menu="QBA",policy="none")
        rows=[dict(**base,object=i,status="completed") for i in "AB" for _ in range(12)]
        rows[0]["status"]="invalid_output"
        rows[1]["status"]="RemoteDisconnected"
        complete,partial=missing.losses(rows)
        self.assertEqual((complete["settings"],complete["valid_replies"]),(1,12))
        self.assertEqual((partial["settings"],partial["valid_replies"]),(1,10))
        self.assertEqual((partial["invalid_each"],partial["other_each"]),(1,1))


if __name__=="__main__":
    unittest.main()
