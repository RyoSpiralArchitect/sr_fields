import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


class Effects(unittest.TestCase):
    def test_order_and_fit(self):
        for order,fit in ((10,0),(0,7),(2,3)):
            d=dict(XY_true=fit,XY_swap=order,YX_true=order+fit,YX_swap=0,
                   XY_code=0,XY_reverse=0,YX_code=0,YX_reverse=0)
            self.assertEqual(a.value(d,"excess"),order)
            self.assertEqual(a.value(d,"fit_excess"),fit)
            d.update(XY_code=fit,XY_reverse=order,YX_code=order+fit)
            self.assertEqual(a.value(d,"excess"),0)
            self.assertEqual(a.value(d,"fit_excess"),0)

    def test_missing(self):
        data={("BB","en",s,t,"HC_"+arm):("F",)*16
              for s,t in a.SETTINGS for arm in a.f.ARMS}
        for s,t in a.SETTINGS:
            data["BB","en",s,t,"HC_XY_swap"]=("S",)+("F",)*15
        s,t=a.SETTINGS[0]
        data["BB","en",s,t,"HC_XY_code"]=("",)+("F",)*15
        ok=a.selection(data,["BB"],["en"],a.POLICIES)
        result=a.diagnosis(data,"HC","en",[("BB",1)],ok,"excess")
        self.assertEqual(result["n"],47)
        self.assertEqual(result["estimate"],50)
        self.assertEqual(result["missing_low"],50)
        self.assertEqual(result["missing_high"],a.pp(24.5,48))
        self.assertEqual(result["directional"],1)

    def test_weights(self):
        for j in range(16):
            self.assertEqual(a.K(a.shifts([int(k==j) for k in range(16)])),a.WEIGHTS[j])
        self.assertEqual(a.properties((0,1,1,-1),1)["match"],0)
