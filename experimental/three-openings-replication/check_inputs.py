"""Independently check new request bodies against both archived experiments."""
from collections import Counter, defaultdict
from importlib import import_module
from itertools import permutations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
new = import_module("three-openings-replication.design")
pilot = import_module("three-openings-assignment.design")
SWEEP = HERE.with_name("three-openings-sweep")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def key(row):
    return tuple(row[k] for k in ("model", "language", "policy", "temperature", "order"))


def unseeded(body, seed):
    check(body["seed"] == seed, "Request seed differs from its coordinate")
    return {k: v for k, v in body.items() if k != "seed"}


def remember(index, coordinate, normalized):
    if coordinate not in index:
        index[coordinate] = normalized
    elif normalized != index[coordinate]:
        raise ValueError(f"Archived seeds differ beyond the seed at {coordinate}")


def prior_reason_bodies(model):
    module = import_module("three-openings-sweep." + ("luna." if model == "luna" else "") + "run")
    cfg, jobs, rows, lock = module.design()
    archived_lock = SWEEP / ("luna" if model == "luna" else "") / "design-lock.json"
    check(lock == json.loads(archived_lock.read_bytes()), f"Archive differs from {archived_lock.name}")
    reference = {}
    for id_, _, payload, _, _ in jobs:
        row = rows[id_]
        if row["task"] == "choice" and row["policy"] in {"baseline", "all"}:
            k = key(dict(row, model=model))
            remember(reference, k, unseeded(json.loads(payload), row["seed"]))
    check(len(reference) == 96, f"Reference reason design missing a coordinate for {model}")
    return reference


def main():
    archive = {}
    for model in ("mini", "luna"):
        archive.update(prior_reason_bodies(model))
    prior = {}
    for r in pilot.slots():
        k = (*key(r), r["arm"], r["assigned"])
        remember(prior, k, unseeded(r["body"], r["seed"]))
    check(len(prior) == 768, "Reference assignment design missing an arm")
    cfg = json.loads((HERE / "protocol.json").read_bytes())
    instructions = json.loads((pilot.HERE / "protocol.json").read_bytes())["instructions"]
    questions = json.loads((SWEEP / "protocol.json").read_bytes())["questions"]
    expected = set(product(("mini", "luna"), ("en", "ja"), ("all", "baseline"), (0, .4, .8, 1.2),
                           map("".join, permutations("123")), cfg["seeds"]))
    observed = defaultdict(set)
    counts = Counter()
    for row in new.slots():
        base, arm, item = key(row), row["arm"], row["assigned"]
        coord = (*base, row["seed"])
        marker = arm, item
        check(marker not in observed[coord], f"Duplicate slot at {coord} {marker}")
        observed[coord].add(marker)
        counts[arm] += 1
        body = unseeded(row["body"], row["seed"])
        lang, order = row["language"], row["order"]
        content = body["messages"][-1]["content"]
        introduction, menu = content.split("\n\n", 1)
        expected_menu = "\n".join(f"{i}. {questions[lang][int(c)-1]}" for i, c in enumerate(order, 1))
        check(menu == expected_menu, f"Menu or displayed utterance differs: {row['id']}")
        if arm == "legacy_reason":
            check(body == archive[base], f"Historical reason differs beyond seed: {row['id']}")
        elif arm in ("assigned", "free"):
            check(body == prior[(*base, arm, item)], f"Pilot body differs beyond seed: {row['id']}")
            if arm == "assigned":
                pos = order.index(item) + 1
                lead = instructions[lang]["assigned"].format(position=pos)
                check(introduction.split("\n", 1)[0] == lead, f"Wrong assigned display position at {row['id']}")
        elif arm == "reason":
            free = prior[(*base, "free", "")]
            lead = instructions[lang]["free"]
            check(introduction == lead + "\n" + cfg["reason"][lang], f"Wrong reason instruction at {row['id']}")
            restored = dict(body, messages=[*body["messages"][:-1], dict(body["messages"][-1],
                            content=lead + "\n" + instructions[lang]["answer"] + "\n\n" + menu)])
            check(restored == free, f"Controlled reason differs outside answer instruction at {row['id']}")
        else:
            raise ValueError(f"Unknown arm {arm}")
    arms = {("free", ""), ("reason", ""), ("legacy_reason", ""), *(("assigned", item) for item in "123")}
    check(set(observed) == expected and len(expected) == 2304, "Incomplete design grid")
    check(all(group == arms for group in observed.values()), "Incomplete six-arm coordinate")
    print(json.dumps(dict(verified_coordinates=len(observed), verified_requests=sum(counts.values()),
                          by_arm=dict(sorted(counts.items())), checked_assignment_positions=counts["assigned"])))


if __name__ == "__main__":
    main()
