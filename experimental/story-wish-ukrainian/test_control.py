"""Control comparisons do not pair unrelated historical and current seed labels."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import control as c


class BilingualControl(unittest.TestCase):
    def test_equal_rules_across_disjoint_seeds(self):
        old=c.previous()
        rows=list(c.compare(old,old))
        self.assertEqual(len(rows),24)
        self.assertTrue(all(r["old48_n"]==1426 and r["between"]==0 and r["support_shift"]==0 for r in rows))
        self.assertEqual((rows[0]["old48_before"],rows[0]["old48_after"]),(393,1093))
        self.assertTrue(set(k.seed for k in old).isdisjoint(c.g.study.SEEDS))

    def test_ukrainian_missing_shifts_only_full_support(self):
        def outcomes(y,uk):
            data={a:"Q" for a in c.g.study.conditions("main")}
            data["en","ja","original","inline"]=y
            data["uk","en","like","line"]=uk
            return data
        old={1:outcomes("N","N"),2:outcomes("N","N")}
        now={3:outcomes("Q","N"),4:outcomes("N","")}
        first=next(c.compare(old,now))
        self.assertEqual((first["old48_points"],first["new48_points"],first["new108_points"]),(100,50,0))
        self.assertEqual((first["between"],first["support_shift"]),(-50,-50))
        row=next(c.compare(old,{4:now[4]}))
        self.assertEqual((row["new48_n"],row["new108_n"]),(1,0))
        self.assertIsNone(row["support_shift"])


if __name__=="__main__":
    unittest.main()
