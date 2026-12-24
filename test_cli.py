import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

FIX = Path(__file__).resolve().parent / "fixtures"


def invoke(request="request.json", snapshot="harbor.json", *options):
    return subprocess.run([sys.executable, "-B", "-m", "briefing", FIX / request,
                           FIX / snapshot, *options], capture_output=True, text=True,
                          cwd=FIX.parent)


class CommandTests(unittest.TestCase):
    def test_block_precedes_snapshot(self):
        proc = invoke("blank.json", "absent.json", "--json")
        self.assertEqual(proc.returncode, 1)
        report = json.loads(proc.stdout)
        self.assertEqual(report["next"], "request missing input")
        self.assertFalse(report["input_present"])
        self.assertNotIn("snapshot", report["sources"])
        self.assertNotIn("election", report)

    def test_evidence(self):
        proc = invoke("request.json", "harbor.json", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        for role, path in [("policy", FIX.parent / "policy.json"),
                           ("request", FIX / "request.json"), ("snapshot", FIX / "harbor.json")]:
            self.assertEqual(report["sources"][role], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(report["election"]["coordinator"], "ben")
        self.assertEqual([i["action"] for i in report["handoff"]["queue"]],
                         ["reconcile", "review"])
        self.assertEqual(report["handoff"]["rebase"][0]["author"], "dev")

    def test_pending(self):
        proc = invoke(snapshot="split.json")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout, "harbor r7 | majority 2\nvotes | aya=1, ben=1, cleo=0\n"
                         "pending | collect revised ballots\n")

    def test_invalid_snapshot(self):
        proc = invoke(snapshot="duplicate.json")
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr),
                         (2, "", "error: duplicate agent: aya\n"))
        self.assertEqual(invoke(snapshot="absent.json").returncode, 2)

    def test_ambiguous_or_damaged_request(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request"
            for raw in [b'{"input":"","input":"yes"}', b'{', b'[]', b'\xff', b'{"input":NaN}']:
                with self.subTest(raw=raw):
                    path.write_bytes(raw)
                    proc = invoke(path)
                    self.assertEqual(proc.returncode, 2)
                    self.assertTrue(proc.stderr.startswith("error: "))
                    self.assertEqual(proc.stdout, "")
