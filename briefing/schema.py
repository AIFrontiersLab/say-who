"""Validate a closed roster and section proposals before counting votes."""
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def name(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9-]*", value)


def revision(value):
    return type(value) is int and value > 0


def validate(board):
    require(name(board.get("briefing")) and revision(board.get("revision")),
            "invalid briefing or revision")
    agents = board.get("agents")
    require(isinstance(agents, list) and agents, "expected a nonempty agents list")
    roster = {}
    for row in agents:
        require(isinstance(row, dict) and name(row.get("id")), "invalid agent")
        key = row["id"]
        require(key not in roster, "duplicate agent: " + key)
        require(type(row.get("online")) is bool and revision(row.get("revision")),
                "invalid status for " + key)
        roster[key] = row
    for key, row in roster.items():
        vote = row.get("vote")
        require(vote is None or (name(vote) and vote in roster),
                "invalid nominee from " + key)
    edits = board.get("edits")
    require(isinstance(edits, list), "expected an edits list")
    seen = set()
    for edit in edits:
        require(isinstance(edit, dict) and name(edit.get("section"))
                and name(edit.get("author")) and edit["author"] in roster
                and revision(edit.get("base")) and isinstance(edit.get("text"), str)
                and edit["text"].strip(), "invalid edit")
        pair = edit["author"], edit["section"]
        require(pair not in seen, "duplicate proposal for " + pair[1])
        seen.add(pair)
    return roster
