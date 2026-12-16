from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lexicon as f


class TestInputs(unittest.TestCase):
    def test_exact(self):
        for lang,d,name in f.product(f.LANG,("XY","YX"),f.MODES):
            prefix="HC_"+d+"_"
            src=f.previous.system(lang,prefix+"true")
            actual=f.system(lang,prefix+name)
            self.assertEqual(actual.count('"id": "'+name+'"'),1)
            self.assertEqual(actual.replace('"id": "'+name+'"','"id": "HeartField"'),src)

    def test_waves(self):
        seen=set()
        for i in "1234":
            expected=None
            for w in f.WAVES:
                jobs,maps,_=f.schedule(w+i)
                bodies={j[2] for j in jobs}
                self.assertEqual(len(bodies),6912)
                if expected is None:
                    expected=bodies
                    self.assertFalse(seen & bodies)
                    seen.update(bodies)
                self.assertEqual(expected,bodies)
                for key,model,raw,*_ in jobs:
                    self.assertEqual(model,"gpt-6-luna")
                    m=maps[key]
                    if m["policy"].split("_")[-1] in f.prior_run.MODES:
                        self.assertEqual(raw,f.live.packed(f.prior_run.body(m)))
                    if m["policy"].endswith("_HeartField"):
                        old=dict(m,policy=m["policy"].replace("_HeartField","_true"))
                        self.assertEqual(raw,f.live.packed(f.previous.body(old)))
