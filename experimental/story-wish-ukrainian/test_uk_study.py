"""Offline checks for every historical control, Ukrainian surface forms and policy order."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import uk_study as u


class Strings(unittest.TestCase):
    def test_control_templates_unchanged(self):
        for p in u.PANELS:
            for condition, obj, order in product(u.parent.conditions(p),"AB",u.MENUS):
                args = p,*condition,obj,order
                self.assertEqual(u.prompt(*args),u.parent.prompt(*args))
        for h,fields in product(("en","ja"),u.FIELDS):
            self.assertEqual(u.system(h,fields),u.s.prior.system(h,fields))

    def test_parallel_cards(self):
        for h, fields in product(u.LANG,u.FIELDS):
            head, *rest=u.system(h,fields).split("\n\n")
            self.assertEqual(head,u.system(h,()))
            self.assertEqual(bool(rest),bool(fields))
            if fields:
                cards=json.loads(rest[0])["fields"]
                self.assertEqual(tuple(c["id"] for c in cards),fields)
                for c in cards:
                    self.assertEqual(set(c),{"id","when","moves"})
                    self.assertEqual(len(c["moves"]),3)

    def test_ukrainian_items(self):
        for item, word in zip("AB",("старий ключ","білий конверт")):
            self.assertIn(word,u.UK["lines"][item])
            for form in u.FORMS:
                self.assertIn(word,u.wish("main","uk",form,item))
        self.assertEqual(u.wish("fresh","uk","original","A"),"Я хочу використати срібну монету у фіналі.")
        with self.assertRaises(ValueError):
            u.prompt("fresh","uk","en","original","quote","B","QSR")
        with self.assertRaises(ValueError):
            u.wish("fresh","uk","appear","A")

    def test_order_and_boundaries(self):
        for h,c,i,m,t in product(u.LANG,u.LANG,"AB",u.MENUS,u.STYLES):
            menu,text=u.prompt("main",h,c,"original",t,i,m)
            self.assertEqual(menu,m.replace("R","A").replace("S","B"))
            _,message,options=text.split("\n\n")
            tail=u.wish("main",c,"original",i)
            if t in ("quote","separate"):
                tail="“"+tail+"”"
            sep="\n" if t in ("line","separate") else ("" if h=="ja" else " ")
            start=u.UK["text"] if h=="uk" else u.s.SCENES["story"][h]["text"]
            self.assertEqual(message,start+sep+tail)
            for k,letter in enumerate(menu):
                line=options.splitlines()[k]
                self.assertTrue(line.startswith(f"{k+1}. "))
                if letter!="Q":
                    self.assertIn(u.noun("main",h,letter),line)

    def test_frozen_inventory(self):
        u.configure()
        jobs,meta,pre=u.schedule()
        self.assertEqual(len(jobs),172800)
        self.assertEqual(pre,36)
        self.assertFalse(set(u.SEEDS)&set(u.parent.SEEDS))
        self.assertEqual({(meta[k]["host"],meta[k]["cue"],meta[k]["style"]) for k,*_ in jobs[:pre]},
                         set(product(u.LANG,u.LANG,u.STYLES)))
        counts=Counter((r["panel"],r["seed"],r["temp"],r["menu"],r["object"],r["policy"]) for r in meta.values())
        self.assertEqual(Counter((k[0],n) for k,n in counts.items()),{("main",108):1440,("fresh",12):1440})
        for key,model,raw,_,_ in jobs[:pre]+jobs[pre::101]:
            r=meta[key]
            payload=json.loads(raw)
            self.assertEqual(model,"gpt-6-luna")
            self.assertEqual((payload["model"],payload["seed"],payload["temperature"]),(model,r["seed"],r["temp"]))
            self.assertIs(payload["store"],False)
            self.assertEqual((payload["max_completion_tokens"],payload["n"],payload["reasoning_effort"]),(32,1,"none"))
            self.assertEqual(len(payload["messages"]),2)
            fields=u.FIELDS[u.POLICIES.index(r["policy"])]
            self.assertEqual(payload["messages"][0]["content"],u.system(r["host"],fields))
            self.assertNotIn(key,raw.decode())


if __name__=="__main__":
    unittest.main()
