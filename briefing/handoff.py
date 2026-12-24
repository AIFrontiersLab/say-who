from collections import defaultdict


def plan(board):
    """Group alternatives without overwriting any contributor's text."""
    current = defaultdict(list)
    rebase = []
    for edit in sorted(board["edits"], key=lambda e: (e["section"], e["author"])):
        if edit["base"] != board["revision"]:
            rebase.append(edit)
        else:
            current[edit["section"]].append(edit)
    queue = []
    for section, proposals in current.items():
        distinct = {item["text"] for item in proposals}
        action = "reconcile" if len(distinct) > 1 else "review"
        queue.append(dict(section=section, action=action, proposals=proposals))
    return dict(queue=queue, rebase=rebase)
