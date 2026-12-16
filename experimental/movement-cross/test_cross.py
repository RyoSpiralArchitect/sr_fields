"""Offline invariants on raw requests and the complete-block analysis."""
from collections import Counter,defaultdict
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a

c=a.c


class FrozenInputs(unittest.TestCase):
    def test_only_intended_differences(self):
        jobs,maps,ncheck=c.schedule("seed1")
        self.assertEqual(ncheck,3)
        self.assertEqual(Counter(m["kind"] for m in maps.values()),dict(main=20480,bridge=2048,direct=2048))
        groups=defaultdict(dict)
        for k,model,raw,_,_ in jobs:
            b=json.loads(raw)
            m=maps[k]
            self.assertEqual(model,"gpt-6-luna")
            self.assertEqual(b["seed"],m["seed"])
            msgs=b.pop("messages")
            self.assertEqual(msgs[2],dict(role="assistant",content="6"))
            self.assertEqual([r["role"] for r in msgs],["system","user","assistant"]+
                             ([] if m["kind"]=="direct" else ["user","assistant"])+["user"])
            self.assertEqual(msgs[0]["content"],c.system(m["system"],m["policy"]))
            for index,arm in [(1,"arm"),(-1,"second")]:
                order=c.ORDERS[m[arm]]
                actual=msgs[index]["content"].split("\n\n")[1].splitlines()
                self.assertEqual(actual,[f"{i}. {c.ITEMS[m['user']][k]}" for i,k in enumerate(order,1)])
                self.assertEqual(order[5:],"43")
            if m["kind"]=="main":
                self.assertEqual(msgs[3]["content"],c.CUE[m["user"]])
                self.assertEqual(msgs[4]["content"],c.LINES[m["insert"]][m["condition"]])
                self.assertNotIn("English",msgs[3]["content"])
                self.assertNotIn("日本語",msgs[3]["content"])
            groups[a.blockkey(m)][a.key(m)]=(c.live.sha(c.live.packed(b)),tuple(x["content"] for x in msgs))
        self.assertEqual(len(groups),512)
        for histories in groups.values():
            self.assertEqual(len(histories),48)
            self.assertEqual(len(set(x[0] for x in histories.values())),1)
            for axis,indices in zip(a.AXES,({1,3,5},{0},{4})):
                for x,y in a.edges(axis):
                    for t in c.CONDITIONS:
                        i,j=histories[x,t][1],histories[y,t][1]
                        self.assertEqual({n for n,(u,v) in enumerate(zip(i,j)) if u!=v},indices)
            for x in a.CELLS:
                for t in a.MAIN:
                    main=histories[x,t][1]
                    self.assertEqual(main[:3]+main[-1:],histories[x[:2]+"-","direct"][1])
                    if x in ("JJJ","EEE"):
                        orig=histories[x,"old_"+t][1]
                        self.assertEqual([i for i,(u,v) in enumerate(zip(main,orig)) if u!=v],[3])

    def test_old_cues_equal_archive_except_seed(self):
        tests={}
        for l,src in (("ja",c.ja.schedule()),("en",c.en.fixed("sentences"))):
            j,meta,_=src
            for k,_,raw,*_ in j:
                r=meta[k]
                if r["seed"]==c.ja.SEEDS[0] and r["condition"] in ("direct",*a.MAIN):
                    b=json.loads(raw)
                    b.pop("seed")
                    tests[l,r["arm"],r["second"],r["temperature"],r["policy"],r["condition"]]=b
        matched=0
        for m in c.schedule("seed1")[1].values():
            if m["seed"]!=a.SEEDS[0] or m["kind"]=="main" or m["user"]!=m["system"]:
                continue
            b=c.body(m)
            b.pop("seed")
            self.assertEqual(b,tests[m["user"],m["arm"],m["second"],m["temperature"],m["policy"],m["condition"]])
            matched+=1
        self.assertEqual(matched,len(tests))

    def test_digit_validation(self):
        for digit in ["1","2","6","7","8","６","6.","6\n7",""]:
            with patch.object(c.live,"response",return_value=("completed",digit)):
                status,r=c.en.prev.parse("seed1",{"order":"7615243"},None)
            if digit in list("1234567"):
                self.assertEqual(r["item"],"7615243"[int(digit)-1])
            else:
                self.assertEqual(status,"invalid_output")


class Estimands(unittest.TestCase):
    def test_pure_terms(self):
        for term in a.TERMS:
            cube={x:int(all(x[a.AXES.index(z)]=="E" for z in term)) for x in a.CELLS}
            self.assertEqual(a.contrast(cube,term),1)
            if len(term)==1:
                for other in set(a.TERMS)-{term}:
                    self.assertEqual(a.contrast(cube,other),0)
        self.assertEqual(a.contrast({x:1 for x in a.CELLS},"UFI"),0)

    def test_missing_bounds(self):
        b={(x,t):"F" for x in a.CELLS for t in a.MAIN}
        b["EJJ","checked"]="S"
        self.assertTrue(a.full(b))
        self.assertEqual(a.bounds([(1,b)],"U"),(25,25))
        b["EEE","ready"]=""
        self.assertFalse(a.full(b))
        self.assertEqual(a.bounds([(1,b)],"U"),(0,25))
        self.assertEqual(a.bounds([(1,b)],"I"),(-50,-25))

    def test_pair_direction(self):
        v=a.changes([("F","S"),("S","F"),("SF","S"),("SB","B")])
        self.assertEqual((v["before_S"],v["after_S"],v["delta_pp"],v["changed"]),(1,2,25,4))


class ExploratoryMatches(unittest.TestCase):
    def setUp(self):
        self.blocks={(policy,"0",seed,o):{(x,t):"F" for x in a.CELLS
                      for t in (*c.CONDITIONS,"old_checked","old_ready")}
                     for policy in ("baseline","all") for seed in a.SEEDS[:2] for o in a.ORDERS}

    def test_order_matching(self):
        b=self.blocks["baseline","0",a.SEEDS[0],"BA"]
        b["JEE","missing"]="S"
        b["EEE","checked"]=""
        rates,axes=a.by_order(self.blocks)
        self.assertEqual([r["BA"] for r in axes if r["scope"]=="all" and r["measure"]=="missing"],
                         [-6.25,6.25,6.25])
        rows={r["measure"]:r for r in rates if r["scope"]=="all" and r["cell"]=="JEE"}
        self.assertEqual(rows["missing"]["BA_minus_AB_pp"],25)
        self.assertEqual(rows["missing"]["swap_minus_same_pp"],12.5)
        self.assertEqual(rows["checked_minus_ready"]["n"],3)
        self.assertEqual(rows["action_minus_number"]["n"],4)

    def test_policy_and_cue_matching(self):
        b=self.blocks["all","0",a.SEEDS[0],"AB"]
        b["JJJ","checked"]="S"
        b["EEE","old_ready"]=""
        z=next(r for r in a.policy_gap(self.blocks) if r["scope"]=="all" and r["cell"]=="JJJ")
        self.assertEqual((z["n"],z["change_pp"]),(8,12.5))
        z=next(r for r in a.cue_gap(self.blocks) if r["scope"]=="all" and r["cell"]=="JJJ")
        self.assertEqual((z["n"],z["change_pp"]),(15,0))


if __name__=="__main__":
    unittest.main()
