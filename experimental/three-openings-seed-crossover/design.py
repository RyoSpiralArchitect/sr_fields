"""Replay archived request bodies in one seed- and arm-balanced schedule."""
import argparse
from collections import defaultdict
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
pilot = import_module("three-openings-assignment.design")
replication = import_module("three-openings-replication.design")
LOCK = HERE / "design-lock.json"
OLD = (96201, 96202)
NEW = tuple(range(97401, 97413))


def rank(*parts):
    return sha256(pilot.packed(["ask-replay-block-order-v1", *parts])).digest()


def build():
    conditions = defaultdict(lambda: defaultdict(dict))
    for archive in (pilot, replication):
        for row in archive.slots():
            if row["language"] != "ja" or row["model"] != "mini":
                continue
            arm = row["arm"]
            if arm != "free" and (arm != "assigned" or row["assigned"] != "1"):
                continue
            key = (row["policy"], row["temperature"], row["order"])
            arms = conditions[row["seed"]][key]
            if arm in arms:
                raise ValueError("Duplicate archived condition")
            arms[arm] = row
    seeds = OLD + NEW
    if set(conditions) != set(seeds):
        raise ValueError("Unexpected seeds")
    order = {s: sorted(conditions[s], key=lambda k: rank("condition", s, k)) for s in seeds}
    free_first = {s: set(sorted(range(48), key=lambda b: rank("arm", s, b))[:24]) for s in seeds}
    rows = []
    for s in seeds:
        if len(order[s]) != 48 or set(order[s]) != set(order[OLD[0]]):
            raise ValueError("Incomplete grid")
    for block in range(48):
        older = sorted(OLD, key=lambda s: rank("older", block, s))
        newer = sorted(NEW, key=lambda s: rank("newer", block, s))
        for half, old_seed in enumerate(older):
            group = [old_seed, *newer[6*half:6*(half+1)]]
            for s in sorted(group, key=lambda s: rank("within", block, s)):
                pair = conditions[s][order[s][block]]
                arms = ("free", "assigned") if block in free_first[s] else ("assigned", "free")
                rows.extend(pair[a] for a in arms)
    if len(rows) != 1344 or len({r["id"] for r in rows}) != 1344:
        raise ValueError("Incomplete schedule")
    sources = [HERE / f for f in ("design.py", "plan.md", "run.py")]
    sources += [a.HERE / f for a in (pilot, replication) for f in ("design-lock.json", "results/coverage.json")]
    sources += [pilot.HERE / "live.py", pilot.PRIOR / "content-analysis/permission.py"]
    lock = dict(planned=len(rows), blocks=48, seeds=list(seeds),
                ordered_rows_sha256=sha256(pilot.packed(rows)).hexdigest(),
                sources={str(p.relative_to(HERE.parent)): sha256(p.read_bytes()).hexdigest() for p in sources})
    return rows, lock


def slots():
    rows, lock = build()
    if lock != json.loads(LOCK.read_bytes()):
        raise ValueError("Mixed schedule differs from the frozen design")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "check"])
    if parser.parse_args().action == "freeze" and not LOCK.exists():
        with LOCK.open("x", encoding="utf-8") as f:
            f.write(json.dumps(build()[1], indent=2, sort_keys=True) + "\n")
    print(f"Verified {len(slots())} scheduled requests.")
