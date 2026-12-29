"""Post-result readings only. Never change the frozen ledger or primary decisions."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sqlite3
import sys
import unicodedata

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analysis as a
import criteria

CODES=a.OUT/"digit_codes.csv"


def project(rows):
    """Project only a code point per failed digit from local read-only receipts."""
    database=(a.s.RAW/"wish"/"generation.sqlite3").resolve().as_uri()+"?mode=ro"
    selected=[]
    db=sqlite3.connect(database,uri=True)
    try:
        for r in rows:
            if r["status"]!="invalid_output":
                continue
            body,=db.execute("SELECT body FROM attempt WHERE id=? AND http=200",(r["id"],)).fetchone()
            text=json.loads(body)["choices"][0]["message"]["content"]
            if not isinstance(text,str) or len(text)!=1 or not text.isdecimal() or text.isascii():
                raise ValueError("Non-digit or ambiguous case, no projection")
            selected.append(dict(id=r["id"],codepoint=f"U+{ord(text):04X}"))
    finally:
        db.close()
    a.save({"digit_codes":selected},"check" if CODES.exists() else "write")


def chars(rows,records):
    if [r["id"] for r in rows if r["status"]=="invalid_output"]!=[r["id"] for r in records]:
        raise ValueError("Code points must cover exactly the invalid replies in ledger order")
    result={}
    for r in records:
        x=r["codepoint"]
        char=chr(int(x[2:],16))
        if (set(r)!={"id","codepoint"} or x!=f"U+{ord(char):04X}" or char.isascii()
                or not char.isdecimal() or unicodedata.decimal(char) not in (1,2,3)):
            raise ValueError("Unexpected code point")
        result[r["id"]]=char
    return result


def read_as(rows,digits,mode):
    if mode not in ("strict","nfkc","decimal"):
        raise ValueError("Unknown interpretation")
    for r in rows:
        if mode=="strict" or r["status"]!="invalid_output":
            yield r
            continue
        ch=digits[r["id"]]
        text=unicodedata.normalize("NFKC",ch) if mode=="nfkc" else str(unicodedata.decimal(ch))
        if text in ("1","2","3"):
            yield dict(r,item=r["menu"][int(text)-1])
        else:
            yield r


def readings(rows,digits):
    for mode in ("strict","nfkc","decimal"):
        items=list(read_as(rows,digits,mode))
        valid=sum(bool(r["item"]) for r in items)
        data=a.grid_from(items)
        tables=defaultdict(list)
        for panel in ("main","fresh"):
            grid=data[panel,"en"]
            criteria.language(panel,grid,tables)
            criteria.reversal(panel,a.question_blocks(grid,"original"),tables)
        across=[r for r in a.crossing(data["main","en"],data["main","ja"],"host") if r["axis"]=="all"]
        count=sum(r["left_switch"]>0 and r["right_switch"]<0 for r in across)
        for r in tables["criteria"]:
            yield dict(mode=mode,valid=valid,common48=across[0]["n"],positive_both=count,
                       **{k:r[k] for k in ("panel","test","n","estimate","decision")})


def order_patterns(grids):
    """Joint changes from GB to BG with the question first and last."""
    for panel in ("main","fresh"):
        blocks=a.question_blocks(grids[panel,"en"],"original")
        for sub,group in a.subsets(list(blocks.items()),("suggestions",)):
            full=[u for k,u in group if all(u.values())]
            def delta(u,j):
                return int(u["en","inline",j,"bg"]=="N")-int(u["en","inline",j,"gb"]=="N")
            pairs=Counter((delta(u,1),delta(u,3)) for u in full)
            states={1:"gain",0:"flat",-1:"loss"}
            cells={s+"_"+t:pairs[i,j] for i,s in states.items() for j,t in states.items()}
            yield dict(panel=panel,**sub,n=len(full),**cells)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("write","check","project"))
    args=parser.parse_args()
    a.s.configure()
    rows=list(a.s.verified()[0].values())
    if args.action=="project":
        project(rows)
        return
    with CODES.open(newline="") as stream:
        digits=chars(rows,list(csv.DictReader(stream)))
    a.save({"digit_readings":list(readings(rows,digits)),
            "order_patterns":list(order_patterns(a.grid_from(rows)))},args.action)


if __name__=="__main__":
    main()
