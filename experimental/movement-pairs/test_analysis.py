import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


class Interactions(unittest.TestCase):
    def setUp(self):
        self.arms = a.f.arms("RT")
        self.data = {(o,"en",s,t,p):("F",)*16 for o in ("BA","BB")
                     for s,t in a.SETTINGS for p in self.arms}

    def change(self,order,policy,slot,value,settings=a.SETTINGS):
        for s,t in settings:
            key = order,"en",s,t,policy
            v = list(self.data[key])
            v[slot] = value
            self.data[key] = tuple(v)

    def test_additive_and_cancellation(self):
        self.assertEqual(a.interaction([4,5,7,8]),0)
        self.assertEqual(a.interaction([4,5,7,4]),-4)
        self.assertEqual(a.interaction([4,7,5,9]),1)
        self.change("BA","RT",0,"S")
        self.change("BA","RT",4,"S")
        r,_ = a.describe(self.data,"BA","en",a.SETTINGS,self.arms)
        self.assertEqual((r["I_JJ"],r["I_JE"],r["I"]),(-100,-100,0))
        self.assertEqual(r["both_match"],0)
        self.assertEqual(a.properties((-1,1,1,-1),1)["match"],1)
        self.assertEqual(a.properties((-1,1,1,0),1)["match"],0)

    def test_direction_and_bounds(self):
        self.change("BB","RT",0,"S")
        self.change("BA","only_RecursiveDrive",0,"S")
        self.change("BB","RT",0,"",a.SETTINGS[:1])
        ok = a.selection(self.data,["BA","BB"],["en"],self.arms)
        self.assertEqual(len(ok),47)
        r = a.diagnostics(self.data,[(1,"BB","en"),(-1,"BA","en")],ok,self.arms)
        self.assertEqual(r["I"],200)
        self.assertEqual(r["missing_low"],a.pp(95,48))
        self.assertEqual(r["missing_high"],200)
        self.assertEqual((r["seed_low"],r["seed_high"],r["directional"]),(200,200,1))

    def test_sparse(self):
        r = a.diagnostics(self.data,[(1,"BA","en")],[],self.arms)
        self.assertEqual((r["I"],r["directional"],r["draws"]),("",0,0))
        self.change("BA","RT",0,"S",a.SETTINGS[:24])
        r = a.diagnostics(self.data,[(1,"BA","en")],a.SETTINGS,self.arms)
        self.assertEqual((r["I"],r["first"],r["last"],r["directional"]),(50,100,0,0))

    def test_clipped_prediction(self):
        counts = [[0]*16 for _ in self.arms]
        counts[0][0],counts[1][1],counts[2][1] = 3,4,3
        self.assertEqual(a.bounded_prediction(counts,5),(1,1,5))
        counts[3][1] = 5
        self.assertEqual(a.bounded_prediction(counts,5),(1,1,0))

    def test_swap_or_drop(self):
        self.change("BA","RT",2,"S")
        self.change("BB","RT",2,"",a.SETTINGS[::2])
        ok = a.selection(self.data,["BA","BB"],["en"],self.arms)
        self.assertEqual(ok,list(a.SETTINGS[1::2]))
        self.assertEqual(a.describe(self.data,"BA","en",ok,self.arms)[0]["I"],-100)
