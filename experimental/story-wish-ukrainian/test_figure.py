"""Verify the plotted contrasts, axis order and coverage rules."""
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_figure as fig


def rows():
    return [dict(panel="main",host=h,cue=c,form=f,style=s,n=1440,
                 points=str(i-36))
            for i,((h,c),f,s) in enumerate(fig.product(fig.DIRECTIONS,fig.FORMS,fig.STYLES))]


class Chart(unittest.TestCase):
    def test_cells(self):
        for lang in fig.LABELS:
            svg=fig.draw(lang,*fig.readings(rows()))
            doc=ElementTree.fromstring(svg)
            cells=doc.findall(".//{*}g[@id]")
            self.assertEqual(len(cells),72)
            self.assertEqual(cells[0].get("id"),"en-ja-original-inline")
            self.assertEqual(cells[-1].get("id"),"uk-ja-appear-separate")
            texts={x.get("id"):x.find("{*}text").text for x in cells}
            for r in rows():
                key="-".join(r[k] for k in ("host","cue","form","style"))
                self.assertEqual(float(texts[key].replace("−","-")),float(r["points"]))
            self.assertNotIn("<script",svg)

    def test_missing_and_invalid(self):
        records=rows()
        for bad in (records[1:],records+records[:1],
                    [dict(records[0],n=1399)]+records[1:],
                    [dict(records[0],points="nan")]+records[1:]):
            with self.assertRaises(ValueError):
                fig.readings(bad)
        cells,n=fig.readings([dict(r,n=0,points="") for r in records])
        self.assertEqual(n,0)
        self.assertTrue(all(v is None for v in cells.values()))
        self.assertEqual(fig.signed(None),"–")
        self.assertEqual(fig.signed(0.03),"+0.03")


if __name__=="__main__":
    unittest.main()
