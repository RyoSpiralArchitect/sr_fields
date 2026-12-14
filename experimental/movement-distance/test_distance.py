import math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a
import ranks


class Ranks(unittest.TestCase):
    def test_ties(self):
        self.assertEqual(ranks.ranks([1,3,1,2]),[-2,3,-2,1])
        self.assertAlmostEqual(ranks.rho([1,2,2],[3,2,1]),-math.sqrt(.75))
        self.assertIsNone(ranks.rho([0,0],[1,2]))
        self.assertEqual(a.corr([1,2],[2,1]),-1)
        self.assertEqual(a.corr([1,2],[2,None]),None)

    def test_permutations(self):
        x=[1,2,3]
        self.assertAlmostEqual(ranks.exact(x,x,3),2/6)
        self.assertEqual(ranks.exact(x,x,4,True),2/6)
        self.assertEqual(ranks.exact([1,1,1],x,3),None)
        self.assertEqual(len(set(ranks.indices(8,False))),40320)
        self.assertEqual(len(set(ranks.indices(8,True))),5040)
        self.assertEqual(ranks.holm([.08,.01]),[.08,.02])
        self.assertEqual(ranks.holm([.04,.05]),[.08,.08])

    def test_axes(self):
        pred=a.predictors()
        self.assertEqual(pred["series"][:8],list(range(1,9)))
        self.assertAlmostEqual(a.edit("miss","mist"),.25)
        self.assertAlmostEqual(a.o.f.semantics.distance([1,0],[0,1]),1)
        self.assertEqual(a.select(a.EDGES,a.o.HEART),[(0,j) for j in range(1,8)])
        self.assertEqual(a.select(a.EDGES,a.o.REAL),list(a.o.combinations(range(8),2)))


class Behavior(unittest.TestCase):
    def test_action_distributions(self):
        x={"a":("6","7","1","2","3","4","5","6","7")*3,
           "b":("7","6","1","2","3","4","5","6","7")*3}
        h=a.dist({(0,k):v for k,v in x.items()},0,x.keys())
        stop,tv=a.behavioral([h])
        self.assertEqual(stop[0][:2],[0,.5])
        self.assertEqual(tv[0][:2],[0,1])
        self.assertEqual(tv[1][a.EDGES.index((2,3))],1)
        self.assertEqual(stop[1][a.EDGES.index((2,3))],0)

    def test_intersection(self):
        c=a.o.CONTEXTS[0]
        d={(c,k):("6",)*27 for k in a.o.SETTINGS}
        key=c,a.o.SETTINGS[0]
        d[key]=("",)+d[key][1:]
        self.assertEqual(len(a.joint(d,c)),47)
        paired,valid,bounds=a.alternate(d,[c])
        self.assertEqual(paired[0],0)
        self.assertEqual(valid[0],0)
        self.assertEqual(bounds[0],(0,1/144))
        self.assertEqual(bounds[-1],(0,0))
