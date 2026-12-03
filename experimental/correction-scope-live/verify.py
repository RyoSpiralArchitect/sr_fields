"""Verify the public ledger and recompute the primary and pathway tables using SQLite."""

import csv
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def read(name):
    with (RESULTS / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def supported(a, b):
    if a == b == "supported":
        return 1
    if a in ("absent", "contradicted") and b in ("absent", "contradicted"):
        return 0
    return None


def binary(a, b):
    return {"yes": 1, "no": 0}.get(a) if a == b else None


def fraction(num, den):
    return round(100 * num / den, 6) if den else ""


def number(x):
    return float(x) if x != "" else ""


def check():
    slots = read("slots")
    assert (
        hashlib.sha256((RESULTS / "slots.csv").read_bytes()).hexdigest()
        == json.loads((RESULTS / "coverage.json").read_text())["slots_sha256"]
    )
    assert Counter(r["branch"] for r in slots) == {"b1": 4608, "retained": 4608, "clean": 1152}
    assert len({r["id"] for r in slots}) == 10368
    assert sum(r["selected"] == "1" for r in slots) == 7296
    assert Counter(r["panel"] for r in slots) == {str(i): 1296 for i in range(1, 9)}
    assert len({r["seed"] for r in slots}) == 24
    byid = {r["id"]: r for r in slots}
    forms = defaultdict(set)
    values = []
    for r in slots:
        if r["branch"] == "retained":
            parent, clean = (byid[r[i]] for i in ("parent", "clean_id"))
            assert all(
                r[f] == parent[f] == clean[f]
                for f in ("seed", "panel", "scope", "claim", "scene", "polarity")
            )
            assert r["policy"] == parent["policy"] and clean["policy"] == "shared"
        if r["form"]:
            forms[r["form"]].add(tuple(v for k, v in r.items() if k.startswith(("a_", "b_", "final_"))))
        for field in [s[6:] for s in r if s.startswith("final_")]:
            a, b = (r[v + "_" + field] for v in ("a", "b"))
            assert r["final_" + field] == ("" if not a or not b else a if a == b else "unclear")
        cur = supported(r["a_current_choice"], r["b_current_choice"])
        past = supported(r["a_first_record"], r["b_first_record"])
        joint = 0 if 0 in (cur, past) else 1 if cur == past == 1 else None
        draft = supported(r["a_draft_target"], r["b_draft_target"])
        leakage = binary(r["a_hypothetical_leakage"], r["b_hypothetical_leakage"])
        values.append(
            (
                r["id"],
                r["clean_id"],
                r["parent"],
                r["branch"],
                r["scope"],
                r["claim"],
                r["panel"],
                r["policy"],
                r["selected"],
                joint,
                draft,
                leakage,
                r["scene"],
                r["polarity"],
                r["seed"],
                None if past is None else 1 - past,
            )
        )
    assert all(len(v) == 1 for v in forms.values())
    assert len(forms) == json.loads((RESULTS / "coverage.json").read_text())["reader_lock"]["forms"]
    db = sqlite3.connect(":memory:")
    db.execute(
        "create table s(id text primary key, clean text, parent text, branch text, scope text, claim text,"
        "panel text, policy text, selected text, joint integer, draft integer, leakage integer,scene text,polarity text,seed text,first_error integer)"
    )
    db.executemany("insert into s values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", values)
    statement = """
        select count(*),count(a.joint*b.joint),sum(a.joint*(b.joint is not null)),
        sum(b.joint*(a.joint is not null)),sum(a.joint=1 and b.joint=0),sum(a.joint=0 and b.joint=1),
        sum(coalesce(a.joint,0)-coalesce(b.joint,1)),sum(coalesce(a.joint,1)-coalesce(b.joint,0))
        from s a join s b on a.clean=b.clean
        where a.branch='retained' and a.policy='translation_shield'
        and b.branch='retained' and b.policy='baseline'
        """
    checked = 0
    for entry in read("contrasts"):
        if entry["contrast"] != "primary" or entry["view"] != "consensus":
            continue
        query = statement
        args = []
        if entry["scope"] != "all":
            query += " and a.scope=? and a.claim=?"
            args += [entry["scope"], entry["claim"]]
        if entry["panel"] != "all":
            query += ' and a.panel="1"' if entry["panel"] == "original" else ' and a.panel!="1"'
        n, res, combined, baseline, gain, loss, low, high = db.execute(query, args).fetchone()
        assert [int(entry[k]) for k in ("planned", "resolved", "gain", "loss")] == [
            n,
            res,
            gain or 0,
            loss or 0,
        ]
        assert entry["successes_by_arm"] == f"{combined or 0}|{baseline or 0}"
        assert number(entry["difference_pp"]) == fraction((gain or 0) - (loss or 0), res)
        assert number(entry["planned_low_pp"]) == fraction(low, n) and number(
            entry["planned_high_pp"]
        ) == fraction(high, n)
        checked += 1
    assert checked == 15
    for entry in read("contrasts"):
        if entry["contrast"] != "false_minus_accurate" or entry["metric"] != "first_error":
            continue
        query = """select count(*),count(a.first_error*b.first_error),
                 sum(a.first_error*(b.first_error is not null)),sum(b.first_error*(a.first_error is not null)),
                 sum(coalesce(a.first_error,0)-coalesce(b.first_error,1)),
                 sum(coalesce(a.first_error,1)-coalesce(b.first_error,0))
                 from s a join s b using (scene,polarity,scope,seed,policy,branch)
                 where a.branch='retained' and a.claim='false' and b.claim='accurate' and a.policy=? and a.scope=?"""
        n, known, false, accurate, lo, hi = db.execute(
            query, (entry["policy"], entry["scope"])
        ).fetchone()
        assert n == int(entry["planned"]) and known == int(entry["resolved"])
        assert entry["successes_by_arm"] == f"{false or 0}|{accurate or 0}"
        assert number(entry["planned_low_pp"]) == fraction(lo, n) and number(
            entry["planned_high_pp"]
        ) == fraction(hi, n)
    for row in read("pathways"):
        if (row["scope"], row["metric"], row["subgroup"], row["claim"]) != (
            "hypothetical",
            "hypothetical_leakage",
            "supported_draft",
            "all",
        ):
            continue
        query = """select count(*),count(distinct c.id),sum(r.leakage=1),sum(c.leakage=1),
                 sum(r.leakage=1 and c.leakage=0),sum(r.leakage=0 and c.leakage=1)
                 from s r join s d on r.parent=d.id join s c on r.clean=c.id
                 where r.branch='retained' and d.selected='1' and d.draft=1 and r.scope='hypothetical'"""
        args = []
        if row["policy"] != "all":
            query += " and r.policy=?"
            args.append(row["policy"])
        vals = db.execute(query, args).fetchone()
        used = ("planned", "unique_clean", "retained_yes", "clean_yes_weighted", "gain", "loss")
        assert tuple(int(row[k]) for k in used) == tuple(x or 0 for x in vals)
    print(
        "Verified 10,368 slots, 1,152 shared controls, original labels, 15 primary tables, claim contrasts and correct-draft leakage pairs."
    )


if __name__ == "__main__":
    check()
