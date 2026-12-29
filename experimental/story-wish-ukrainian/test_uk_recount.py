"""Verify the cold recount with controlled choices, independent missing blocks and tampering."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_uk as v
import mirror
import test_wish_tables as fixture
import wish_tables as t


class Recount(unittest.TestCase):
    def test_digit_and_mapping(self):
        r=dict(id="tri-145002-1-QSR-B-main-en-uk-like-line-BodyField",seed="145002",temp="1.0",
               layout="QSR",menu="QBA",object="B",panel="main",host="en",cue="uk",form="like",
               style="line",policy="BodyField",text=" 2",item="B",position="2",status="completed")
        self.assertEqual(v.decode(r)[-1],"N")
        for field,val in (("layout","QRS"),("menu","ABQ"),("position","1"),("object","A"),
                          ("status","invalid_output"),("id","changed"),("text","２")):
            with self.assertRaises(ValueError):
                v.decode({**r,field:val})
        self.assertEqual(v.decode(dict(r,status="invalid_output",text="",item="",position=""))[-1],"")

    def test_independent_pipeline(self):
        g=t.g
        data=fixture.synthetic("random")
        for p in g.PANELS:
            for j,k in enumerate(list(data[p])[3::175]):
                a=sorted(data[p][k])[j]
                data[p][k][a]=""
        rows=t.summarize(data)
        rows.update(mirror.summarize(data["main"]))
        rows["components"]=list(t.wish_missing.components(data))
        rows["losses"]=[dict(panel=p,missing_each=n,invalid_each=0,other_each=n,
                            settings=count,missing_replies=n*count,
                            valid_replies=(len(v.columns(p))-n)*count)
                        for p in v.PANELS for n,count in ((0,1431),(1,9))]
        # Reconstruct the independent reader's coordinates from the fixture.
        raw={p:{(k.seed,k.temp,k.item,k.menu,g.study.POLICIES[list(g.ARMS.values()).index(k.policy)]):u
                for k,u in grid.items()} for p,grid in data.items()}
        with tempfile.TemporaryDirectory() as tmp,patch.object(v,"RESULTS",Path(tmp)),redirect_stdout(io.StringIO()):
            target=Path(tmp)/"analysis"
            for name,records in rows.items():
                t.save(name,records,"write",target)
            good=v.check_tables(raw)
            v.check_missing(raw,{})
            v.gates(raw,v.table("criteria"))
            v.question_checks(raw)
            v.check_sensitivity(raw,good)
            v.check_mixing(good["main"])
            v.check_mirror(raw["main"])
            v.check_structure(good["main"])
            v.check_prediction(good["main"])
            for name,k,x,checker in [
                ("criteria","decision","other",lambda:v.gates(raw,v.table("criteria"))),
                ("raw","N",0,lambda:v.check_tables(raw)),
                ("order","gain_loss",200,lambda:v.question_checks(raw)),
                ("structure","cycle",-499,lambda:v.check_structure(good["main"])),
                ("mirror_joint","loss_loss_loss",-1,lambda:v.check_mirror(raw["main"])),
                ("components","lower_points",150,lambda:v.check_missing(raw,{})),
                ("folds","brier",-1,lambda:v.check_prediction(good["main"])),
                ("sensitivity","missing_max",500,lambda:v.check_sensitivity(raw,good))]:
                first=rows[name][0]
                before=first[k]
                first[k]=x
                t.save(name,rows[name],"write",target)
                with self.assertRaises(ValueError):
                    checker()
                first[k]=before
                t.save(name,rows[name],"write",target)


if __name__=="__main__":
    unittest.main()
