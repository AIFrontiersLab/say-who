from pathlib import Path

from demo import decide
from .election import elect
from .handoff import plan
from .source import read_object

POLICY = Path(__file__).resolve().parent.parent / "policy.json"


def run(request_path, board_path):
    policy, policy_hash = read_object(POLICY)
    if policy != dict(operation="elect a coordinator", guard="required-input",
                      field="input_present", recovery="request missing input"):
        raise ValueError("unexpected lesson policy")
    request, request_hash = read_object(request_path)
    result = decide(request, policy)
    sources = dict(policy=policy_hash, request=request_hash)
    result.update(sources=sources, input_present=result["decision"] == "allow")
    if not result["input_present"]:
        return result

    board, sources["snapshot"] = read_object(board_path)
    election = elect(board)
    result.update(briefing=board["briefing"], revision=board["revision"],
                  election=election, objective=request["input"].strip())
    if election["coordinator"] is None:
        result.update(status="pending", next="collect revised ballots")
    else:
        result.update(status="elected", next="review proposals", handoff=plan(board))
    return result
