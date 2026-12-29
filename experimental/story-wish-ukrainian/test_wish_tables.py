"""Synthetic fixtures isolate matching, counterexamples and exact decision boundaries."""
from collections import defaultdict
from itertools import product
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_tables as t
g,sc,model=t.g,t.score,t.wish_structure


def synthetic(kind="mixed"):
    rng=random.Random(2241)
    def answer(h,c):
        if kind=="missing":
            return ""
        if kind=="random":
            return rng.choice("NNQUQQ")
        return "N" if (h!=c if kind=="mixed" else c=="uk") else "Q"
    return {p:{k:{(h,c,f,s):answer(h,c) for h,c,f,s in g.study.conditions(p)}
               for k in g.slots()} for p in g.PANELS}


class Analysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=synthetic()
        cls.results=t.summarize(cls.data)

    def test_inventory(self):
        tables=self.results
        self.assertEqual(len(tables["raw"]),120)
        self.assertEqual(sum(r["n"] for r in tables["raw"]),172800)
        self.assertEqual(len(tables["criteria"]),10)
        self.assertEqual(len(tables["sensitivity"]),80)
        self.assertTrue(all(r["decision"]=="met" for r in tables["criteria"]))
        for r in tables["support"]:
            self.assertEqual(r["n"],r["planned"])
            self.assertEqual(r["responses_per_setting"],108 if r["panel"]=="main" else 12)

    def test_mixing_and_literal_pairs(self):
        for r in self.results["matrix"]:
            self.assertEqual((r["all_mixed_only"],r["all_same_only"],r["positive"]),(1440,0,6))
            self.assertEqual((r["mixed_minus_same"],r["same_0_mixed_6"]),(100,1440))
        for r in self.results["reciprocal"]:
            self.assertEqual((r["gain_gain"],r["mixed_minus_same"],r["second_minus_first"]),(1440,100,0))
        for r in self.results["tracking"]:
            self.assertEqual((r["before"],r["after"],r["gain"]),(0,r["n"],r["n"]))
        for r in self.results["transitions"]:
            self.assertEqual(r["QN"] if r["source"]==r["host"] else r["NN"],r["n"])
        for r in self.results["format"]:
            self.assertEqual((r["same_line"],r["switched_quote"],r["switched_interaction"]),(0,0,0))

    def test_language_preference_is_not_mixing(self):
        full=synthetic("uk")["main"]
        rec=sc.reciprocal(full,"en","uk","original","inline")
        self.assertEqual((rec["mixed_minus_same"],rec["second_minus_first"],rec["gain_loss"]),(0,100,1440))
        cell=sc.all_languages(full,"original","inline")
        self.assertEqual((cell["positive"],cell["mixed_minus_same"]),(2,0))

    def test_missing_and_pairwise_sensitivity(self):
        grid=synthetic()["main"]
        a,b,c=list(grid)[:3]
        grid[a]["ja","en","like","line"]=""
        grid[b]["en","uk","original","inline"]=""
        grid[c]["en","en","original","inline"]=""
        stats=sc.sensitivity(grid,g.complete(grid),"en","uk","original","inline")
        self.assertEqual((stats["n"],stats["pair_n"],stats["valid_draws"]),(1437,1438,4000))
        self.assertEqual((stats["points"],stats["pair_points"],stats["missing_max"]),(100,100,100))
        self.assertAlmostEqual(stats["missing_min"],100*1438/1440)
        self.assertEqual(len(g.complete(g.paired_mentions(grid,"en","original"))),718)
        self.assertEqual(len(g.complete(g.paired_mentions(grid,"en","like"))),720)
        self.assertEqual(len(g.complete(g.paired_mentions(grid,"ja","like"))),719)

    def test_one_missing_block_can_change_a_denominator(self):
        grid=synthetic()["main"]
        # One nuisance answer excludes a whole 72-reply block for one host and form.
        key=g.Slot(145001,.4,"B","QBA","gb")
        grid[key]["uk","ja","appear","quote"]=""
        blocks=g.order_blocks(grid,"uk","appear")
        self.assertEqual((len(blocks),len(g.complete(blocks)),len(next(iter(blocks.values())))),(96,95,72))
        self.assertEqual(len(g.complete(g.order_blocks(grid,"uk","original"))),96)
        self.assertEqual(len(g.complete(g.order_blocks(grid,"ja","appear"))),96)
        self.assertEqual(len(g.complete(g.paired_mentions(grid,"uk","appear"))),719)

    def test_changes_in_one_block_and_on_average(self):
        grid=synthetic()["main"]
        for k,r in grid.items():
            pos=k.menu.index("Q")
            # Disjoint groups change with Q first vs last.
            if (k.seed==145001 and pos==0 and k.policy=="bg" or
                k.seed==145002 and pos==2 and k.policy=="gb"):
                r["uk","uk","original","inline"]="N"
        def report():
            out=defaultdict(list)
            t.question(out,"main",grid,"uk","original")
            return next(r for r in out["order"] if r["axis"]=="all" and r["cue"]=="uk" and r["style"]=="inline")
        r=report()
        self.assertEqual((r["gain_flat"],r["flat_loss"],r["gain_loss"]),(8,8,0))
        self.assertTrue(r["first"]>0>r["last"])
        for k,u in grid.items():
            if k.seed==145001 and k.menu.endswith("Q") and k.policy=="gb":
                u["uk","uk","original","inline"]="N"
        self.assertEqual(report()["gain_loss"],8)

    def test_exact_threshold_and_negative_splits(self):
        grid=synthetic()["main"]
        for i,u in enumerate(grid.values()):
            for f,s in product(g.FORMS,g.STYLES):
                u["en","uk",f,s]="N" if i%10==0 else "Q"
        def decisions():
            return [r for r in sc.decisions("main",grid,grid,sc.contrasts("main",grid))
                    if r["host"]=="en" and r["cue"]=="uk"]
        self.assertEqual([r["decision"] for r in decisions()],["met","met"])
        next(iter(grid.values()))["en","uk","original","inline"]="Q"
        self.assertEqual([r["decision"] for r in decisions()],["missed","missed"])
        for k,u in grid.items():
            u["en","uk","original","inline"]="N" if k.item=="A" else "Q"
        self.assertEqual(decisions()[0]["decision"],"missed")
        self.assertEqual(decisions()[0]["estimate"],50)

    def test_coverage_gate(self):
        grid=self.data["main"]
        for size,status in ((1367,"insufficient"),(1368,"met"),(0,"insufficient")):
            full=dict(list(grid.items())[:size])
            tests=sc.decisions("main",grid,full,sc.contrasts("main",full))
            self.assertEqual({r["decision"] for r in tests},{status})
        missing=synthetic("missing")["fresh"]
        stats=sc.sensitivity(missing,{},"en","uk","original","inline")
        self.assertEqual((stats["missing_min"],stats["missing_max"],stats["points"]),(-100,100,None))
        self.assertEqual(stats["valid_draws"],0)

    def test_digit_readings_and_failures(self):
        rows=[dict(id=str(n),menu="ABQ",object="A",status="invalid_output",text="",item="",position="")
              for n in range(3)]
        rows[-1]["status"]="RemoteDisconnected"
        codes=[dict(id="0",codepoint="U+FF11"),dict(id="1",codepoint="U+17E2")]
        digits=g.same_projection(rows,codes)
        self.assertEqual([[g.role(r,m,digits) for r in rows] for m in g.MODES],
                         [["","",""],["N","",""],["N","U",""]])
        for bad in (codes[::-1],codes[:-1],codes+[dict(id="2",codepoint="U+FF11")],
                    [dict(id="0",codepoint="U+0041"),codes[1]]):
            with self.assertRaises(ValueError):
                g.same_projection(rows,bad)
        with self.assertRaises(ValueError):
            g.role(dict(rows[0],status="completed",text="1",item="B",position="1"))
        with self.assertRaises(ValueError):
            g.role(dict(rows[1],item="A"))

    def test_changed_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            t.save("criteria",self.results["criteria"],"write",out)
            t.save("criteria",self.results["criteria"],"check",out)
            (out/"criteria.csv").write_bytes(b"bad")
            with self.assertRaises(ValueError):
                t.save("criteria",self.results["criteria"],"check",out)


