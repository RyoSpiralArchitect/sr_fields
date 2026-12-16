"""Offline synthetic tests for matched settings, sign targets and bounds."""
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as a


class Effects(unittest.TestCase):
    def test_aggregate_is_not_sign_match(self):
        self.assertEqual(a.properties((-1,1,1,-1),1)["match"],1)
        self.assertEqual(a.properties((0,1,1,-1),1)["match"],0)
        self.assertEqual(a.properties((0,1,1,-1),1)["K"],300)
        self.assertEqual(a.properties((0,1,1,-1),0)["match"],"")
        self.assertEqual(a.direction((0,2)),"mixed")

    def test_linear_coefficients(self):
        for j in range(16):
            one = [int(i==j) for i in range(16)]
            self.assertEqual(a.K(a.shifts(one)),a.WEIGHTS[j])
        self.assertEqual(a.shifts([1]*16),(0,0,0,0))

    def test_matching(self):
        policies = a.arms(a.f.NAMES[0])
        d = {k:("F",)*16 for k in product(a.ORDERS,a.f.LANG,a.SEEDS,a.TEMPS,policies)}
        k = "BA","ja",a.SEEDS[0],a.TEMPS[0],policies[1]
        d[k] = ("",)+d[k][1:]
        self.assertEqual(len(a.selection(d,["BB"],["ja"],policies)),48)
        self.assertEqual(len(a.selection(d,a.ORDERS,["ja"],policies)),47)
        self.assertEqual(len(a.selection(d,["BA"],a.f.LANG,policies)),47)
        self.assertEqual(len(a.selection(d,a.ORDERS,["ja"],policies[2:])),48)

    def test_bounds(self):
        data = {("BA","en",s,t,"all"):("F",)*16 for s,t in a.SETTINGS}
        k = next(iter(data))
        data[k] = ("","S","", "F")+("F",)*12
        self.assertEqual(a.bounds(data,"BA","en","all"),(-2,0))


if __name__=="__main__":
    unittest.main()
