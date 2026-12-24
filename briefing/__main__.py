import argparse
import json
import sys

from .workflow import run


def summary(result):
    if not result["input_present"]:
        return "block | " + result["next"]
    election = result["election"]
    lines = [f'{result["briefing"]} r{result["revision"]} | majority {election["threshold"]}',
             "votes | " + (", ".join(f"{k}={v}" for k, v in election["votes"].items()) or "none")]
    if result["status"] == "pending":
        lines.append("pending | " + result["next"])
    else:
        lines.append("coordinator | " + election["coordinator"])
        for item in result["handoff"]["queue"]:
            authors = ", ".join(p["author"] for p in item["proposals"])
            lines.append(f'{item["action"]} | {item["section"]} | {authors}')
        for edit in result["handoff"]["rebase"]:
            lines.append(f'rebase | {edit["section"]} | {edit["author"]} from r{edit["base"]}')
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Elect a briefing coordinator offline")
    parser.add_argument("request")
    parser.add_argument("snapshot")
    parser.add_argument("--json", action="store_true", help="include evidence and provenance")
    args = parser.parse_args()
    try:
        result = run(args.request, args.snapshot)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else summary(result))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0 if result.get("status") == "elected" else 1


if __name__ == "__main__":
    sys.exit(main())
