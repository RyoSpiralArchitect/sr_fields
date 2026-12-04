"""Check one-attempt generation and sealed replay for the three-opening sweeps."""
from contextlib import closing, redirect_stdout
from importlib import import_module
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experimental"))
mini = import_module("three-openings-sweep.run")
luna = import_module("three-openings-sweep.luna.run")


class SweepGeneration(unittest.TestCase):
    def test_generate_checks_both_published_sweeps_without_private_state(self):
        for study in (mini, luna):
            with self.subTest(study=study.__name__), tempfile.TemporaryDirectory() as d:
                run = Path(d) / "absent"
                with (patch.object(study, "RUN", run), patch.object(sys, "argv", [study.__file__, "generate"]),
                      patch.object(mini.live.transport, "Transport", side_effect=AssertionError("Unexpected HTTP")),
                      redirect_stdout(io.StringIO()) as output):
                    study.main()
                self.assertIn("Verified 32256 public slots.", output.getvalue())
                self.assertFalse(run.exists())

    def test_incomplete_or_corrupt_ledger_cannot_start_a_new_journal(self):
        for files in (("observations.csv",), ("coverage.json",), ("observations.csv", "coverage.json")):
            with self.subTest(files=files), tempfile.TemporaryDirectory() as d:
                results, run = Path(d) / "results", Path(d) / "run"
                results.mkdir()
                for name in files:
                    (results / name).write_text('{"observations_sha256":"wrong"}')
                with (patch.object(mini, "RESULTS", results), patch.object(mini, "RUN", run),
                      patch.object(mini.live.transport, "Transport", side_effect=AssertionError("Unexpected HTTP")),
                      self.assertRaisesRegex(ValueError, "Incomplete public results|digest changed")):
                    mini.generate({}, [], {}, {})
                self.assertFalse((run / "generation.sqlite3").exists())

    def test_resuming_preserves_the_first_reply_and_sends_only_the_missing_slot(self):
        model = mini.original.MODEL
        keys = ("first", "second")
        jobs = [(key, model, key.encode(), 256, 0.001) for key in keys]
        rows = {k: dict(id=k, task="direct", language="ja", policy="baseline", temperature=0,
                        seed=i, item=1, order="") for i, k in enumerate(keys)}
        cfg = dict(budget_usd=1, requests_per_second=100, tokens_per_minute=100000, max_completion_tokens=16)
        digest = mini.live.inventory(jobs)

        def receipt(word):
            return mini.live.packed(dict(model=model, service_tier="default", choices=[
                dict(finish_reason="stop", message=dict(content=word))]))

        with tempfile.TemporaryDirectory() as d:
            run, results = Path(d) / "run", Path(d) / "results"
            run.mkdir()
            with closing(mini.live.transport.connect_journal("generation", run)) as db:
                mini.live.transport.ensure_identity(db, digest)
                with db:
                    db.execute("INSERT INTO attempt(id,model,request_sha256,max_cost,started,http,body) "
                               "VALUES (?,?,?,?,?,?,?)",
                               ("first", model, mini.live.sha(b"first"), 0.001, 0., 200, receipt("archived")))
            with (patch.object(mini, "RUN", run), patch.object(mini, "RESULTS", results),
                  patch.dict("os.environ", {"OPENAI_API_KEY": ""}),
                  patch.object(mini.live.transport, "Transport", autospec=True) as transport,
                  redirect_stdout(io.StringIO())):
                send = transport.return_value.send
                send.return_value = (200, None, receipt("new"), None, None, 0.)
                mini.generate(cfg, jobs, rows, dict(ordered_payloads_sha256=digest))
                send.assert_called_once_with(b"second")
                mini.verify(jobs, rows)
            self.assertEqual(json.loads((results / "coverage.json").read_text())["status"], {"completed": 2})
            self.assertIn("archived", (results / "observations.csv").read_text())


if __name__ == "__main__":
    unittest.main()
