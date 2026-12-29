"""Small examples for retake agreement and recoding of the unmentioned option."""
from importlib import import_module
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import repeatability as r
d=import_module("story-intent-exchange.diagnostics")
from test_exchange import fixture


class Supplement(unittest.TestCase):
    def test_follow_both_nouns_on_identical_literal_menu(self):
        g=fixture()
        k=next(k for k in g["en","ja"] if k.obj=="A" and k.order=="NUQ")
        for cue in ("ja","en"):
            g["en",cue][k]["open_fact"]="N"
        g["en","ja"][k._replace(obj="B",order="UNQ")]["open_fact"]="N"
        g["en","en"][k._replace(obj="B")]["open_fact"]="N"
        row=next(r for r in d.tracking_changes(g) if r["host"]=="en" and r["frame"]=="open_fact")
        self.assertEqual((row["n"],row["en"],row["ja_only"]),(720,0,1))

    def test_exact_and_companion(self):
        def row(choice,seed=142001,policy="x+y"):
            return dict(scene="shelf",lang="en",layout="QRS",temp="0.4",seed=str(seed),
                        policy=policy,item=choice,variant="single")
        previous=[row("Q"),row("R",142002),row("S",policy="none")]
        current=[row("Q"),row("S",142002),row("R",policy="y+x"),row("R",142002,"y+x"),
                 row("S",policy="none"),row("Q",142002,"none")]
        matched=list(r.matched(previous,current))
        allseeds=r.tally(matched,"seed")
        reverse=r.tally(matched[:2],"order")
        self.assertEqual((allseeds['n'],allseeds['exact_only'],allseeds['neither']),(3,2,1))
        self.assertEqual((reverse['exact_only'],reverse['alternative_only'],reverse['gap_pp']),(1,1,0))

    def test_shared_missing_and_no_change(self):
        examples=[((),u,v,w,z) for u,v,w,z in [('Q','Q','Q','Q'),('S','Q','R',''),('S','','S','S')]]
        self.assertEqual(r.tally(examples,'seed')['both'],1)
        self.assertEqual(r.tally(examples,'order')['n'],1)

    def test_exchange_alternative(self):
        g=fixture()
        entry=g['ja','ja']
        k=next(k for k in entry if k.obj=='B' and k.order=='UNQ')
        entry[k]['open_fact']='U'
        entry[k._replace(order='NUQ')]['open_fact']='N'
        rare,=[row for row in d.alternatives('sample',g) if row['U']]
        self.assertEqual((rare['object'],rare['menu'],rare['U_to_N']),('B','ABQ',1))

    def test_move_question_and_reverse_fields_as_a_matched_block(self):
        g=fixture()
        for k,row in g["en","en"].items():
            if k.arm=="bg" and k.order=="QNU":
                row["open_fact"]="N"
        # One missing Japanese response removes exactly its block everywhere in that frame.
        bad=next(k for k in g["ja","en"] if k.arm=="gb" and k.order=="NQU")
        g["ja","en"][bad]["open_fact"]=""
        rows=[r for r in d.question_positions(g) if r["axis"]=="all"]
        self.assertEqual(len(rows),48)
        self.assertTrue(all(r['n']==(95 if r['frame']=='open_fact' else 96) for r in rows))
        self.assertEqual([r["QN"] for r in rows if r["host"]==r["cue"]=="en" and
                          r["frame"]=="open_fact"],[47,0,0])
        self.assertEqual(sum(r["QN"] for r in rows),47)

    def test_matching_mixed_languages(self):
        g=fixture()
        for k,rw in g['ja','en'].items():
            rw['open_fact']='N'
        row=next(d.paired_mixtures(g))
        self.assertEqual((row['points'],row['increased'],row['n']),(50,1440,1440))
        v=next(d.mixture(g))
        self.assertEqual((v['QN'],v['points']),(1440,100))


if __name__=='__main__':
    unittest.main()
