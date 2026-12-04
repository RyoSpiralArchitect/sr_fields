"""Execute the mixed-seed replay using the pilot's receipt and projection machinery."""
from importlib import import_module
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
design = import_module("three-openings-seed-crossover.design")
pilot = import_module("three-openings-assignment.live")


def schedule():
    lock = json.loads((design.pilot.PRIOR / "design-lock.json").read_bytes())
    model, rate = lock["model"], lock["rates"]
    jobs, rows = [], {}
    for slot in design.slots():
        key, body = slot["id"], slot["body"]
        if key in rows or body["model"] != model:
            raise ValueError(f"Unexpected identity at {key}")
        rows[key] = {k: slot[k] for k in pilot.FIELDS}
        inp = 256 + len(pilot.legacy.packed(body["response_format"])) + sum(
            len(m["content"].encode()) + 32 for m in body["messages"])
        out = body["max_completion_tokens"]
        cap = (inp * max(rate["input"], rate["cache_write"]) + out * rate["output"]) / 1e6
        jobs.append((key, model, pilot.legacy.packed(body), inp + out, cap))
    if len(jobs) != 1344 or math.fsum(j[4] for j in jobs) > pilot.BUDGET:
        raise ValueError("Invalid replay size or cost envelope")
    return rows, jobs, {model: rate}


def dispatch(db, rows, jobs, rates, limit, workers):
    pilot.legacy.transport.run_jobs(db, jobs[:limit], pilot.BUDGET, pilot.PACER, rates,
                                    HERE.name, workers, network_failure_limit=8)


if __name__ == "__main__":
    pilot.RESULTS = HERE / "results"
    pilot.RUN = HERE.parents[1] / ".runs" / HERE.name
    pilot.schedule = schedule
    pilot.dispatch = dispatch
    pilot.main()
