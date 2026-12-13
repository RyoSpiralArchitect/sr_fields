"""Offline checks of all payloads in the first balanced panel."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import menu as m


class Inputs(unittest.TestCase):
    def test_partition(self):
        jobs, maps, n = m.schedule("seed1")
        self.assertEqual(n, 4)
        anchors = 0
        for k, model, raw, *_ in jobs:
            spec = maps[k]
            req = json.loads(raw)
            self.assertEqual(model, "gpt-6-luna")
            self.assertEqual(req["seed"], spec["seed"])
            msgs = req["messages"]
            self.assertEqual([x["role"] for x in msgs],
                             ["system", "user", "assistant", "user", "assistant", "user"])
            s, first, six, cue, line, last = [x["content"] for x in msgs]
            h, l, r, q = (spec[key] for key in m.AXES)
            self.assertEqual(s, m.prev.system("en", spec["policy"]))
            self.assertEqual(six, "6")
            self.assertEqual(cue, m.prev.CUE[h])
            self.assertEqual(line, m.prev.LINES[spec["insert"]][spec["condition"]])
            for text, prompt, lang, order in [(first, m.prev.FIRST[h], l, spec["arm"]),
                                               (last, m.prev.NEXT[q], r, spec["second"])]:
                a, b = text.split("\n\n")
                self.assertEqual(a, prompt)
                self.assertEqual(b.splitlines(), [f"{i}. {m.prev.ITEMS[lang][x]}"
                                                    for i,x in enumerate(m.ORDERS[order], 1)])
                self.assertEqual(m.ORDERS[order][5:], "43")
            if h == l == r == q:
                prior = dict(spec, user=h, system="en", kind="main")
                self.assertEqual(req, m.prev.body(prior))
                anchors += 1
        self.assertEqual(anchors, 3072)


if __name__ == "__main__":
    unittest.main()
