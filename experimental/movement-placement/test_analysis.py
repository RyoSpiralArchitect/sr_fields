from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


class Tests(unittest.TestCase):
    def test_identifier_and_body(self):
        for arm in a.SCOPES["names"]:
            d={k:int(k==arm) for k in a.SCOPES["names"]}
            self.assertEqual(a.value(d,"identifier")+a.value(d,"body"),a.value(d,"D"))
        d=dict(XY=2,YX=8,XYswap=8,YXswap=2)
        self.assertEqual((a.value(d,"identifier"),a.value(d,"body")),(6,0))
        d=dict(XY=2,YX=8,XYswap=2,YXswap=8)
        self.assertEqual((a.value(d,"identifier"),a.value(d,"body")),(0,6))

    def test_additive(self):
        first,second=dict(X=7,Y=1,U=9,V=3),dict(X=20,Y=12,U=5,V=4)
        d={x+y:first[x]+second[y] for x,y in a.SCOPES["position"]}
        self.assertEqual(a.value(d,"H"),0)
        self.assertEqual(a.value(d,"prediction"),a.value(d,"D"))
        d["YX"]+=17
        self.assertEqual(a.value(d,"H"),17)

    def test_matching_and_bounds(self):
        data={("BA","en",s,t,"RT_"+p):("F",)*16 for s,t in a.SETTINGS for p in a.f.ARMS}
        for s,t in a.SETTINGS:
            data["BA","en",s,t,"RT_YX"]=("S",)+("F",)*15
        data["BA","en",*a.SETTINGS[0],"RT_XYswap"]=("",)+("F",)*15
        keys=a.selection(data,["BA"],["en"],["RT_"+p for p in a.SCOPES["names"]])
        self.assertEqual(len(keys),47)
        r=a.diagnosis(data,"RT","en",[("BA",1)],keys,"body")
        self.assertEqual((r["estimate"],r["directional"]),(50,1))
        self.assertEqual((r["missing_low"],r["missing_high"]),(a.pp(23.5,48),50))
        r=a.diagnosis(data,"RT","en",[("BA",1)],[],"H")
        self.assertEqual((r["estimate"],r["directional"]),("",0))

    def test_weight(self):
        for j in range(16):
            self.assertEqual(a.K(a.shifts([int(i==j) for i in range(16)])),a.WEIGHTS[j])
        self.assertEqual(a.properties((0,1,1,-1),1)["match"],0)
