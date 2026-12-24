from collections import Counter

from .schema import validate


def elect(board):
    roster = validate(board)
    active = {key for key, row in roster.items()
              if row["online"] and row["revision"] == board["revision"]}
    ballots = []
    counts = Counter()
    for key in sorted(roster):
        nominee = roster[key].get("vote")
        if key not in active:
            reason = "voter unavailable or out of date"
        elif nominee is None:
            reason = "abstained"
        elif nominee not in active:
            reason = "nominee unavailable or out of date"
        else:
            reason = "counted"
            counts[nominee] += 1
        ballots.append(dict(voter=key, nominee=nominee, reason=reason))
    threshold = len(roster) // 2 + 1
    winner = next((key for key in active if counts[key] >= threshold), None)
    return dict(ballots=ballots, threshold=threshold, coordinator=winner,
                votes={key: counts[key] for key in sorted(active)})
