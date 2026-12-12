"""Offline invariants on the frozen schedules, including missing-parent propagation."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as a
import study as s


class ForkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s.configure()

    def fixture(self, wave):
        jobs, maps, _, upstream, blocked = s.build(wave)
        rows = []
        for k, *_ in jobs:
            r = dict(id=k, status="completed", text="6\n" if wave=="first" else "見渡すため。", item="4")
            r.update({key:str(v) for key,v in maps[k].items()})
            if k in self.missing:
                r.update(status="invalid_output", text="?", item="")
            rows.append(r)
        return rows, dict(inventory_sha256=s.live.inventory(jobs), upstream=upstream,
                          blocked_free_parents=blocked, map_sha256=s.live.sha(s.live.packed(maps)),
                          receipts_sha256=wave)

    def test_forks(self):
        self.missing = set()
        with patch.object(s.collect, "public", self.fixture):
            first = s.first()[0]
            why = s.build("why")[0]
            jobs, maps, _, _, blocked = s.build("next")
        self.assertEqual([len(first),len(why),len(jobs),len(blocked)], [2304,960,4608,0])
        bodies = {k: json.loads(b) for k,_,b,*_ in jobs}
        for key,m in maps.items():
            body = bodies[key]
            msgs = body["messages"]
            self.assertEqual(body["seed"],m["seed"]+1000)
            self.assertEqual(msgs[-1]["content"],s.menu(s.NEXT,m["second"]))
            self.assertEqual(msgs[2]["content"], "6" if m["task"]=="fixed" else "6\n")
            self.assertEqual(len(msgs),6 if m["reason_id"] else 4)
            self.assertEqual(msgs[:-1],bodies[key[:-1]+("B" if key[-1]=="A" else "A")]["messages"][:-1])
            if m["path"]=="delayed":
                other = bodies[key.replace("-delayed-","-direct-")]
                self.assertEqual(dict(body, messages=msgs[:3]+msgs[-1:]), other)
                self.assertEqual([x["content"] for x in msgs[3:5]],[s.WHY,"見渡すため。"])

    def test_missing_dependency(self):
        bad, missing_reason = [k for k,*_ in s.first()[0] if k.endswith("-bare")][:2]
        self.missing = {bad, "why-"+missing_reason}
        with patch.object(s.collect, "public", self.fixture):
            jobs, maps, _, _, blocked = s.build("next")
        self.assertEqual(set(blocked),self.missing)
        self.assertEqual(len(jobs),4602)
        self.assertEqual([m["path"] for m in maps.values() if m["parent"]==missing_reason],["direct"]*2)

    def test_positions(self):
        for arm, order in s.ORDERS.items():
            for task, text, target in [("bare","1",order[0]),("reason_digit","確認したい。\n6","4"),
                                       ("digit_reason","7\n一歩。","3"),("reason_digit","6\n理由",None),
                                       ("bare","６",None),("digit_reason","7",None)]:
                with patch.object(s.live,"response",return_value=("completed",text)):
                    status, out = s.parse("first", dict(order=order,task=task), None)
                self.assertEqual(out.get("item"),target)
                self.assertEqual(status,"completed" if target else "invalid_output")
                self.assertEqual(out["text"],text)

    def test_direction(self):
        x = a.compare([("3","4"),("4","3"),("5","3"),("1","2"),("3","3")])
        self.assertEqual((x["gain"],x["loss"],x["changed"],x["delta_pp"]),(2,1,4,20))


if __name__ == "__main__":
    unittest.main()
