"""Verify display order, policy and language boundaries, ledger membership and reported counts offline."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run


def check():
    jobs, planned, lock = run.design()
    assert lock == json.loads((HERE / "design-lock.json").read_text())
    prompts = {}
    for key, model, raw, _, _ in jobs:
        body = json.loads(raw)
        row = planned[key]
        lang = row["language"]
        task, system = body["messages"][1]["content"], body["messages"][0]["content"]
        options = run.CONFIG["questions"][lang]
        intro, display = task.split("\n\n")
        assert intro == run.CONFIG["task"][lang]
        shown = [line.split(". ", 1) for line in display.splitlines()]
        assert [p for p, _ in shown] == ["1", "2", "3"]
        assert "".join(str(options.index(text) + 1) for _, text in shown) == row["order"]
        assert prompts.setdefault((lang, row["policy"]), system) == system
        assert body["model"] == model == run.MODEL and body["seed"] == row["seed"]
    for lang in ("en", "ja"):
        base = (run.ROOT / "prompts" / f"base.{lang}.md").read_text().strip()
        assert prompts[lang, "baseline"] == base
        for (l, policy), prompt in prompts.items():
            if l != lang or policy == "baseline":
                continue
            assert prompt.startswith(base + "\n\n")
            ids = [c["id"] for c in json.loads(prompt[len(base) :])["fields"]]
            assert ids == (
                [f["id"] for f in run.catalog()[0]["fields"]] if policy == "all" else [policy]
            )
    csv_file = run.RESULT / "observations.csv"
    coverage = json.loads((run.RESULT / "coverage.json").read_text())
    assert hashlib.sha256(csv_file.read_bytes()).hexdigest() == coverage["observations_sha256"]
    with csv_file.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(planned) == len(set(r["id"] for r in rows)) == 8064
    assert Counter(r["status"] for r in rows) == coverage["status"]
    counts = Counter()
    for r in rows:
        design = planned[r["id"]]
        assert all(str(v) == r[k] for k, v in design.items())
        if r["status"] == "completed":
            assert r["reason"].strip()
            choice = r["order"][int(r["position"]) - 1]
            assert choice == r["choice"]
            counts[r["language"], r["policy"], choice] += 1
        else:
            assert not r["reason"] and not r["position"] and not r["choice"]
    with (run.RESULT / "choice-distributions.csv").open(newline="") as f:
        table = [
            r
            for r in csv.DictReader(f)
            if r["order"] == "*"
            and r["kind"] == "content"
            and r["language"] != "*"
            and r["policy"] != "*"
        ]
    assert len(table) == 84
    for r in table:
        assert (
            int(r["count"]) == counts[r["language"], r["policy"], r["option"]]
            and int(r["planned"]) == 288
        )
    print(
        "8,064 request bodies, 28 policy prompts, slot hashes and 84 absolute choice counts verified."
    )


if __name__ == "__main__":
    check()
