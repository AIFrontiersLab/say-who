import json
from pathlib import Path
import tempfile
import unittest

from briefing.workflow import run

FIX = Path(__file__).resolve().parent / "fixtures"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "input.json"
        self.board = json.loads((FIX / "harbor.json").read_text())

    def evaluate(self):
        self.path.write_text(json.dumps(self.board))
        return run(FIX / "request.json", self.path)

    def test_required_string(self):
        for req in [{}, *[{"input": value} for value in [False, 1, [], {}, None, "", " \n"]]]:
            with self.subTest(req=req):
                self.path.write_text(json.dumps(req))
                self.assertEqual(run(self.path, FIX / "absent")["decision"], "block")

    def test_no_majority_even_with_active_plurality(self):
        self.board["agents"][0]["vote"] = "eli"
        result = self.evaluate()
        self.assertEqual(result["status"], "pending")
        self.assertEqual(result["election"]["votes"]["ben"], 2)
        self.assertIn("nominee", result["election"]["ballots"][0]["reason"])
        self.assertNotIn("handoff", result)

    def test_order_independent_and_identical_proposals(self):
        self.board["edits"][2]["text"] = self.board["edits"][3]["text"]
        first = self.evaluate()
        self.board["agents"].reverse()
        self.board["edits"].reverse()
        second = self.evaluate()
        for key in ["election", "handoff"]:
            self.assertEqual(first[key], second[key])
        group = first["handoff"]["queue"][0]
        self.assertEqual(group["action"], "review")
        self.assertEqual(len(group["proposals"]), 2)

    def test_no_available_agents(self):
        for row in self.board["agents"]:
            row["online"] = False
        result = self.evaluate()
        self.assertEqual(result["election"]["votes"], {})
        self.assertIsNone(result["election"]["coordinator"])
