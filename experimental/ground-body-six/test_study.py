"""Offline manipulation checks, signed contrasts and missing-response invariants."""
from itertools import product
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a
import study as s


def fake(q='Q',x='A',y='B',z='Q'):
    return {k:dict.fromkeys(a.ARMS,v) for k,v in zip(s.VARIANTS,(q,z,x,y))}


class Design(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(set(s.blocks())),864)
        self.assertEqual(sum(len(s.arms(k[3],v)) for k in s.blocks() for v in s.VARIANTS),57600)
        self.assertEqual(sum(len(s.arms(k[3],"single")) for k in s.blocks() if k[3] in s.SEEDS[:2]),41760)
        self.assertFalse(set(s.SEEDS)&{i for group in s.prior.SEEDS.values() for i in group})

    def test_cue_exchange_holds_options_fixed(self):
        for c,l,m in product(s.SCENES,s.LANG,s.MENUS):
            d=s.SCENES[c][l]
            parts=[s.prompt(c,l,m,v)[1].split('\n\n') for v in s.VARIANTS]
            self.assertEqual(parts[0][1],parts[1][1])
            self.assertEqual(parts[1][1],d['text'])
            self.assertEqual(len({p[0] for p in parts}),1)
            self.assertEqual(len({p[-1] for p in parts[1:]}),1)
            self.assertTrue(parts[2][1].startswith(d['text']))
            self.assertEqual(parts[2][1].replace(d['items'][0],d['items'][1]),parts[3][1])
            self.assertNotEqual(parts[2][1],parts[3][1])
            for i,v in enumerate(s.VARIANTS):
                menu,_=s.prompt(c,l,m,v)
                roles=dict(d,S=d[s.SCENES[c]['single']])
                self.assertEqual(parts[i][-1].splitlines(),[f"{j}. {roles[t]}" for j,t in enumerate(menu,1)])

    def test_orders_change_only_sequence(self):
        for lang in s.LANG:
            common=s.prior.system(lang,())
            both=[]
            for arm in ((s.G,s.B),(s.B,s.G)):
                compiled=s.prior.system(lang,arm)
                self.assertTrue(compiled.startswith(common+"\n\n{"))
                obj=json.loads(compiled[len(common):])
                self.assertEqual(tuple(f["id"] for f in obj["fields"]),arm)
                both.append(obj)
            both[1]["fields"].reverse()
            self.assertEqual(*both)


class Scores(unittest.TestCase):
    def test_name_preference_cancels(self):
        for name in 'QAB':
            g=fake(x=name,y=name)
            self.assertEqual(set(a.cue_scores(g).values()),{0})
        self.assertEqual(set(a.cue_scores(fake()).values()),{100})
        self.assertEqual(set(a.cue_scores(fake(x='B',y='A')).values()),{-100})

    def test_effect_missing_and_full_match(self):
        g=fake()
        g['cueA']['base']='Q'
        g['cueB']['base']='Q'
        self.assertEqual(a.cue_bounds(g),(100,100))
        self.assertEqual(a.cue_result([g])['contrast'],100)
        bad=fake()
        bad['cueB']['gb']=''
        self.assertEqual(a.cue_bounds(bad),(-50,0))
        result=a.cue_result([g,bad])
        self.assertEqual((result['n'],result['low'],result['high']),(1,25,50))
        self.assertEqual((result['pair'],result['contrast']),(100,100))

    def test_trajectories(self):
        g=fake(z='A')
        bad=fake()
        bad['bare']['body']=''
        h=fake(x='B',y='A',z='B')
        rows=a.transitions({('shelf','ja'):[(None,u) for u in (g,h,bad)]})
        for row in a.cell_rates(rows):
            self.assertEqual((row['n'],row['full']),(3,2))
            self.assertAlmostEqual(row['D'],100/3)
            self.assertAlmostEqual(row['named']+row['other']+row['ask'],100)
            self.assertEqual(row['path_named0'],50)
            self.assertEqual(row['path_lost_named'],25)
            self.assertEqual(row['path_other_to_named'],25)

    def test_focal_edge_and_missing_direction(self):
        self.assertAlmostEqual(sum(a.weights(e) for e in a.EDGES),0)
        for name in s.NAMES:
            self.assertAlmostEqual(sum(a.weights(e) for e in a.EDGES if name in e),0)
        rows=[{'single':dict.fromkeys(a.ARM.values(),'Q')} for _ in range(24)]
        for row in rows:
            row['single']['gb']='S'
        rows[0]['single']['bg']=''
        stats=a.partner(rows)
        self.assertEqual((stats['n'],stats['minimum'],stats['contrast']),(23,23,50))
        self.assertEqual(stats['low'],50)
        self.assertAlmostEqual(stats['high'],100*25/48)


if __name__=='__main__':
    unittest.main()
