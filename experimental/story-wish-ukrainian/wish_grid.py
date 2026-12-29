"""Read the public ledger into full matched settings, including missing cells."""
from collections import Counter, namedtuple
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
import unicodedata

sys.path.insert(0,str(Path(__file__).resolve().parent))
import uk_study as study

HERE = study.HERE
OUT = study.RESULTS / "analysis"
WAVE = study.RESULTS / study.WAVE
LANG, FORMS, STYLES = study.LANG, study.FORMS, study.STYLES
PANELS = study.PANELS
ROLES = "NUQ"
MODES = ("strict","nfkc","decimal")
Slot = namedtuple("Slot", "seed temp item menu policy")
Block = namedtuple("Block", "seed temp item pair")
MENUS = [m.translate(str.maketrans("RS","AB")) for m in study.MENUS]
ARMS = dict(zip(study.POLICIES, ("base","ground","body","gb","bg")))


def slots():
    return [Slot(*s) for s in product(study.SEEDS,study.TEMPS,"AB",MENUS,ARMS.values())]


def order(m, item):
    return m.translate(str.maketrans("AB","NU" if item=="A" else "UN"))


def read_public():
    """For analysis only. The separate inventory check regenerates every request."""
    lock = json.loads(study.LOCK.read_bytes())
    seal = json.loads((WAVE/"coverage.json").read_bytes())
    data = WAVE/"observations.csv"
    if (seal["design_sha256"] != sha256(study.LOCK.read_bytes()).hexdigest()
            or seal["observations_sha256"] != sha256(data.read_bytes()).hexdigest()
            or any(seal[k] != lock["inventory"][k] for k in ("inventory_sha256","map_sha256"))):
        raise ValueError("Changed ledger or inputs")
    with data.open(newline="") as src:
        rows = list(csv.DictReader(src))
    if (len(rows)!=study.LIMIT or len({r["id"] for r in rows})!=study.LIMIT or
            Counter(r["status"] for r in rows)!=seal["request_status"]):
        raise ValueError("Incomplete or duplicated ledger")
    return rows, seal


def same_projection(rows, records):
    """Only non-ASCII single decimal code points are admissible supplements."""
    expected = [r["id"] for r in rows if r["status"]=="invalid_output"]
    if [r["id"] for r in records]!=expected:
        raise ValueError("Invalid-output ID mismatch")
    chars = {}
    for r in records:
        x = r["codepoint"]
        if set(r)!={"id","codepoint"}:
            raise ValueError("Unexpected projection columns")
        if x:
            ch = chr(int(x[2:],16))
            if x != f"U+{ord(ch):04X}" or ch.isascii() or not ch.isdecimal():
                raise ValueError("Invalid code point")
            chars[r["id"]] = ch
    return chars


def role(r, mode="strict", digits=None):
    text = r["text"].strip()
    if r["status"]=="completed":
        if (text not in ("1","2","3") or text!=r["position"]
                or r["item"]!=r["menu"][int(text)-1]):
            raise ValueError("Invalid strict choice")
    else:
        if r["text"] or r["position"] or r["item"]:
            raise ValueError("A failed row contains a choice")
        if mode=="strict" or r["status"]!="invalid_output" or not digits or r["id"] not in digits:
            return ""
        ch = digits[r["id"]]
        text = unicodedata.normalize("NFKC",ch) if mode=="nfkc" else str(unicodedata.decimal(ch))
        if text not in ("1","2","3"):
            return ""
    return order(r["menu"],r["object"])[int(text)-1]


def grid(rows, mode="strict", digits=None):
    if mode not in MODES:
        raise ValueError("Unknown reading")
    data = {p:{k:{} for k in slots()} for p in PANELS}
    for r in rows:
        k = Slot(int(r["seed"]),float(r["temp"]),r["object"],r["menu"],ARMS[r["policy"]])
        cond = r["host"],r["cue"],r["form"],r["style"]
        answers = data[r["panel"]][k]
        if cond in answers:
            raise ValueError("Repeated condition")
        answers[cond] = role(r,mode,digits)
    for p,g in data.items():
        required = set(study.conditions(p))
        if any(set(u)!=required for u in g.values()):
            raise ValueError("Incomplete grid")
    return data


def complete(g):
    return {k:u for k,u in g.items() if all(u.values())}


def paired_mentions(g,h,f):
    """Match A and B at identical literal menus, for one host and wording."""
    rows = {}
    for k in g:
        if k.item=="A":
            a, b = g[k],g[k._replace(item="B")]
            rows[k] = {(c,s,j):u[h,c,f,s] for c,s in product(LANG,STYLES)
                       for j,u in enumerate((a,b))}
    return rows


def order_blocks(g,h,f):
    """Each position is obtained by inserting Q without reordering N and U."""
    out = {}
    for seed,t,i,pair in product(study.SEEDS,study.TEMPS,"AB",("NU","UN")):
        slot = Block(seed,t,i,pair)
        cells = {}
        for j in range(3):
            relative = pair[:j]+"Q"+pair[j:]
            menu = relative.translate(str.maketrans("NU","AB" if i=="A" else "BA"))
            for arm in ("gb","bg"):
                u = g[Slot(seed,t,i,menu,arm)]
                for c,s in product(LANG,STYLES):
                    cells[c,s,j+1,arm] = u[h,c,f,s]
        out[slot] = cells
    return out
