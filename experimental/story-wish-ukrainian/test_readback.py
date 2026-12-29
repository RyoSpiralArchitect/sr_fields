"""Post-review comparisons retain complete panels and paired language changes."""
from collections import Counter
import csv
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import readback as r


class ReviewRecount(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=r.summarize()

    def test_orders(self):
        rows=self.data["review_order"]
        self.assertEqual(len(rows),130)
        for row in rows:
            self.assertEqual(row["NU_after"]-row["NU_before"],row["QNU"]+row["NQU"]+row["NUQ"])
            self.assertEqual(row["UN_after"]-row["UN_before"],row["QUN"]+row["UQN"]+row["UNQ"])
            self.assertAlmostEqual(row["difference"],row["U_first"]-row["N_first"])
            self.assertEqual(row["each_side"],3*row["blocks"])
        focus=[x for x in rows if x["host"]=="ja" and x["cue"]=="en" and x["seed"]=="all"]
        self.assertEqual([x["blocks"] for x in focus],[238,231,173])
        self.assertEqual([(x["NU_gain"],x["NU_loss"]) for x in focus],[(43,46),(44,37),(35,33)])
        self.assertEqual([(x["UN_gain"],x["UN_loss"]) for x in focus],[(251,1),(256,2),(197,1)])

    def test_policy_per_arm(self):
        rows=self.data["review_policy"]
        self.assertEqual(len(rows),1080)
        with (r.g.OUT/"transitions.csv").open(newline="") as src:
            recorded={(x["panel"],x["value"],x["host"],x["target"],x["form"],x["style"]):x
                      for x in csv.DictReader(src) if x["axis"]=="policy" and x["host"]==x["source"]}
        for x in rows:
            if x["support"]=="within_policy" and x["wave"]=="three":
                y=recorded.pop(tuple(x[f] for f in ("panel","policy","host","cue","form","style")))
                for key in ("n","before","after"):
                    self.assertEqual(x[key],int(y[key]))
        self.assertEqual(recorded,{})
        matched=[x for x in rows if x["wave"]=="three" and x["support"]=="all_five"]
        self.assertEqual(Counter(x["n"] for x in matched),{251:360,282:40})

    def test_predictions(self):
        rows=self.data["review_prediction"]
        self.assertEqual(len(rows),260)
        for x in rows:
            self.assertTrue(0<=x["brier"]<=1)
            if x["seed"]=="all":
                self.assertEqual(x["n"],147744)
                self.assertEqual(x["folds_improved"],None if x["model"]=="additive" else 12)
        compare={(x["split"],x["model"]):x["brier"] for x in rows if x["seed"]=="all"}
        self.assertAlmostEqual(compare["relative_order","nine_rates"],.125474,places=6)


if __name__=="__main__":
    unittest.main()
