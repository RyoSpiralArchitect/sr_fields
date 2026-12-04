"""Freeze and rebuild the counterbalanced free-choice and assignment requests."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name("three-openings-sweep")
sys.path.insert(0, str(HERE.parents[1] / "runtime"))
from field_observatory.prompts import catalog, compile_prompt

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["position", "answer"],
          "properties": {"position": {"type": "integer", "enum": [1, 2, 3]}, "answer": {"type": "string"}}}
LOCK = HERE / "design-lock.json"


def packed(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def build():
    cfg = json.loads((HERE / "protocol.json").read_bytes())
    prior = json.loads((PRIOR / "protocol.json").read_bytes())
    old_lock = json.loads((PRIOR / "design-lock.json").read_bytes())
    fields = [f["id"] for f in catalog()[0]["fields"]]
    rows, system_hashes = [], {}
    for lang, items in prior["questions"].items():
        instruction = cfg["instructions"][lang]
        for policy in cfg["policies"]:
            baseline = policy == "baseline"
            prompt = compile_prompt(preset="custom", mode="baseline" if baseline else "structured",
                                    language=lang, field_ids=[] if baseline else fields)
            key = f"{lang}-{policy}"
            system_hashes[key] = prompt["instructions_sha256"]
            if system_hashes[key] != old_lock["system_hashes"][key]:
                raise ValueError(f"Archived system instructions differ for {key}")
            for perm in itertools.permutations("123"):
                order = "".join(perm)
                menu = "\n".join(f"{i}. {items[int(item)-1]}" for i, item in enumerate(order, 1))
                for model, t, seed, item in itertools.product(cfg["models"], cfg["temperatures"],
                                                               cfg["seeds"], ("", "1", "2", "3")):
                    arm = "assigned" if item else "free"
                    lead = instruction[arm].format(position=order.index(item)+1 if item else "")
                    utterance = lead + "\n" + instruction["answer"] + "\n\n" + menu
                    body = dict(model=cfg["models"][model], messages=[
                        dict(role="system", content=prompt["instructions"]), dict(role="user", content=utterance)],
                        response_format=dict(type="json_schema", json_schema=dict(name="reply", strict=True, schema=SCHEMA)),
                        max_completion_tokens=cfg["max_completion_tokens"], temperature=t, seed=seed, top_p=1,
                        n=1, store=False, service_tier="default")
                    if model == "luna":
                        body["reasoning_effort"] = "none"
                    id_ = f"assign-{model}-{lang}-{policy}-{t:g}-{order}-{seed}-{item or 'free'}"
                    rows.append(dict(id=id_, model=model, language=lang, policy=policy, temperature=t, seed=seed,
                                     order=order, arm=arm, assigned=item, body=body))
    rows.sort(key=lambda r: sha256(packed([cfg["order_salt"], r["id"]])).digest())
    for index, (model, arm) in enumerate((("mini", "free"), ("luna", "assigned"))):
        j = next(j for j, r in enumerate(rows) if r["model"] == model and r["arm"] == arm)
        rows.insert(index, rows.pop(j))
    if len(rows) != 1536 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Incomplete assignment design")
    sources = [HERE/"design.py", HERE/"protocol.json", HERE/"plan.md", PRIOR/"protocol.json", PRIOR/"metrics.json",
               PRIOR/"direct.py", PRIOR/"content-analysis/permission.py", PRIOR/"content-analysis/bread.py"]
    lock = dict(planned=len(rows), coordinates=len(rows)//4, first_two=[r["id"] for r in rows[:2]],
                system_hashes=system_hashes, ordered_requests_sha256=sha256(packed(rows)).hexdigest(),
                sources={str(p.relative_to(HERE.parent)): sha256(p.read_bytes()).hexdigest() for p in sources})
    return rows, lock


def slots():
    rows, lock = build()
    if json.loads(LOCK.read_bytes()) != lock:
        raise ValueError("Requests or protocol differ from the frozen design")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "check"])
    action = parser.parse_args().action
    if action == "freeze" and not LOCK.exists():
        _, lock = build()
        with LOCK.open("x", encoding="utf-8") as out:
            out.write(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    print(f"Verified {len(slots())} requests.")
