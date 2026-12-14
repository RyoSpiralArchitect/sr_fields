from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import names as f


class Design(unittest.TestCase):
    def test_arms(self):
        for pair,lang,d in f.product(f.PAIRS,f.LANG,("XY","YX")):
            base=f.sequence.system(lang,"baseline")
            def values(mode):
                return json.loads(f.system(lang,pair+"_"+d+"_"+mode).removeprefix(base))["fields"]
            real=values("true")
            for mode in f.MODES:
                v=values(mode)
                if mode in ("true","swap"):
                    self.assertEqual(f.system(lang,pair+"_"+d+"_"+mode),
                                     f.placement.system(lang,pair+"_"+d+("" if mode=="true" else "swap")))
                if mode!="only":
                    self.assertEqual([{k:x[k] for k in x if k!="id"} for x in v],values("bare"))
                else:
                    self.assertEqual(v,[dict(id=x["id"]) for x in real])
            self.assertEqual([x["id"] for x in values("code")],["Field_"+"AB"["XY".index(k)] for k in d])
            self.assertEqual([x["id"] for x in values("reverse")],[x["id"] for x in values("code")][::-1])

    def test_repeat(self):
        early=f.schedule("early1")
        late=f.schedule("late1")
        self.assertEqual(sorted(j[2] for j in early[0]),sorted(j[2] for j in late[0]))
        self.assertEqual(len(early[0]),4608)
        self.assertEqual(len(f.schedule("main1")[0]),18432)
        for key,model,raw,*_ in early[0]:
            m=early[1][key]
            self.assertEqual(model,"gpt-6-luna")
            if m["policy"].endswith("_true"):
                m=dict(m,policy=m["policy"].removesuffix("_true"))
                self.assertEqual(json.loads(raw),f.placement.body(m))
                self.assertEqual(json.loads(raw),f.sequence.body(m))