class Structure(unittest.TestCase):
    def test_additive_offsets_cancel(self):
        p={(h,c):.1+.2*g.LANG.index(h)+.05*g.LANG.index(c) for h,c in model.CELLS}
        x=model.contrasts(p)
        for value in x.values():
            self.assertAlmostEqual(value,0)
        for estimates in model.fit(p).values():
            for k,v in p.items():
                self.assertAlmostEqual(estimates[k],v)

    def test_cycle_and_pair_effects(self):
        p={(h,c):.2+.3*(h!=c)+.1*({h,c}=={"uk","ja"}) for h,c in model.CELLS}
        baseline=model.fit(p)
        self.assertAlmostEqual(model.contrasts(p)["span"],.1)
        self.assertAlmostEqual(model.contrasts(p)["cycle"],0)
        directed={k:v+.08*((k in model.CYCLE)-(k[::-1] in model.CYCLE)) for k,v in p.items()}
        self.assertAlmostEqual(model.contrasts(directed)["cycle"],.16)
        for k in p:
            self.assertAlmostEqual(model.fit(directed)["pairs"][k],p[k])
            self.assertAlmostEqual(model.fit(directed)["one_switch"][k],baseline["one_switch"][k])

    def test_predictions_and_omissions(self):
        grid=synthetic()["main"]
        folds=list(model.fold_rows(grid))
        scores=[r for r in model.pool(folds) if r["seed"]=="all"]
        self.assertEqual([r["n"] for r in scores],[155520]*4)
        self.assertAlmostEqual(scores[0]["brier"],2/9)
        self.assertAlmostEqual(scores[1]["brier"],0)
        self.assertEqual(scores[1]["folds_improved"],12)
        subset={k:r for k,r in grid.items() if k.seed!=145001}
        self.assertTrue(all(r["brier"] is None for r in model.pool(list(model.fold_rows(subset)))
                            if r["seed"]=="all"))

    def test_no_test_label_leak(self):
        grid=synthetic()["main"]
        for k,r in grid.items():
            if k.seed==145001:
                for cond in r:
                    r[cond]="Q" if r[cond]=="N" else "N"
        scores=list(model.pool(list(model.fold_rows(grid))))
        record=next(r for r in scores if r["seed"]==145001 and r["model"]=="nine_rates")
        self.assertEqual(record["brier"],1)


if __name__=="__main__":
    unittest.main()
