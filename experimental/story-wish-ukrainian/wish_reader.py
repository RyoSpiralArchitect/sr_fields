"""Build the English, Japanese and Ukrainian views from the same immutable ledger."""
import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_grid as g
s=g.study
TARGET=g.OUT/"explorer.html"
TABLES=("criteria","sensitivity","digit_readings","prediction")


def prompts():
    hosts={}
    phrases={}
    policies={}
    for p in g.PANELS:
        for h in s.hosts(p):
            menu,prefix,story,options=s.host_parts(p,h,"RSQ")
            lines=dict(zip(menu,[x.split(". ",1)[1] for x in options.splitlines()]))
            hosts[p+"/"+h]=dict(instruction=prefix,story=story,lines=lines,
                                names={i:s.noun(p,h,i) for i in "AB"})
        for c in g.LANG:
            for f in s.forms(p):
                phrases["/".join((p,c,f))]={i:s.wish(p,c,f,i) for i in "AB"}
    for h in g.LANG:
        policies[h]={key:s.system(h,fields) for fields,key in zip(s.FIELDS,g.ARMS.values())}
    return dict(hosts=hosts,lines=phrases,quotes=s.parent.MATERIAL["quotation"],policies=policies)


def strings(panels):
    slots=g.slots()
    return {"/".join((p,*a)):"".join(data[k][a] or "-" for k in slots)
            for p,data in panels.items() for a in s.conditions(p)}


def content(panels,seal,tables):
    return dict(**prompts(),seeds=s.SEEDS,temps=s.TEMPS,forms=g.FORMS,styles=g.STYLES,
                languages=g.LANG,menus=g.MENUS,arms=list(g.ARMS.values()),answers=strings(panels),
                tables={name:tables[name] for name in TABLES},counts=seal["request_status"],
                usd=seal["estimated_usd"],reserve=seal["unmetered_cap_usd"],model=s.MODEL,
                ledger=seal["observations_sha256"])


def render(data):
    payload=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    html=(g.HERE/"template.html").read_text()
    script=(g.HERE/"reader.js").read_text()
    return html.replace("/*SCRIPT*/",script).replace("/*DATA*/",payload)


def build():
    rows,seal=g.read_public()
    tables={}
    for name in TABLES:
        with (g.OUT/(name+".csv")).open(newline="") as src:
            tables[name]=list(csv.DictReader(src))
    return render(content(g.grid(rows),seal,tables))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","check"))
    args=cli.parse_args()
    html=build()
    if args.mode=="write":
        TARGET.write_text(html)
    elif TARGET.read_text()!=html:
        raise ValueError("Reader drift")
