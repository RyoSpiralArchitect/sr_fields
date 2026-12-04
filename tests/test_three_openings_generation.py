"""Check one-attempt generation and sealed replay for the three-opening sweeps."""
from contextlib import closing, redirect_stdout
from importlib import import_module
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experimental"))
mini = import_module("three-openings-sweep.run")
luna = import_module("three-openings-sweep.luna.run")


def tiny_design():
    model = mini.original.MODEL
    keys = ("first", "second")
    jobs = [(key, model, key.encode(), 256, 0.001) for key in keys]
    rows = {k: dict(id=k, task="direct", language="ja", policy="baseline", temperature=0, seed=i,
                    item=1, order="") for i, k in enumerate(keys)}
    cfg = dict(budget_usd=1, requests_per_second=100, tokens_per_minute=100000, max_completion_tokens=16)
    return cfg, jobs, rows, dict(ordered_payloads_sha256=mini.live.inventory(jobs))


def receipt(text):
    return mini.live.packed(dict(model=mini.original.MODEL, service_tier="default", choices=[
        dict(finish_reason="stop", message=dict(content=text))]))


def seed_journal(run, design, texts):
    _, jobs, _, lock = design
    run.mkdir()
    with closing(mini.live.transport.connect_journal("generation", run)) as db:
        mini.live.transport.ensure_identity(db, lock["ordered_payloads_sha256"])
        with db:
            for (key, model, body, _, cost), text in zip(jobs, texts):
                db.execute("INSERT INTO attempt(id,model,request_sha256,max_cost,started,http,body) "
                           "VALUES (?,?,?,?,?,?,?)", (key, model, mini.live.sha(body), cost, 0., 200, receipt(text)))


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
        design = tiny_design()
        with tempfile.TemporaryDirectory() as d:
            run, results = Path(d) / "run", Path(d) / "results"
            seed_journal(run, design, ["archived"])
            (run / "generation.lock").touch()
            with (patch.object(mini, "RUN", run), patch.object(mini, "RESULTS", results),
                  patch.dict("os.environ", {"OPENAI_API_KEY": ""}),
                  patch.object(mini.live.transport, "Transport", autospec=True) as transport,
                  redirect_stdout(io.StringIO())):
                send = transport.return_value.send
                send.return_value = (200, None, receipt("new"), None, None, 0.)
                mini.generate(*design)
                send.assert_called_once_with(b"second")
                mini.verify(design[1], design[2])
            self.assertEqual(json.loads((results / "coverage.json").read_text())["status"], {"completed": 2})
            self.assertIn("archived", (results / "observations.csv").read_text())

    def test_orphaned_generation_lock_cannot_create_a_replacement_journal(self):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "run"
            run.mkdir()
            (run / "generation.lock").touch()
            with (patch.object(mini, "RUN", run), patch.object(mini, "RESULTS", Path(d) / "results"),
                  patch.object(mini.live.transport, "connect_journal", side_effect=AssertionError("Unexpected journal")),
                  self.assertRaisesRegex(ValueError, "without the original journal")):
                mini.generate(*tiny_design())
            self.assertFalse((run / "generation.sqlite3").exists())

    def test_empty_replacement_journal_cannot_acquire_the_frozen_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "run"
            run.mkdir()
            (run / "generation.lock").touch()
            (run / "generation.sqlite3").touch()
            with (patch.object(mini, "RUN", run), patch.object(mini, "RESULTS", Path(d) / "results"),
                  patch.object(mini.live.transport, "Transport", side_effect=AssertionError("Unexpected HTTP")),
                  self.assertRaisesRegex(ValueError, "lacks the matching request inventory")):
                mini.generate(*tiny_design())
            self.assertEqual((run / "generation.sqlite3").stat().st_size, 0)

    def test_recover_compares_surviving_files_before_restoring_either(self):
        design = tiny_design()
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            original, other, results = (Path(d) / name for name in ("original", "other", "results"))
            seed_journal(original, design, ["archived", "second"])
            seed_journal(other, design, ["different", "second"])
            ledger, seal = results / "observations.csv", results / "coverage.json"
            with patch.object(mini, "RESULTS", results):
                with patch.object(mini, "RUN", original):
                    mini.recover(*design)
                for survivor, missing in ((ledger, seal), (seal, ledger)):
                    saved, expected = survivor.read_bytes(), missing.read_bytes()
                    missing.unlink()
                    with (patch.object(mini, "RUN", other), self.assertRaisesRegex(ValueError, "surviving public")):
                        mini.recover(*design)
                    self.assertFalse(missing.exists())
                    self.assertEqual(survivor.read_bytes(), saved)
                    with patch.object(mini, "RUN", original):
                        mini.recover(*design)
                    self.assertEqual(missing.read_bytes(), expected)

    def test_interrupted_publication_can_finish_with_the_original_journal(self):
        design = tiny_design()
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            run, results = Path(d) / "run", Path(d) / "results"
            seed_journal(run, design, ["archived", "second"])
            ledger, seal = results / "observations.csv", results / "coverage.json"
            link = os.link

            def interrupt_seal(source, destination):
                if destination == seal:
                    raise OSError("Interrupted at coverage publication")
                link(source, destination)

            with patch.object(mini, "RUN", run), patch.object(mini, "RESULTS", results):
                with patch.object(mini.os, "link", side_effect=interrupt_seal), self.assertRaisesRegex(OSError, "Interrupted"):
                    mini.recover(*design)
                self.assertFalse(seal.exists())
                saved = ledger.read_bytes()
                mini.recover(*design)
                full = seal.read_bytes()
                for prefix in (b"", full[:20]):
                    seal.write_bytes(prefix)
                    mini.recover(*design)
                    self.assertEqual(seal.read_bytes(), full)
                self.assertEqual(ledger.read_bytes(), saved)

    def test_torn_seal_without_a_ledger_needs_a_complete_archived_digest(self):
        design = tiny_design()
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            original, other, results = (Path(d) / name for name in ("original", "other", "results"))
            seed_journal(original, design, ["archived", "second"])
            seed_journal(other, design, ["different", "second"])
            ledger, seal = results / "observations.csv", results / "coverage.json"
            with patch.object(mini, "RESULTS", results):
                with patch.object(mini, "RUN", original):
                    mini.recover(*design)
                saved, full = ledger.read_bytes(), seal.read_bytes()
                ledger.unlink()
                digest = json.loads(full)["observations_sha256"].encode("ascii")
                end = full.index(digest) + len(digest) + 1
                for fragment in (b"", full[:20], full[:end - 2]):
                    seal.write_bytes(fragment)
                    for run in (other, original):
                        with patch.object(mini, "RUN", run), self.assertRaises(ValueError):
                            mini.recover(*design)
                        self.assertFalse(ledger.exists())
                        self.assertEqual(seal.read_bytes(), fragment)
                seal.write_bytes(full[:end])
                with patch.object(mini, "RUN", other), self.assertRaisesRegex(ValueError, "surviving public"):
                    mini.recover(*design)
                self.assertFalse(ledger.exists())
                self.assertEqual(seal.read_bytes(), full[:end])
                with patch.object(mini, "RUN", original):
                    mini.recover(*design)
                self.assertEqual((ledger.read_bytes(), seal.read_bytes()), (saved, full))


if __name__ == "__main__":
    unittest.main()
