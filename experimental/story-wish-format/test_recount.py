"""Cross-check the independent reader on nontrivial, temporary synthetic examples."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analysis as a
import overlap
import verify as v


class Recount(unittest.TestCase):
    def test_digits(self):
        r=dict(panel="main",host="ja",cue="en",form="like",style="quote",seed="144002",
               temp="1.0",layout="SRQ",menu="BAQ",object="B",policy="none",
               id="w-144002-1-SRQ-B-main-ja-en-like-quote-none",status="completed",
               text=" 1",position="1",item="B")
        self.assertEqual(v.accept(r)[-1],"N")
        for field,val in (("layout","QRS"),("menu","ABQ"),("position","2"),
                          ("status","invalid_output"),("id","reused"),("text","3")):
            with self.assertRaises(ValueError):
                v.accept({**r,field:val})
        self.assertEqual(v.accept(dict(r,status="invalid_output",text="",item="",position=""))[-1],"")

    def test_independent_recount_and_rejection_of_changed_gate(self):
        rng=random.Random(144817)
        grids={}
        for p,h in a.FRAMES:
            grids[p,h]={k:{cond:rng.choice("NQQNUQ") for cond in sorted(a.assignments(p))}
                        for k in a.group_slots()}
        for p,h in a.FRAMES:
            first=list(grids[p,h])[3]
            grids[p,h][first]["original","ja","quote"]=""
        tables=a.summarize(grids)
        tables.update(overlap.tables(grids))
        with tempfile.TemporaryDirectory() as tmp,patch.object(v,"RESULTS",Path(tmp)),redirect_stdout(io.StringIO()):
            target=Path(tmp)/"analysis"
            a.save(tables,"write",target)
            data=v.verify_rates(grids)
            gaps,blocks=v.position_checks(grids)
            v.gates(data,gaps,blocks)
            tables["criteria"][0]["decision"]="arbitrary"
            a.save({"criteria":tables["criteria"]},"write",target)
            with self.assertRaises(ValueError):
                v.gates(data,gaps,blocks)


if __name__=="__main__":
    unittest.main()
