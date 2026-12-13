"""Exploratory path accounting for the all-Japanese to all-English switch."""
from collections import defaultdict
from itertools import permutations


def paths(axes, changes, pp, n):
    """Average the marginal switch at each of the 24 possible language-change paths.

    A path is an accounting identity over the factorial, not a temporal sequence.
    """
    totals = defaultdict(list)
    for order in permutations(axes):
        x = "J"*len(axes)
        for a in order:
            k = axes.index(a)
            y = x[:k] + "E" + x[k+1:]
            totals[a].append(changes(x,y))
            x = y
    for a,rows in totals.items():
        out = {"axis":a}
        for col in ("D_J","D_E","R"):
            v = [r[col] for r in rows]
            out[col] = pp(sum(v),n*len(v))
        out["min_R"] = pp(min(r["R"] for r in rows),n)
        out["max_R"] = pp(max(r["R"] for r in rows),n)
        out["reversed_paths"] = sum(r["D_J"]<0<r["D_E"] for r in rows) if n else ""
        yield out
