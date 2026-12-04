"""Replay each frozen mini input on Luna with an isolated journal and result set."""

import argparse
from importlib import import_module, util
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY.parent))
mini = import_module("three-openings-sweep.run")
live = mini.live
RUN = mini.ROOT / ".runs" / "three-openings-sweep-luna"
RESULTS = HERE / "results"


def request_jobs(mini_jobs, model, effort, rates):
    for key, mini_model, original_payload, token_allowance, _ in mini_jobs:
        original = json.loads(original_payload)
        if "reasoning_effort" in original or original["model"] != mini_model:
            raise ValueError(f"Unexpected controls on mini request {key}")
        payload = live.packed(dict(original, model=model, reasoning_effort=effort))
        # Normalize the delivered bytes back to mini's model controls and verify the full payload.
        back = json.loads(payload)
        if back.pop("reasoning_effort") != effort or back["model"] != model:
            raise ValueError(f"Luna controls differ at {key}")
        back["model"] = mini_model
        if live.packed(back) != original_payload:
            raise ValueError(f"Additional request differences at {key}")
        output = original["max_completion_tokens"]
        inp = token_allowance - output
        cost = (inp * max(rates["input"], rates["cache_write"]) + output * rates["output"]) / 1e6
        yield key, model, payload, token_allowance, cost


def design():
    cfg, original_jobs, rows, mini_lock = mini.design()
    parent_lock = (STUDY / "design-lock.json").read_bytes()
    if mini_lock != json.loads(parent_lock):
        raise ValueError("Mini design differs from its published lock")
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    model, effort = protocol["model"], protocol["reasoning_effort"]
    reference = (STUDY.parent / protocol["rates_source"]).read_bytes()
    rates_source = json.loads(reference)
    historical_coverage = (STUDY.parent / protocol["snapshot_source"]).read_bytes()
    history = json.loads(historical_coverage)["models"]["luna"]
    if (model != rates_source["models"]["luna"] or history["snapshot"] != model or effort != "none"):
        raise ValueError("Model settings differ from the planned historical Luna profile")
    rates = rates_source["rates"]["luna"]
    cfg = dict(cfg, model=model, reasoning_effort=effort, budget_usd=protocol["budget_usd"])
    jobs = list(request_jobs(original_jobs, model, effort, rates))
    cap = math.fsum(j[4] for j in jobs)
    if cap > cfg["budget_usd"]:
        raise ValueError(f"Full replay exceeds budget: USD {cap:.6f}")
    lock = dict(requests=len(jobs), by_task=mini_lock["by_task"], first_two=mini_lock["first_two"],
                model=model, reasoning_effort=effort, rates=rates, system_hashes=mini_lock["system_hashes"],
                parent_ordered_payloads_sha256=mini_lock["ordered_payloads_sha256"],
                ordered_payloads_sha256=live.inventory(jobs), maximum_rate_card_usd=round(cap, 6),
                sources={"../design-lock.json": live.sha(parent_lock), "reference_rates": live.sha(reference),
                         "historical_coverage": live.sha(historical_coverage),
                         **{name: live.sha((HERE / name).read_bytes()) for name in ("plan.md", "protocol.json")}})
    return cfg, jobs, rows, lock


def replay_runtime(rates):
    # The parent study stores its journal path and rate card at module scope. A separate instance
    # preserves its exact execution and decoding code while keeping both archives independent.
    spec = util.spec_from_file_location("three_openings_luna_runtime", STUDY / "run.py")
    runner = util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    runner.RUN = RUN
    runner.RESULTS = RESULTS
    runner.live = SimpleNamespace(transport=live.transport, response=live.response, sha=live.sha,
                                  packed=live.packed, formatted=live.formatted, lock_file=live.lock_file,
                                  RATES=rates)
    return runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "check", "generate", "recover", "verify"))
    action = parser.parse_args().action
    cfg, jobs, rows, lock = design()
    freeze_path = HERE / "design-lock.json"
    if action == "freeze":
        live.lock_file(freeze_path, lock)
        print("Frozen", len(jobs), "matched Luna requests. Maximum rate-card USD", lock["maximum_rate_card_usd"])
    elif json.loads(freeze_path.read_bytes()) != lock:
        raise ValueError("Luna replay differs from its frozen design")
    elif action == "check":
        print("Verified", len(jobs), "matched requests,", lock["ordered_payloads_sha256"])
    else:
        runner = replay_runtime({cfg["model"]: lock["rates"]})
        if action == "verify":
            runner.verify(jobs, rows)
        elif action == "generate":
            runner.generate(cfg, jobs, rows, lock)
        else:
            runner.recover(cfg, jobs, rows, lock)


if __name__ == "__main__":
    main()
