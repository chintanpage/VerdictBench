"""Offline reproduction, disclosure boundaries, paired analysis and negative controls."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bench import evaluate, load
from demo import ROOT, demo
from prepare import prepare, write_packet
from review import export, same_json, score, verify
from scoring import compare_runs


class ReviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.key = load(ROOT / "suite-key.json")
        self.bundle = load(ROOT / "suite-bundle.json")

    def test_paired(self):
        self.assertEqual(demo()["comparison"]["paired"], dict(
            expected=36, both_pass=24, gained=4, lost=2, neither_pass=6,
            delta_pp=5.555556, extra_before=0, extra_after=0))

    def test_changed_unexpected_ids_never_change_expected_denominator(self):
        def report(extra):
            rows = self.key["cases"] + [dict(id=extra, state="clear", evidence=[])]
            return evaluate(self.key, dict(run=self.key["run"], results=rows), self.bundle)
        old, new = report("extra-old"), report("extra-new")
        compare_runs(old, new)
        comparison = new["comparison"]
        self.assertEqual(comparison["changes"]["regressed"], ["extra-new"])
        self.assertEqual(comparison["changes"]["recovered"], ["extra-old"])
        self.assertEqual(comparison["paired"], dict(expected=36, gained=0, lost=0,
                         both_pass=36, neither_pass=0, delta_pp=0, extra_before=1, extra_after=1))
        self.assertEqual(new["verdict"], "FAIL")

    def test_all_missing(self):
        previous = evaluate(self.key, dict(run=self.key["run"], results=self.key["cases"]), self.bundle)
        current = evaluate(self.key, dict(run=self.key["run"], results=[]), self.bundle)
        compare_runs(previous, current)
        paired = current["comparison"]["paired"]
        self.assertEqual((paired["lost"], paired["delta_pp"]), (36, -100))

    def test_packet_fields(self):
        packet = prepare(self.key, self.bundle)
        self.assertEqual(set(packet), {"instructions", "observations", "response"})
        self.assertEqual(packet["observations"], self.bundle["artifacts"])
        self.assertEqual(packet["response"]["results"], [
            {"id": k, "state": "skipped", "evidence": []}
            for k in sorted(c["id"] for c in self.key["cases"])])
        self.assertEqual(evaluate(self.key, packet["response"], self.bundle)["counts"]["NOT TESTED"], 36)

    def test_packet_incomplete(self):
        self.bundle["artifacts"].popitem()
        self.assertRaises(ValueError, prepare, self.key, self.bundle)

    def test_packet_changed(self):
        self.bundle["artifacts"]["log-gap.record"] += "!"
        self.assertRaises(ValueError, prepare, self.key, self.bundle)

    def test_packet_requires_verified_key(self):
        self.assertRaises(ValueError, prepare, load(ROOT / "manifest.json"), None)

    def test_packet_no_overwrite(self):
        args = (ROOT / "suite-key.json", ROOT / "suite-bundle.json", self.tmp / "first.json")
        write_packet(*args)
        self.assertEqual(load(args[-1]), prepare(self.key, self.bundle))
        self.assertRaises(FileExistsError, write_packet, *args)

    def test_reproduction(self):
        result = score(ROOT / "suite-key.json", ROOT / "suite-candidate.json",
                       ROOT / "suite-bundle.json", ROOT / "suite-baseline.json")
        folder = export(result, self.tmp)
        verify(result, folder / "result.json")
        self.assertNotEqual(export(result, self.tmp), folder)
        self.assertEqual(set(p.name for p in folder.iterdir()),
                         {"review.html", "result.json", "candidate.sarif"})
        sarif = load(folder / "candidate.sarif")
        self.assertEqual(len(sarif["runs"][0]["results"]), 36)
        for path in folder.iterdir():
            text = path.read_text(encoding="utf-8")
            for observation in self.bundle["artifacts"].values():
                self.assertNotIn(observation, text)

    def test_edited_result(self):
        original = demo()
        saved = export(original, self.tmp) / "result.json"
        for field in ("metrics", "baseline", "evidence", "paired", "evaluator"):
            with self.subTest(field=field):
                edited = demo()
                if field == "metrics":
                    edited["metrics"]["f1"] = 1
                elif field == "baseline":
                    edited["comparison"]["baseline"]["rows"].pop()
                elif field == "evidence":
                    edited["rows"][0]["evidence"][0]["cited"] = 1
                elif field == "paired":
                    edited["comparison"]["paired"]["lost"] = 0
                else:
                    edited["evaluator"] = "other"
                saved.write_text(json.dumps(edited), encoding="utf-8")
                self.assertRaises(ValueError, verify, original, saved)

    def test_bool_and_number_distinct(self):
        self.assertFalse(same_json(True, 1))
        self.assertFalse(same_json(1, True))
        self.assertTrue(same_json(1.0, 1))

    def test_duplicate_saved_keys(self):
        target = self.tmp / "bad.json"
        target.write_text('{"a":0,"a":1}', encoding="utf-8")
        self.assertRaises(ValueError, verify, {"a": 1}, target)

    def test_verify_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "review.py"), "--demo", *args],
                                  cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(run().returncode, 0)
        saved, = self.tmp.glob("VerdictBench-*/result.json")
        self.assertEqual(run("--verify", saved).returncode, 0)
        saved.write_text("{}", encoding="utf-8")
        self.assertEqual(run("--verify", saved).returncode, 2)
