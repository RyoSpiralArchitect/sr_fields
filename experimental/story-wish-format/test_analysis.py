"""Synthetic fixtures, never used as observations."""
from collections import defaultdict
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analysis as a
import criteria as c
import wish_diagnostics as diag
import overlap


def fixture():
    # A perfect language switch, invariant to formatting and Field order.
    return {(p,h):{slot:{k:("N" if k[1]=="ja" else "Q") for k in sorted(a.assignments(p))}
                    for slot in a.group_slots()} for p,h in a.FRAMES}


class Tables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=fixture()
        cls.results=a.summarize(cls.data)

    def test_language_and_support(self):
        decisions={(r["test"],r["panel"]):r["decision"] for r in self.results["criteria"]}
        for panel in ("main","fresh"):
            self.assertEqual(decisions["plain_repeat",panel],"met")
            self.assertEqual(decisions["reversal",panel],"missed")
        self.assertEqual(decisions["consistent","main"],"met")
        self.assertEqual(decisions["combined_gap","main"],"remaining")
        rows=[r for r in self.results["transitions"] if r["from_cue"]=="en" and r["to_cue"]=="ja"]
        self.assertTrue(rows and all(r['points']==100 and r["QN"]==r["n"] for r in rows))
        counts=[r for r in self.results["rates"] if r["axis"]=="all"]
        self.assertEqual((len(counts),sum(r["n"] for r in counts)),(56,80640))
        self.assertTrue(all(r["switch_change"]==0 for r in self.results["crossed"]))
        self.assertTrue(all(r["points"]==100 for r in self.results["tracking"]))
        for r in self.results["sensitivity"]:
            for name in ("missing_min","missing_max","resample_low","resample_high","omit_min","omit_max"):
                self.assertEqual(r[name],r["estimate"])

    def test_quotation_line_and_combined(self):
        rates={(cue,style):val for cue in a.s.LANG for style,val in
               zip(a.STYLE, (10,20,30,70) if cue=="en" else (70,70,70,70))}
        effects=a.effects(rates)
        self.assertEqual((effects["en_quote"],effects["en_line"],effects["en_interaction"]),(25,35,30))
        self.assertEqual(effects["switch_change"],-60)
        self.assertEqual(effects["plain_ja_minus_en_separate"],0)
        self.assertEqual(effects["switch_separate"],0)

    def test_first_and_last_at_fixed_suggestion_order(self):
        # Only the question moves. For A and B the relative order of N and U reverses.
        g=fixture()["fresh","en"]
        for k,r in g.items():
            pos=k.menu.index("Q")+1
            r["original","en","inline"]="N" if (k.policy,pos) in (("bg",1),("gb",3)) else "Q"
        b=a.question_blocks(g,"original")
        tables=defaultdict(list)
        c.reversal("fresh",b,tables)
        self.assertEqual((tables["criteria"][0]["decision"],tables["criteria"][0]["estimate"]),("met",200))
        for k,r in g.items():
            if k.obj=="B" and k.menu=="QBA" and k.policy=="gb":
                r["original","ja","line"]=""
        b=a.question_blocks(g,"original")
        out=defaultdict(list)
        a.positions("fresh","en","original",b,out)
        c.reversal("fresh",b,out)
        self.assertEqual(out["criteria"][0]["decision"],"insufficient")
        self.assertEqual(out["criteria"][0]["n"],72)
        self.assertEqual([r["n"] for r in out["reversal"] if r["axis"]=="suggestions"
                          and r["cue"]=="en" and r["style"]=="inline"],[24,48])
        self.assertEqual(out["sensitivity"][0]["missing_min"],100)

    def test_four_way_object_matches_need_sixteen_wish_answers(self):
        g=fixture()["main","en"]
        k=next(iter(g))
        g[k]["like","ja","line"]=""
        counts=[r for r in a.tracking("main","en",g) if r["axis"]=="all"]
        for r in counts:
            self.assertEqual(r["n"],719 if r["form"]=="like" else 720)
            self.assertEqual(r["ja_only"],r["n"])

    def test_exact_bounds_and_missing_non_endpoint(self):
        g=fixture()["fresh","en"]
        first,second,third=list(g)[:3]
        g[first]["original","ja","quote"]=""
        g[second]["original","ja","inline"]=""
        g[third]["original","en","inline"]=""
        stat=c.measure(g,c.paired(("original",),"ja","inline","en","inline"),1)
        self.assertEqual((stat["n"],stat["estimate"],stat["missing_max"]),(1437,100,100))
        self.assertAlmostEqual(stat["missing_min"],100*1438/1440)
        self.assertEqual(c.bounds({"missing":""},[("missing",1),("missing",-1)]),(0,0))
        crossing=next(a.crossing(self.data["main","en"],g,"objects"))
        self.assertEqual(crossing["n"],1437)

    def test_fully_unavailable_has_no_estimate(self):
        g=fixture()["main","en"]
        for r in g.values():
            r["like","ja","inline"]=""
        out=defaultdict(list)
        c.language("main",g,out)
        self.assertEqual(len(out["criteria"]),3)
        self.assertTrue(all(r["decision"]=="insufficient" and r["estimate"] is None for r in out["criteria"]))

    def test_crossover_at_the_margin(self):
        g=fixture()["main","en"]
        for j,r in enumerate(g.values()):
            for form in a.s.FORMS:
                r[form,"en","separate"]="N" if j<1296 else "Q"
        out=defaultdict(list)
        c.language("main",g,out)
        self.assertEqual([(r["test"],r["estimate"],r["decision"]) for r in out["criteria"]][1:],
                         [("consistent",10,"met"),("combined_gap",10,"remaining")])
        for r in g.values():
            r["appear","en","quote"]="N"
        out=defaultdict(list)
        c.language("main",g,out)
        self.assertEqual(out["criteria"][1]["decision"],"missed")

    def test_overlap_enumerates_exact_english_patterns(self):
        examples=[]
        for i in range(8):
            row={("like","en",style):"N" if i&(1<<k) else "Q"
                 for k,style in enumerate(a.STYLE[1:])}
            row["like","en","inline"]="U"
            for style in a.STYLE:
                row["like","ja",style]="N"
            examples.append(row)
        summary=overlap.signatures(examples,"like")
        self.assertEqual((summary["only_ja_all_formats"],summary["plain_ja_only"],
                          summary["any_marked_en"],summary["en_quote"]),(1,8,7,4))
        self.assertEqual(sum(v for k,v in summary.items() if k.startswith("pattern_")),8)
        self.assertEqual(summary["pattern_001"],1)

    def test_reciprocal_switches_on_common_support(self):
        grids=fixture()
        # Inline favors the JA sentence. Separate favors the mixed pair.
        for h in a.s.LANG:
            for row in grids["main",h].values():
                for form in a.s.FORMS:
                    for cue in a.s.LANG:
                        row[form,cue,"separate"]="N" if cue!=h else "Q"
        g=grids["main","ja"]
        g[next(iter(g))]["like","en","quote"]=""
        rows=list(overlap.bilingual(grids))
        self.assertEqual(len(rows),40)
        self.assertTrue(all(r["n"]==1439 for r in rows))
        estimates={(r["style"],r["contrast"]):r["estimate"] for r in rows if r["form"]=="mean"}
        self.assertEqual(estimates["inline","mixed_minus_same"],0)
        self.assertEqual(estimates["inline","ja_minus_en"],100)
        self.assertEqual(estimates["separate_minus_inline","mixed_minus_same"],100)
        self.assertEqual(estimates["separate_minus_inline","ja_minus_en"],-100)

    def test_artifact_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            tab=dict(criteria=self.results["criteria"])
            a.save(tab,"write",root)
            a.save(tab,"check",root)
            (root/"criteria.csv").write_text("wrong")
            with self.assertRaises(ValueError):
                a.save(tab,"check",root)

    def test_supplement_never_fills_a_disconnect(self):
        rows=[dict(id=str(n),menu="ABQ",item="",status="invalid_output") for n in range(3)]
        rows[-1]["status"]="RemoteDisconnected"
        codes=[dict(id="0",codepoint="U+FF11"),dict(id="1",codepoint="U+17E2")]
        digits=diag.chars(rows,codes)
        def choices(mode):
            return [r["item"] for r in diag.read_as(rows,digits,mode)]
        self.assertEqual(choices("nfkc"),["A","",""])
        self.assertEqual(choices("decimal"),["A","B",""])
        self.assertEqual(choices("strict"),["","",""])
        for bad in (codes[::-1],codes[:-1],codes+[dict(id="2",codepoint="U+FF11")],
                    [dict(id="0",codepoint="U+FF19"),codes[1]]):
            with self.assertRaises(ValueError):
                diag.chars(rows,bad)

    def test_order_reversal_at_group_level_and_within_a_block(self):
        data=fixture()
        g=data["main","en"]
        for k,r in g.items():
            if k.seed==144001 and k.policy=="bg" and k.menu.startswith("Q"):
                r["original","en","inline"]="N"
            if k.seed==144002 and k.policy=="gb" and k.menu.endswith("Q"):
                r["original","en","inline"]="N"
        first=next(diag.order_patterns(data))
        self.assertEqual((first["gain_flat"],first["flat_loss"],first["gain_loss"]),(8,8,0))
        for k,r in g.items():
            if k.seed==144001 and k.policy=="gb" and k.menu.endswith("Q"):
                r["original","en","inline"]="N"
        first=next(diag.order_patterns(data))
        self.assertEqual((first["gain_loss"],first["loss_gain"]),(8,0))


if __name__=="__main__":
    unittest.main()
