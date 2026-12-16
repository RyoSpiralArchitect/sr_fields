"""Small algebra and inventory tests. No network access."""
from itertools import product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a
import components
import study as s


class Screen(unittest.TestCase):
    def test_seed_and_scene_split(self):
        self.assertFalse(set(s.SEEDS['discover']) & set(s.SEEDS['transfer']))
        self.assertEqual(len(set(s.blocks())),288)
        self.assertEqual(len(set(s.ARMS)),145)
        self.assertEqual(len(set(s.MENUS)),6)
        for f,c,l,m,_,_ in s.blocks():
            prompt=s.prompt(f,c,l,m)
            for i,r in enumerate(m):
                self.assertIn(f"{i+1}. "+s.SCENES[f][c][l][1+"QRS".index(r)],prompt)

    def test_ordered_bodies(self):
        for lang in s.LANG:
            for e in a.PAIRS:
                def fields(arm):
                    txt=s.system(lang,arm)
                    return json.loads(txt[txt.index('{'):])['fields']
                self.assertEqual(fields(e),list(reversed(fields(e[::-1]))))
                self.assertEqual(fields(e),fields(e[:1])+fields(e[1:]))

    def test_additive_terms_cancel(self):
        offsets=dict(zip(s.NAMES,range(12)))
        p={(x,y):10+offsets[x]+offsets[y] for x,y in a.PAIRS}
        for e in a.PAIRS:
            self.assertAlmostEqual(a.residual(p,e),0)
        p[a.PAIRS[0]]+=13
        self.assertAlmostEqual(a.residual(p,a.PAIRS[0]),13)

    def test_component_identities(self):
        z={pair:i for i,pair in enumerate(a.PAIRS)}
        fit=components.split_rates(z)
        self.assertAlmostEqual(components.split_rates(fit["fit"])["share"],1)
        self.assertAlmostEqual(components.split_rates(fit["error"])["share"],0)
        self.assertEqual(components.split_rates(dict.fromkeys(z,0))["share"],"")

    def test_bounds_attained(self):
        e=a.PAIRS[1]
        lower=dict.fromkeys(a.PAIRS,20)
        upper=dict.fromkeys(a.PAIRS,50)
        self.assertEqual(a.bounds(lower,upper,e),(-60,60))

    def test_holdout_direction_and_no_prior(self):
        e=a.PAIRS[0]
        self.assertNotIn(frozenset(e),a.EXCLUDED)
        g=dict.fromkeys(a.POLICY.values(),"Q")
        for pair in (e,e[::-1]):
            g[a.POLICY[pair]]="S"
        grid=dict.fromkeys(s.blocks(),g)
        out=a.tables(grid)
        p=out["selected"][0]
        self.assertEqual((p["x_field"],p["y_field"],p["role"],p["lead"]),(*e,"Q",1))
        # Change only the transfer sample. The selected role is frozen.
        for k in grid:
            if k[0]=="transfer":
                grid[k]=dict.fromkeys(a.POLICY.values(),"Q")
        q=a.tables(grid)["selected"][0]
        self.assertEqual((q["x_field"],q["y_field"],q["role"],q["lead"]),(*e,"Q",0))

    def test_missing_direction_drops_both_and_controls(self):
        e=a.PAIRS[-1]
        blocks=[dict.fromkeys(a.POLICY.values(),"R") for _ in range(24)]
        blocks[0][a.POLICY[e]]=""
        blocks[1]["none"]=""
        estimates=a.cells(blocks)[e,"R"]
        self.assertEqual((estimates["n"],estimates["five"]),(23,22))
        self.assertAlmostEqual(estimates["low"],-100/48)
        self.assertAlmostEqual(estimates["high"],0)


if __name__=="__main__":
    unittest.main()
