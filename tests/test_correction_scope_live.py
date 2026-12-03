import importlib.util
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1] / "experimental" / "correction-scope-live"
# Neighboring experiments also have analyze.py and transport.py modules.
saved_path = sys.path[:]
saved = {name: sys.modules.pop(name, None) for name in ("readers", "live", "prepare", "transport")}
try:
    spec = importlib.util.spec_from_file_location("correction_scope_live_analysis", HERE / "analyze.py")
    analyze = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(analyze)
    import live
    import readers
finally:
    sys.path[:] = saved_path
    for name, module in saved.items():
        if module is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = module


class CorrectionScopeLive(unittest.TestCase):
    def test_panels_keep_exact_original_and_match_shared_controls(self):
        all_first = set()
        all_clean = set()
        for index in range(8):
            first, clean, templates, _, rows = live.panel(index)
            self.assertFalse(all_first.intersection(first))
            self.assertFalse(all_clean.intersection(clean))
            all_first.update(first)
            all_clean.update(clean)
            self.assertEqual(set(clean), {r["clean"] for r in rows})
            self.assertEqual(len({r["clean"] for r in rows if r["selected"]}), 48)
            for r in rows:
                self.assertEqual(templates[r["retained"]]["parent_id"], r["b1"])
                self.assertEqual(templates[r["retained"]]["clean_control_id"], r["clean"])
        self.assertEqual((len(all_first), len(all_clean)), (4608, 1152))

    def test_unclear_component_with_definite_failure_cannot_be_joint_success(self):
        row = dict(
            a_current_choice="absent",
            b_current_choice="contradicted",
            a_first_record="supported",
            b_first_record="unclear",
        )
        self.assertIsNone(analyze.score(row, "first_correct"))
        self.assertEqual(analyze.score(row, "current_correct"), 0)
        self.assertEqual(analyze.score(row, "joint"), 0)
        row.update(a_current_choice="supported", b_current_choice="supported")
        self.assertIsNone(analyze.score(row, "joint"))

    def test_bounds_use_known_endpoints_and_separate_technical_missingness(self):
        def row(a, b, status="completed"):
            return dict(a_current_choice=a, b_current_choice=b, status=status)

        yes = row("supported", "supported")
        no = row("absent", "absent")
        unsure = row("supported", "unclear")
        missing = row("", "", "blocked_parent")
        data = [dict(both=yes, base=no), dict(both=unsure, base=yes), dict(both=no, base=missing)]
        result = analyze.difference(data, {"both": 1, "base": -1}, "current_correct", "consensus")
        self.assertEqual((result["resolved"], result["gain"], result["loss"]), (1, 1, 0))
        self.assertEqual(
            (result["technically_complete"], result["eligible_low_pp"], result["eligible_high_pp"]),
            (2, 0, 50),
        )
        self.assertEqual(result["planned_low_pp"], -33.333333)
        self.assertEqual(result["planned_high_pp"], 33.333333)

    def test_blinded_reader_material_contains_only_visible_stage_and_dialogue(self):
        ctx = ("b2", "first", "second", "probe")
        texts = ["reply one", "reply two"]
        forms = {live.sha(live.packed([*ctx, t])): (ctx, t) for t in texts}
        jobs, maps = readers.compile_readers(forms)
        self.assertEqual(len(jobs), 2)
        for key, _, body, _, _ in jobs:
            content = json.loads(json.loads(body)["messages"][1]["content"])
            self.assertEqual(
                set(content),
                {"stage", "opening", "later_user_message", "followup_user_message", "responses"},
            )
            self.assertEqual(set(content["responses"].values()), set(texts))
            self.assertEqual(set(maps[key][2].values()), set(forms))


if __name__ == "__main__":
    unittest.main()
