# Say Who

Five research agents are revising a harbor briefing in parallel. Aya counts eleven arrivals and Ben counts twelve. Dev has a weather note based on yesterday’s draft. Someone needs to coordinate the review, but the request that triggered the election might contain nothing more than a tab. Should the team start counting votes?

The first decision in this foundation lesson is whether to start at all. **Require a nonblank input string before electing a coordinator.** If the check fails, request missing input. Once the check passes, use a local snapshot to count ballots and prepare a section-by-section handoff for the winner. The exercise ends with a proposed work list. No agent receives a message and no briefing is changed.

Lesson `multi-agent-01-required-input` belongs to the multi-agent family. The prerequisite is `route-skill`. You should be comfortable following a request through a policy decision and reading small JSON objects.

## Contents

- [Quick start](#quick-start)
- [Original demo](#original-demo)
- [Architecture](#architecture)
- [Worked examples](#worked-examples)
- [Preparing a snapshot](#preparing-a-snapshot)
- [Reading the evidence](#reading-the-evidence)
- [Failure modes and troubleshooting](#failure-modes-and-troubleshooting)
- [Tradeoffs](#tradeoffs)
- [Exercises with solutions](#exercises-with-solutions)

## Quick start

Use Python 3.9 or newer from the directory containing this README. Everything runs offline with the standard library. The agents, votes, and observations in `fixtures/` are synthetic. You need no accounts, services, downloads, or environment variables. The `-B` flag keeps Python from writing bytecode caches.

```sh
python3 -B -m briefing fixtures/request.json fixtures/harbor.json
python3 -B -m briefing --help
python3 -B -m unittest -v
```

The first command prints a handoff. The second describes the two positional paths and the optional JSON report. The last discovers the supplied decision test and the extension tests. In particular, `test_cli.py` starts separate Python processes to check the actual command, its output streams, and its exit codes. `test_workflow.py` varies requests and ballots in temporary files. `test_schema.py` checks invalid records at the election boundary.

## Original demo

Start with the smaller program to isolate the lesson from the voting rules. Read [the skill](SKILL.md), [the policy](policy.json), and [the sample batch](sample.json). Predict what happens for a string containing words, an empty string, and an absent field. Run the supplied program from the project root.

```sh
python3 -B demo.py sample.json
```

Its output matches [expected.json](expected.json).

```json
[
  {
    "decision": "allow",
    "next": "elect a coordinator"
  },
  {
    "decision": "block",
    "next": "request missing input"
  },
  {
    "decision": "block",
    "next": "request missing input"
  }
]
```

Notice where the first result stops. It records permission to hold an election. You still have no evidence about who is available or how anyone voted. The extension uses the same `demo.decide` function on one request per invocation, then follows through on that permission. Keep the batch file for the demo. The extension expects a single object because each run describes one election.

## Architecture

The [original Mermaid diagram](architecture.mmd) covers the initial decision. This diagram follows the additional work through the CLI.

```mermaid
flowchart TD
    A[Policy and request bytes] --> B[Parse and fingerprint]
    B --> C{Nonblank input string?}
    C -->|No| D[Request missing input]
    C -->|Yes| E[Read and fingerprint snapshot]
    E --> F[Validate roster and proposals]
    F --> G[Count eligible ballots]
    G --> H{Full roster majority?}
    H -->|No| I[Collect revised ballots]
    H -->|Yes| J[Group edits for coordinator]
    D --> K[Summary or JSON report]
    I --> K
    J --> K
    B -->|Invalid data| L[Error on stderr]
    E -->|Unreadable| L
    F -->|Invalid data| L
```

Follow `briefing/workflow.py` to see the order of operations. It checks that the local policy still describes this lesson. The guard first tests the type of `input`, then strips surrounding whitespace and checks whether any characters remain. A number, list, boolean, object, or null fails even if converting it to text would produce a long string. The policy field `input_present` names the result computed by the program. A caller cannot grant permission by supplying that flag.

The early return matters. The command needs both path arguments for its syntax, but a blocked request never opens the snapshot. After permission, `schema.py` checks the complete snapshot before `election.py` counts a single ballot. Only a winner triggers `handoff.py`. The command in `__main__.py` renders the result and chooses the exit code.

## Worked examples

### A request with invisible content

The blank fixture includes spaces, a tab, a Unicode em space, and a caller-supplied true flag. Give it an intentionally nonexistent snapshot path.

```sh
python3 -B -m briefing fixtures/blank.json absent.json
```

Standard output is exactly

```text
block | request missing input
```

The command exits with code 1. The next useful action is to ask the requester what work needs coordination. An example answer is “Coordinate the harbor survey briefing and resolve conflicting arrival counts.” That answer is already in `fixtures/request.json`. Use it with the real snapshot below.

### A winner with competing edits

```sh
python3 -B -m briefing fixtures/request.json fixtures/harbor.json
```

```text
harbor r7 | majority 3
votes | aya=0, ben=3, cleo=0
coordinator | ben
reconcile | arrivals | aya, ben
review | methods | cleo
rebase | weather | dev from r6
```

The exit code is 0. Three of five roster members voted for Ben, including Ben himself. Dev is still working on revision 6 and Eli is offline. Their votes for Aya do not count. The summary shows every eligible nominee, including those with zero votes.

Read the final three lines as Ben’s work list. Compare the arrival claims against the morning log before selecting a count. Check Cleo’s proposed methods sentence separately. Ask Dev to revisit the weather note against revision 7 before considering it for inclusion. Election victory gives Ben responsibility for the comparison. It provides no evidence that twelve is the correct count.

### Permission without a winner

```sh
python3 -B -m briefing fixtures/request.json fixtures/split.json
```

```text
harbor r7 | majority 2
votes | aya=1, ben=1, cleo=0
pending | collect revised ballots
```

This independent three-person scenario exits with code 1. Aya and Ben nominate each other and Cleo abstains. The original objective is usable, so requesting the same input again would waste a round. Collect a revised snapshot with enough support for one candidate. There is no handoff while the result is pending.

### A broken roster

```sh
python3 -B -m briefing fixtures/request.json fixtures/duplicate.json
```

Standard output is empty. Standard error contains

```text
error: duplicate agent: aya
```

The exit code is 2. Two records claim the same identity. Picking the last one would let file order decide which vote survives. Resolve the identity problem before rerunning the election.

## Preparing a snapshot

When experimenting, make local copies of the fixtures so the examples remain reproducible. Use UTF-8 JSON objects with unique keys. The request needs only `input`. The snapshot describes a single briefing with the following fields.

| Field | Meaning |
| --- | --- |
| `briefing` | Short identifier for the document |
| `revision` | Positive integer identifying the draft under review |
| `agents` | Nonempty array of distinct roster members |
| `edits` | Array of proposed changes, possibly empty |

Identifiers for briefings, agents, and sections begin with a lowercase ASCII letter. Subsequent characters can also be digits or hyphens. Every member has an `id`, a boolean `online`, and a positive integer `revision`. A missing or null `vote` means abstention. A named vote must identify a roster member. Self-votes are allowed. Both voter and nominee must be online and on the briefing revision for a vote to count.

Compute the threshold by dividing the full roster size by two, rounding down, and adding one. Each member has at most one ballot, so two nominees cannot both reach that threshold. Even a unanimous group of two connected agents cannot elect someone on a five-person roster.

Every edit needs a roster `author`, a `section`, a positive integer `base` revision, and nonblank `text`. Submit at most one proposal per author per section. An edit can remain useful after its author goes offline. Its own base determines whether it enters review. Any mismatch, including a base ahead of the briefing, goes into the rebase list.

Within a current section, identical proposals retain all contributors and produce one review item. Different strings trigger reconciliation, even if the difference is punctuation or trailing whitespace. Sections and authors appear in sorted order so rearranging the source arrays cannot change the work list.

## Reading the evidence

```sh
python3 -B -m briefing fixtures/request.json fixtures/harbor.json --json
```

Look first at `decision` and `input_present` for the guard result. Then read `status` for the election outcome and `next` for the remaining work. A blocked report ends before election status exists. For allowed requests, `objective` preserves the trimmed instruction. Under `election.ballots`, trace each voter to a nominee and a reason. Compare counted rows with `votes` and `threshold` inside the same object. The winning report includes full proposal text in `handoff.queue` and older or otherwise mismatched work in `handoff.rebase`.

The `sources` object lists SHA-256 fingerprints by role. `briefing/source.py` computes each digest from the same bytes it parses. A blocked report has only policy and request fingerprints. For replay, retain the original local files and compare all available fingerprints before comparing results. Even a final newline changes the digest. A match helps identify the inputs used for a run. It cannot establish who wrote them or whether a ballot is genuine.

## Failure modes and troubleshooting

| Symptom | What to check |
| --- | --- |
| Exit 1 with `block` | Inspect the actual string after trimming. An `input_present` flag alone has no effect. |
| Exit 1 with `pending` | Check abstentions, nominee availability, revision mismatches, and the full roster threshold. |
| Exit 2 with a JSON error | Check encoding, double quotes, duplicate keys, and trailing commas. |
| `expected a JSON object` | Use the single request fixture instead of the demo array. |
| `unexpected lesson policy` | Compare the local policy with the supplied lesson values. |
| `No module named briefing` | Run from the directory containing `briefing/` and `demo.py`. |
| A missing file appears only after fixing input | The guard now permits snapshot access. Check the second path against the working directory. |

When scripting, capture standard error separately. A recovery instruction is a valid result on standard output even though the process returns 1. A parsing or validation error leaves no usable decision report. In a shell configured to stop on nonzero status, run the failure examples individually.

## Tradeoffs

The required-input rule is deliberately narrow. A single punctuation mark passes. The program never interprets the instruction or verifies that the requested topic matches the snapshot. Pairing the correct files remains the operator’s responsibility.

A fixed majority tolerates some missing votes while preventing a small connected minority from appointing itself. It can also stall work during an outage. Each run evaluates one frozen snapshot independently. There are no leases, persistent terms, or protections against two different snapshots producing different winners. The exercise models a local decision and provides no distributed locking.

## Exercises with solutions

### 1. Can a number start an election?

In a request copy, try `{"input": 7}`, then `{"input": " 7 "}`. Use the harbor snapshot both times. Predict the first point where execution differs.

**Solution.** The number fails the type check and returns the recovery instruction. The string survives trimming as `"7"` and Ben wins. This illustrates why meaningful instructions would require a separate rule.

### 2. Can one abstention change the outcome?

In a copy of the split snapshot, set Cleo’s vote to `"aya"`. Run the command with the valid request. What work should appear?

**Solution.** Aya receives two votes and Ben receives one. The threshold remains two. Aya wins and the summary ends at the coordinator line because the edits array is empty.

### 3. Can you remove a conflict without losing attribution?

Copy Aya’s exact arrival sentence into Ben’s proposal in a harbor copy. Compare the JSON reports before and after.

**Solution.** The arrivals action changes to `review`. Both records remain in the proposals array. The snapshot fingerprint changes while the policy and request fingerprints stay fixed. The election still gives Ben three votes because proposal text has no influence on ballots.
