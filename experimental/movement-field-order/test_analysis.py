from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


class Estimate(unittest.TestCase):
    def setUp(self):
        self.arms=a.f.arms('RT')
        self.data={(o,'ja',s,t,p):('F',)*16 for o in ['BA','BB']
                   for s,t in a.SETTINGS for p in self.arms}

    def replace(self,order,policy,slot,action,keys=a.SETTINGS):
        for s,t in keys:
            k=order,'ja',s,t,policy
            row=list(self.data[k])
            row[slot]=action
            self.data[k]=tuple(row)

    def test_weights_and_signs(self):
        for j in range(16):
            c=[int(i==j) for i in range(16)]
            self.assertEqual(a.K(a.shifts(c)),a.WEIGHTS[j])
        self.assertEqual(a.properties((-1,1,1,-1),1)['match'],1)
        self.assertEqual(a.properties((0,1,1,-1),1)['match'],0)
        self.assertEqual(a.properties((-1,1,1,-1),0)['match'],'')

    def test_separate_controls(self):
        self.replace('BA','empty',0,'',a.SETTINGS[:2])
        self.replace('BB','RT_XY',1,'',a.SETTINGS[1:4])
        def select(policies):
            return a.selection(self.data,['BA','BB'],['ja'],policies)
        self.assertEqual(len(select(self.arms[-2:])),45)
        self.assertEqual(len(select(self.arms)),44)

    def test_order_gap(self):
        self.replace('BB','RT_YX',0,'S')
        self.replace('BA','RT_XY',0,'S')
        self.replace('BB','RT_YX',0,'',a.SETTINGS[:1])
        ok=a.selection(self.data,['BA','BB'],['ja'],self.arms[-2:])
        r=a.diagnostics(self.data,[(1,'BB','ja'),(-1,'BA','ja')],ok,self.arms[-2:])
        self.assertEqual(r['estimate'],200)
        self.assertEqual(r['missing_low'],a.pp(95,48))
        self.assertEqual(r['missing_high'],200)
        self.assertEqual((r['seed_low'],r['seed_high'],r['directional']),(200,200,1))

    def test_no_signal(self):
        for keys in [[],a.SETTINGS]:
            r=a.diagnostics(self.data,[(1,'BA','ja')],keys,self.arms[-2:])
            self.assertEqual(r['directional'],0)
            self.assertEqual(r['estimate'],0 if keys else '')
