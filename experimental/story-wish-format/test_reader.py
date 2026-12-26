"""Verify the offline reader's prompt material and slot indexing without a browser."""
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import reader as r
a,s=r.a,r.s


class Reader(unittest.TestCase):
    def test_previous_panel_keeps_its_own_denominators(self):
        earlier=r.earlier()
        self.assertEqual((earlier["n"],earlier["en"],earlier["ja"]),(1438,351,1094))
        self.assertEqual((earlier["paired"],earlier["follow_en"],earlier["follow_ja"]),(720,54,402))
        self.assertAlmostEqual(earlier["first"],100*(57-14)/96,places=5)
        self.assertAlmostEqual(earlier["last"],100*(53-64)/96,places=5)

    def test_exact_display_strings(self):
        data=r.prompts()
        for p,h in a.FRAMES:
            host=data["hosts"][p+"/"+h]
            for f,c,t,i,m in product(a.forms(p),s.LANG,s.FORMATS,"AB",s.MENUS):
                menu,user=s.prompt(p,h,c,f,t,i,m)
                sentence=data["lines"]["/".join((p,f,c,i))]
                if t in ("quote","separate"):
                    sentence=data["quotes"][0]+sentence+data["quotes"][1]
                joiner="\n" if t in ("line","separate") else (" " if h=="en" else "")
                options="\n".join(f"{n}. {host['lines'][k]}" for n,k in enumerate(menu,1))
                self.assertEqual(user,"\n\n".join((host["instruction"],host["text"]+joiner+sentence,options)))

    def test_answer_index_and_misses(self):
        slots=list(a.group_slots())
        grid={}
        for p,h in a.FRAMES:
            grid[p,h]={k:{cond:("" if n==j else "NUQ"[(j+n)%3]) for j,cond in enumerate(sorted(a.assignments(p)))}
                       for n,k in enumerate(slots)}
        text=r.strings(grid)
        self.assertEqual(sum(map(len,text.values())),80640)
        all_slots=product(s.SEEDS,s.TEMPS,"AB",s.MENUS,("base","ground","body","gb","bg"))
        for index,(seed,t,i,layout,arm) in enumerate(all_slots):
            k=(seed,t,i,layout.replace("R","A").replace("S","B"),arm)
            for path,seq in text.items():
                p,h,f,c,style=path.split("/")
                self.assertEqual(seq[index],grid[p,h][k][f,c,style] or "-")

    def test_standalone(self):
        html=r.render({"example":"</script><script>"})
        self.assertEqual(html.count("</script>"),1)
        self.assertNotIn("/*DATA*/",html)
        self.assertNotIn("/*SCRIPT*/",html)
        self.assertNotIn("<script src",html)
        self.assertIn("connect-src 'none'",html)


if __name__=="__main__":
    unittest.main()
