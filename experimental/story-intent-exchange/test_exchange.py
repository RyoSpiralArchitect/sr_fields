"""Offline manipulation checks, paired estimators, guard behavior and edge cases."""
from contextlib import closing, redirect_stdout
from itertools import product
from pathlib import Path
import io
import json
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import story as a
from exchange import s
x=a.x


def fixture():
    """Never use as observations. Perfect tracking for ending wishes only."""
    data={}
    for lang in a.HOSTS:
        g={}
        for seed,temp,obj,arm,order in product(x.SEEDS,s.TEMPS,"AB",a.ARMS,a.ORDERS):
            k=a.Slot(seed,temp,obj,arm,order)
            g[k]=dict(zip(a.FRAMES,"QNQQ"))
        data[lang]=g
    return data


class Design(unittest.TestCase):
    def test_original_prompt_and_exchange(self):
        for lang,cue,layout,item in product(s.LANG,s.LANG,s.MENUS,"AB"):
            self.assertEqual(x.prompt(lang,lang,layout,item,a.FACT),s.prompt('story',lang,layout,'cue'+item))
            inputs=[x.prompt(lang,cue,layout,item,f)[1] for f in a.FRAMES]
            self.assertEqual(len(set(inputs)),4)
            self.assertEqual(len({t.split('\n\n')[0] for t in inputs}),1)
            self.assertEqual(len({t.split('\n\n')[-1] for t in inputs}),1)
            for t in inputs:
                self.assertTrue(t.split('\n\n')[1].startswith(s.SCENES['story'][lang]['text']))
                self.assertIn(s.SCENES['story'][cue]['items']['AB'.index(item)],t.split('\n\n')[1])

    def test_retake_inventory_and_coverage(self):
        before={j[0]:j[2] for p in s.PANELS for j in s.schedule(p)[0]}
        after={j[0][2:]:j[2] for w in ('focal','partners') for j in x.schedule(w)[0]}
        self.assertEqual(len(before),57600)
        self.assertEqual(before,after)
        self.assertFalse(set(x.SEEDS)&set(s.SEEDS))
        self.assertEqual(x.design()['model'],'gpt-6-luna')
        self.assertEqual(sum(x.WAVES.values()),80640)

    def test_select_by_position(self):
        self.assertEqual(a.recode('QBA','B'),'QNU')
        self.assertEqual(a.recode('QBA','A'),'QUN')
        self.assertEqual(a.recode('','A'),'')
        grid=a.grid_from([dict(m,item="A") for m in x.schedule('exchange')[1].values()])
        for g in grid.values():
            self.assertEqual(len(g),1440)
            for r in a.track(g):
                self.assertEqual(r['NU'],r['n'])


class Effects(unittest.TestCase):
    def test_location_and_wording(self):
        data=fixture()
        g=data['ja','ja']
        stats=a.factor(list(a.cells(g)))
        self.assertEqual((stats['direct'],stats['location'],stats['wording'],stats['interaction']),(100,50,50,100))
        self.assertEqual(next(a.track(g))['QQ'],720)
        for k,r in g.items():
            r[a.FACT]='N' if k.order=='NUQ' and k.arm=='bg' else 'Q'
        tests,_=a.primary(data)
        self.assertEqual([r['gate'] for r in tests],['pass','pass','pass','comparison','pass','comparison'])
        self.assertEqual(tests[2]['points'],20)
        self.assertEqual(tests[4]['points'],100)
        self.assertEqual(tests[4]['omit_low'],100)
        self.assertEqual(tests[4]['resample_low'],100)
        self.assertEqual(next(a.switches(g))['NQ'],48)

    def test_complete_comparisons_and_bounds(self):
        slot=a.Slot(1,1,'A','base','NUQ')
        data=[a.Point(slot,'Q','N',True),a.Point(slot,'N','',False),a.Point(slot,'Q','N',False)]
        stats=a.estimated(data)
        self.assertEqual((stats['n'],stats['points']),(1,100))
        self.assertAlmostEqual(stats['low'],100/3)
        self.assertAlmostEqual(stats['high'],200/3)
        grid=fixture()
        next(iter(grid['ja','ja'].values()))[a.OPEN_WANT]=''
        self.assertEqual(next(a.crossing(grid))['n'],1439)
        self.assertEqual(a.estimated(list(a.trials(grid['ja','ja'],'intent')))['n'],1439)
        self.assertEqual(a.estimated(list(a.trials(grid['en','en'],'intent')))['n'],1440)

    def test_identical_cross_language_results(self):
        grid=fixture()
        for row in a.crossing(grid):
            self.assertEqual((row['host_ja_minus_en'],row['cue_ja_minus_en'],row['interaction']),(0,0,0))


class Stop(unittest.TestCase):
    def test_first_and_midwave_limit(self):
        t=x.live.transport
        for fail in (1,3,None):
            sent=[]
            class Fake:
                def __init__(self,key):
                    pass
                def close(self):
                    pass
                def send(self,b):
                    sent.append(b)
                    if b==fail:
                        return 429,None,b'{"error":{"code":"credit_balance_exhausted"}}',None,None,.1
                    msg=dict(model='m',service_tier='default',choices=[dict(message=dict(content='1'),finish_reason='stop')])
                    return 200,None,json.dumps(msg).encode(),None,None,.1
            jobs=[(str(i),'m',i,1,.01) for i in range(5)]
            # Keep body bytes valid for the original journal hash.
            jobs=[(k,m,bytes([b]),n,c) for k,m,b,n,c in jobs]
            fail=bytes([fail]) if fail else None
            maps={j[0]:dict(menu='QAB') for j in jobs}
            with patch.object(t,'Transport',Fake),patch.object(t.Pacer,'backoff',lambda *_:None),patch.object(x,"WORKERS",1),closing(sqlite3.connect(':memory:')) as db,redirect_stdout(io.StringIO()):
                db.execute('create table attempt(id text primary key,model,request_sha256,max_cost,started,http,error,body,request_id,seconds)')
                db.execute("insert into attempt(id,model,max_cost,http) values('0','m',0.01,429)")
                runner=x.guard(t,maps,1)
                args=(db,jobs,1,x.PACE,{'m':{}},'mock',1)
                if fail:
                    with self.assertRaises(x.Paused):
                        runner(*args)
                    self.assertEqual(sent[-1],fail)
                else:
                    runner(*args)
                    self.assertEqual(len(sent),4)
                self.assertNotIn(bytes([0]),sent)
                self.assertEqual(db.execute('select count(*) from attempt where http is not null').fetchone()[0],len(sent)+1)
                self.assertIs(t.Transport,Fake)


if __name__=="__main__":
    unittest.main()
