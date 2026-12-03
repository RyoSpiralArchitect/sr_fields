"""Locate all rare scene choices and first-position English word choices in the logged runs."""

from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1]))
from atlas_common import load, SOURCES
from reasons import write_table

OUT = HERE / "results"


def payload_groups():
    """Group on the full reconstructed request after removing the requested seed."""
    identities = {}
    for study, (directory, *_) in SOURCES.items():
        file = "run.py" if study == "initial" else "experiment.py"
        spec = spec_from_file_location("rare_requests_" + study, directory / file)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        jobs, coordinates, lock = module.design()
        assert lock == json.loads((directory / "design-lock.json").read_text())
        for row_id, _, raw, _, _ in jobs:
            body = json.loads(raw)
            assert body.pop("seed") == coordinates[row_id]["seed"]
            canonical = json.dumps(
                body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            )
            identities[row_id] = sha256(canonical.encode()).hexdigest()
    return identities


def main():
    rows = load()
    assert all(r["status"] == "completed" for r in rows)
    hashes = payload_groups()
    assert set(hashes) == {r["id"] for r in rows}
    by_order = defaultdict(list)
    for row in rows:
        by_order[row["study"], row["language"], row["order"]].append(row)
    orders = []
    for (study, lang, order), group in sorted(by_order.items()):
        counts = Counter(r["choice"] for r in group)
        orders.append(
            dict(
                study=study,
                language=lang,
                order=order,
                n=len(group),
                scene_position=order.index("1") + 1,
                word_position=order.index("3") + 1,
                scene=counts["1"],
                story=counts["2"],
                word=counts["3"],
            )
        )
    support, recurrences, examples = [], [], []
    for lang, event, choice in (
        ("en", "scene", "1"),
        ("ja", "scene", "1"),
        ("en", "word_first", "3"),
    ):
        eligible = [
            r
            for r in rows
            if r["language"] == lang and (event == "scene" or r["order"][0] == "3")
        ]
        by_hash = defaultdict(list)
        for r in eligible:
            by_hash[hashes[r["id"]]].append(r)
        for scope in ("combined", *SOURCES):
            sample = [r for r in eligible if scope == "combined" or r["study"] == scope]
            if not sample:
                continue
            hits = [r for r in sample if r["choice"] == choice]
            counts = Counter(hashes[r["id"]] for r in hits)
            support.append(
                dict(
                    study=scope,
                    language=lang,
                    event=event,
                    n=len(sample),
                    hits=len(hits),
                    distinct_study_seed_order=len(
                        {(r["study"], r["seed"], r["order"]) for r in hits}
                    ),
                    distinct_prompt_groups=len({hashes[r["id"]] for r in sample}),
                    positive_groups=len(counts),
                    singleton_groups=sum(v == 1 for v in counts.values()),
                    repeat_groups=sum(v >= 2 for v in counts.values()),
                )
            )
        for digest, group in sorted(by_hash.items()):
            if not any(r["choice"] == choice for r in group):
                continue
            arms = defaultdict(list)
            for r in group:
                arms[r["study"], r["policy"], r["order"]].append(r)
            for (study, arm, order), draws in sorted(arms.items()):
                hits = [r for r in draws if r["choice"] == choice]
                recurrences.append(
                    dict(
                        language=lang,
                        event=event,
                        prompt_sha256_without_seed=digest,
                        study=study,
                        arm=arm,
                        order=order,
                        n=len(draws),
                        hits=len(hits),
                        odd_hits=sum(int(r["seed"]) % 2 for r in hits),
                        even_hits=sum(int(r["seed"]) % 2 == 0 for r in hits),
                    )
                )
                for r in hits:
                    examples.append(
                        dict(
                            event=event,
                            study=study,
                            language=lang,
                            arm=arm,
                            order=order,
                            seed=r["seed"],
                            choice=choice,
                            position=r["position"],
                            id=r["id"],
                            prompt_sha256_without_seed=digest,
                            reason=r["reason"],
                        )
                    )
    OUT.mkdir(exist_ok=True)
    write_table(OUT / "rare-orders.csv", orders)
    write_table(OUT / "rare-support.csv", support)
    write_table(OUT / "rare-recurrences.csv", recurrences)
    write_table(
        OUT / "rare-examples.csv",
        sorted(
            examples, key=lambda r: (r["event"], r["language"], r["study"], r["id"])
        ),
    )
    for c in support:
        if c["study"] == "combined":
            print(c)


if __name__ == "__main__":
    main()
