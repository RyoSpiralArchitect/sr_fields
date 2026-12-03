"""Use a no-Field response as a third reference on the same choice, order and seed."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pair_data import arms, COORDS, LANGUAGES, PAIRS, RESULTS
from pair_metrics import score
from reasons import write_table


def main():
    fields = arms()
    out = []
    for lang in LANGUAGES:
        for left, right in PAIRS:
            triples = [
                tuple(fields[lang, name][k] for name in ("baseline", left, right))
                for k in COORDS
            ]
            held = [t for t in triples if len({r["choice"] for r in t}) == 1]
            assert all(len({r["position"] for r in t}) == 1 for t in held)
            for selected in ("all", "1", "2", "3"):
                subset = [
                    t for t in held if selected == "all" or t[0]["choice"] == selected
                ]
                scored = [[score(r) for r in t] for t in subset]
                for metric in score(triples[0][0]):
                    values = [sum(t[i][metric] for t in scored) for i in range(3)]
                    out.append(
                        dict(
                            language=lang,
                            left=left,
                            right=right,
                            choice=selected,
                            planned=len(triples),
                            n=len(subset),
                            metric=metric,
                            common_sum=values[0],
                            left_sum=values[1],
                            right_sum=values[2],
                        )
                    )
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "matched-control.csv", out)
    print(f"Verified {len(out)} three-way strata against the common-only replies.")


if __name__ == "__main__":
    main()
