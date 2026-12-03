"""Find direct phrase differences on odd seeds, then count them on even seeds."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from pair_data import LANGUAGES, PAIRS, RESULTS, pairs
from phrases import count_terms, eval_phrase, pick
from reasons import normalize, write_table
from run import compile_prompt


def main():
    summary, examples = [], []
    system_hashes = json.loads((HERE.parents[1] / "design-lock.json").read_text())[
        "system_hashes"
    ]
    for (lang, left, right), coordinates in sorted(pairs().items()):
        systems = {}
        for field in (left, right):
            prompt = compile_prompt(
                preset="custom", mode="structured", language=lang, field_ids=[field]
            )
            assert prompt["instructions_sha256"] == system_hashes[f"{lang}-{field}"]
            systems[field] = normalize(prompt["instructions"])
        same = [
            (b, a)
            for a, b in coordinates
            if a["status"] == b["status"] == "completed" and a["choice"] == b["choice"]
        ]
        discover = [(b, a) for b, a in same if int(a["seed"]) % 2 == 1]
        heldout = [(b, a) for b, a in same if int(a["seed"]) % 2 == 0]
        heldout_by_ids = {(b["id"], a["id"]): (b, a) for b, a in heldout}
        assert len(discover) + len(heldout) == len(same)
        pos, neg = count_terms(discover, lang)
        for direction, term in (
            ("increase", pick(pos, neg)),
            ("decrease", pick(neg, pos)),
        ):
            stats = eval_phrase(heldout, term, lang, direction)
            example_key = (stats.pop("example_arm_id"), stats.pop("example_ref_id"))
            row = dict(
                language=lang,
                left=left,
                right=right,
                discovery_direction=direction,
                phrase=term,
                discovery_pairs=len(discover),
                discovery_right_only=pos[term] if term else "",
                discovery_left_only=neg[term] if term else "",
                heldout_pairs=stats["n"],
                left_hits=stats["ref_hits"],
                right_hits=stats["arm_hits"],
                right_only=stats["gain"],
                left_only=stats["loss"],
                delta_pp=stats["delta_pp"],
                literal_in_left_system=int(term in systems[left]) if term else "",
                literal_in_right_system=int(term in systems[right]) if term else "",
            )
            for c in "123":
                for key, suffix in (
                    ("n", "pairs"),
                    ("gain", "right_only"),
                    ("loss", "left_only"),
                ):
                    row[f"c{c}_{suffix}"] = stats[f"c{c}_{key}"]
            summary.append(row)
            if example_key in heldout_by_ids:
                b, a = heldout_by_ids[example_key]
                assert (a["seed"], a["order"], a["position"], a["choice"]) == (
                    b["seed"],
                    b["order"],
                    b["position"],
                    b["choice"],
                )
                examples.append(
                    dict(
                        language=lang,
                        left=left,
                        right=right,
                        phrase=term,
                        discovery_direction=direction,
                        order=a["order"],
                        seed=a["seed"],
                        choice=a["choice"],
                        position=a["position"],
                        left_id=a["id"],
                        right_id=b["id"],
                        left_reason=a["reason"],
                        right_reason=b["reason"],
                    )
                )
    assert len(summary) == len(PAIRS) * len(LANGUAGES) * 2
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "phrases.csv", summary)
    write_table(RESULTS / "phrase-examples.csv", examples)
    print(
        f"Replayed {len(summary)} phrase directions and {len(examples)} matched examples."
    )


if __name__ == "__main__":
    main()
