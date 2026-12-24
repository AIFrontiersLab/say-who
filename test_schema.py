import json
from pathlib import Path
import unittest

from briefing.election import elect


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).parent / "fixtures" / "harbor.json"
        self.board = json.loads(path.read_text())

    def test_bad_agent_fields(self):
        for field, value in [("revision", True), ("online", 1), ("vote", "ghost"),
                             ("vote", []), ("id", "a\nb")]:
            with self.subTest(field=field):
                row = self.board["agents"][0]
                previous, row[field] = row[field], value
                with self.assertRaises(ValueError):
                    elect(self.board)
                row[field] = previous

    def test_duplicate_edit(self):
        self.board["edits"].append(self.board["edits"][0])
        with self.assertRaisesRegex(ValueError, "duplicate proposal"):
            elect(self.board)

    def test_bad_edits(self):
        for field, value in [("base", 0), ("author", "ghost"), ("text", " ")]:
            with self.subTest(field=field):
                edit = self.board["edits"][0]
                previous, edit[field] = edit[field], value
                with self.assertRaisesRegex(ValueError, "invalid edit"):
                    elect(self.board)
                edit[field] = previous
