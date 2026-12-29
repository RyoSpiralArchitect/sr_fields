"""Verify the display strings, item mapping and standalone reader locally."""
import csv
from itertools import product
import json
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_reader as reader
g,s=reader.g,reader.s


class Reader(unittest.TestCase):
    def test_prompts(self):
        data=reader.prompts()
        n=0
        for p in g.PANELS:
            for h,c,f,style in s.conditions(p):
                host=data["hosts"][p+"/"+h]
                for item,layout in product("AB",s.MENUS):
                    menu,user=s.prompt(p,h,c,f,style,item,layout)
                    tail=data["lines"]["/".join((p,c,f))][item]
                    if style in ("quote","separate"):
                        tail=data["quotes"][0]+tail+data["quotes"][1]
                    sep="\n" if style in ("line","separate") else ("" if h=="ja" else " ")
                    options="\n".join(f"{i}. {host['lines'][k]}" for i,k in enumerate(menu,1))
                    expected="\n\n".join((host["instruction"],host["story"]+sep+tail,options))
                    self.assertEqual(expected,user)
                    n+=1
        self.assertEqual(n,1440)
        for h in s.LANG:
            for arm,fields in zip(("base","ground","body","gb","bg"),s.FIELDS,strict=True):
                self.assertEqual(data["policies"][h][arm],s.system(h,fields))

    def test_order_and_empty(self):
        rng=random.Random(631)
        panels={p:{k:{a:rng.choice(("N","U","Q","")) for a in s.conditions(p)}
                   for k in g.slots()} for p in g.PANELS}
        strings=reader.strings(panels)
        self.assertEqual(sum(map(len,strings.values())),172800)
        ordered=product(s.SEEDS,s.TEMPS,"AB",s.MENUS,("base","ground","body","gb","bg"))
        for index,(seed,t,item,m,arm) in enumerate(ordered):
            k=(seed,t,item,m.replace("R","A").replace("S","B"),arm)
            for path,seq in strings.items():
                p,*a=path.split("/")
                self.assertEqual(seq[index],panels[p][k][tuple(a)] or "-")

    def test_no_external_assets_or_script_injection(self):
        page=reader.render({"sample":"</script><script>Я хочу</script>"})
        self.assertEqual(page.count("</script>"),1)
        self.assertIn("connect-src 'none'",page)
        for token in ("/*SCRIPT*/","/*DATA*/","<script src=","<link rel="):
            self.assertNotIn(token,page)

    @unittest.skipUnless(reader.TARGET.exists(),"No completed reader in this checkout")
    def test_each_recorded_position_in_the_packaged_page(self):
        line=next(x for x in reader.TARGET.read_text().splitlines() if x.startswith("const data="))
        data=json.loads(line.removeprefix("const data=").removesuffix(";"))
        names={"base":"none","ground":"GroundField","body":"BodyField",
               "gb":"GroundField+BodyField","bg":"BodyField+GroundField"}
        keys=product(data["seeds"],data["temps"],"AB",data["menus"],(names[x] for x in data["arms"]))
        offsets={k:n for n,k in enumerate(keys)}
        self.assertEqual(len(offsets),1440)
        seen=set()
        with (g.WAVE/"observations.csv").open(newline="") as src:
            for r in csv.DictReader(src):
                path="/".join(r[x] for x in ("panel","host","cue","form","style"))
                key=(int(r["seed"]),float(r["temp"]),r["object"],r["menu"],r["policy"])
                index=offsets[key]
                seen.add((path,index))
                y=data["answers"][path][index]
                order=["N" if x==r["object"] else "Q" if x=="Q" else "U" for x in r["menu"]]
                self.assertEqual(r["position"],"" if y=="-" else str(order.index(y)+1))
        self.assertEqual(len(seen),172800)


if __name__=="__main__":
    unittest.main()
