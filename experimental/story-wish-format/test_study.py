"""Offline contracts for the manipulation and synchronized stop guard."""
from contextlib import closing
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import study as s
import dispatch


class Inputs(unittest.TestCase):
    def test_exact_repetition_and_changes(self):
        for h,c,i,m in product(s.LANG,s.LANG,"AB",s.MENUS):
            earlier=s.prev.prompt(h,c,m,i,"end_want")
            self.assertEqual(s.prompt("main",h,c,"original","inline",i,m),earlier)
            menu, bare=s.s.prompt("story",h,m,"bare")
            instruction,message,lines=bare.split("\n\n")
            for f in s.FORMS:
                plain=s.wish("main",c,f,i)
                for fmt in s.FORMATS:
                    got,user=s.prompt("main",h,c,f,fmt,i,m)
                    front,text,options=user.split("\n\n")
                    self.assertEqual((got,front,options),(menu,instruction,lines))
                    sep="\n" if fmt in ("line","separate") else (" " if h=="en" else "")
                    actual=plain if fmt in ("line","inline") else f"“{plain}”"
                    self.assertEqual(text,message+sep+actual)
                    self.assertEqual(text.count(s.noun("main",c,i)),1)

    def test_fresh_changes_only_two_nouns(self):
        for c,i,m,fmt in product(s.LANG,"AB",s.MENUS,s.FORMATS):
            menu,original=s.prompt("main","en",c,"original",fmt,i,m)
            for lang,item in product(s.LANG,"AB"):
                original=original.replace(s.noun("main",lang,item),s.noun("fresh",lang,item))
            self.assertEqual(s.prompt("fresh","en",c,"original",fmt,i,m),(menu,original))
        with self.assertRaises(ValueError):
            s.prompt("fresh","ja","ja","original","line","A","QRS")

    def test_balanced_unique_inventory(self):
        jobs,maps,n=s.schedule()
        self.assertEqual((n,len(jobs),len(maps)),(16,80640,80640))
        self.assertLess(sum(j[4] for j in jobs),25)
        self.assertEqual(len({j[2] for j in jobs}),len(jobs))
        self.assertEqual(set(maps),{j[0] for j in jobs})
        for panel,count in (("main",69120),("fresh",11520)):
            self.assertEqual(sum(m["panel"]==panel for m in maps.values()),count)
        for key,model,raw,_,_ in jobs[::301]:
            m=maps[key]
            self.assertEqual(model,"gpt-6-luna")
            body=json.loads(raw)
            self.assertEqual(body["temperature"],m["temp"])
            self.assertEqual(body["seed"],m["seed"])
            self.assertEqual(body["store"],False)
            self.assertEqual(body["max_completion_tokens"],32)
            fields=tuple(m["policy"].split("+")) if m["policy"]!="none" else ()
            self.assertEqual(body["messages"][0]["content"],s.s.prior.system(m["host"],fields))


class Guard(unittest.TestCase):
    def simulate(self, bad=None, probe=False):
        stop,waiting=Event(),Event()
        calls=[]
        jobs=[(str(k),"model",bytes([k]),1,.01) for k in range(7)]
        maps={j[0]:dict(menu="QAB") for j in jobs}
        t=s.live.transport

        class Pacer:
            def __init__(self,pace):
                self.n=0
            def wait(self,tokens):
                self.n+=1
                if bad=="race" and self.n==3:
                    waiting.set()
                    if not stop.wait(5):
                        raise AssertionError("Rejection did not land during pacing")

        class Client:
            def __init__(self,key):
                pass
            def send(self,body):
                calls.append(body[0])
                if bad=="race" and body==bytes([1]):
                    if not waiting.wait(5):
                        raise AssertionError("Concurrency test missed the pacing barrier")
                    return 429,None,b"{}",None,None,0
                digit="bad" if bad=="probe" else "1"
                msg=dict(model="model",service_tier="default",
                         choices=[dict(message=dict(content=digit),finish_reason="stop")])
                return 200,None,json.dumps(msg).encode(),None,None,0
            def close(self):
                pass

        with tempfile.TemporaryDirectory() as tmp, closing(t.connect_journal("stub",Path(tmp))) as db, \
                patch.object(t,"Transport",Client),patch.object(t,"Pacer",Pacer), \
                patch.object(dispatch,"Event",return_value=stop):
            runner=dispatch.guarded(t,s.s.prior.parse,maps,1,3,probe)
            args=db,jobs,1,{},{},"test",3
            if bad or probe:
                with self.assertRaises(dispatch.Paused):
                    runner(*args)
            else:
                runner(*args)
            rows=list(db.execute("SELECT id,http FROM attempt ORDER BY rowid"))
            self.assertTrue(all(v is not None for _,v in rows))
            with self.assertRaises(ValueError):
                runner(db,list(reversed(jobs)),1,{},{},"test",3)
            if bad:
                with self.assertRaises(dispatch.Paused):
                    runner(*args)
            return sorted(calls),rows

    def test_rejection_while_waiting_does_not_add_next_job(self):
        self.assertEqual(self.simulate("race"),([0,1],[("0",200),("1",429)]))

    def test_failed_probe_is_final(self):
        self.assertEqual(self.simulate("probe")[0],[0])

    def test_explicit_probe_stops(self):
        self.assertEqual(self.simulate(probe=True)[0],[0])

    def test_all_slots_once(self):
        self.assertEqual(self.simulate()[0],list(range(7)))


if __name__=="__main__":
    unittest.main()
