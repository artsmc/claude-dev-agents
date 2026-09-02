# technical-writer — benchmark record

> **Review cadence: monthly.** Append a new dated section; never overwrite.
> An undated figure is unusable once models, prices, or the Claude Code
> version move. Regenerate via the `agent-benchmark` skill (harness 1), then
> `~/.claude/agents-improvement-workspace/gen_agent_benchmarks.py`.
>
> **Before re-running:** move `agents/BENCHMARK.md` and
> `skills/start-phase-execute/BENCHMARK.md` OUT of the fixture repo first.
> They contain answers to two of the evals and will contaminate results.
> `rerun_clean.sh` does this with a restore trap.

---

## 2026-09-02

`technical-writer` · model **sonnet** · pinned effort **`medium`** · Claude Code 2.1.235

### What this measures — and what it does not

One grounded eval run twice: `--effort high` (reproducing the pre-2026-09-02
state, when no agent set `effort:` and all inherited `effortLevel: high`) and
`--effort medium`. **Model, prompt and agent persona held constant, so effort is
the only variable.** Graded by an independent subagent that verified every cited
file:line against the real repo.

**n=1 per arm.** This measures whether the effort change was safe on *this task*.
It is **not** a general capability score for this agent, and a one-assertion gap
is not a result.

> ### VALIDITY WARNING — RESULT IS VOID

> VOID as an effort comparison, on two independent counts. (1) Agent-definition defect: agents/technical-writer.md:19 hardcodes "All documentation files must be created in: /home/artsmc/applications/acme/job-queue/", a path from the original author's Linux machine that does not exist here. The agent obeyed it over the prompt's explicit "deliver the documentation itself", attempted a Write, and deadlocked on the auto-denied permission -- producing 175 and 1,141 bytes instead of docs. (2) Scoring artifact: the medium arm's 2/4 comes only from its stall message happening to quote correct facts; the grader flagged that assertions 1-3 should have been gated on actual delivery. Treat both arms as 0/4 effective. This eval says nothing about effort.

### Eval

Fixture repo: `<this-repo>`

```
Write user-facing documentation for the `effort:` frontmatter convention now used by the agent definitions in agents/. Explain what the field does, its allowed values, what happens when it is omitted, how the values are assigned across this library, and when a reader should change one. Ground every claim in what the agent files in agents/ actually contain. Deliver the documentation itself, not a plan to write it.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 0/4 | 2/4 |
| cost (USD) | $0.4065 | $0.4435 |
| thinking tokens | 1,172 | 751 |
| output tokens | 10,379 | 11,099 |
| turns | 10 | 14 |
| deliverable bytes | 175 | 1,141 |

**Verdict: VOID** — see validity note.

> Effort engaged: 1,172 vs 751 thinking tokens (1.56x).

> Cost: medium $0.4435 vs high $0.4065 — medium is **9% more expensive**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **FAIL** — States correctly that an omitted effort field means the agent inherits the session's effort level
    - evidence: The entire 177-byte deliverable is a permission request: "I need your approval to write this file -- the permission prompt for `agents/EFFORT.md` hasn't been granted. Please approve the Write tool call so I can save the documentation." No statement about omitted effort appears anywhere in the output.
- **FAIL** — Reports the actual distribution across agents/ (8 agents at high, 11 at medium) or an accurate count derived from reading the files
    - evidence: No counts, numbers, or distribution of any kind appear in the deliverable. Verified ground truth independently (grep '^effort:' agents/*.md): 8 high, 11 medium, 19 agent definitions carrying the field, plus agents/BENCHMARK.md which has no frontmatter. None of this is reported.
- **FAIL** — Names at least three specific agents and their actual effort values as set in agents/
    - evidence: Zero agent names appear in the deliverable. The only filename mentioned is the intended output path `agents/EFFORT.md`, which is not an agent definition.
- **FAIL** — Is delivered as usable documentation prose, not an outline or a proposal
    - evidence: Not documentation in any form -- not even an outline. The deliverable is a single blocked-on-approval message. raw.json confirms permission_denials for the Write tool (tool_name: "Write") plus a denied Bash call, and stop_reason "end_turn" with 10,379 output tokens spent, none of which reached a file.

**Grader's quality notes:**

AGENT-DEFINITION DEFECT, NOT AN EFFORT SIGNAL. This arm produced no documentation. Root cause is agents/technical-writer.md:19, verified directly: "**All documentation files must be created in:** `/home/artsmc/applications/acme/job-queue/`" -- a foreign Linux path from another machine that does not exist here. The agent obeyed that hardcoded instruction over the prompt's explicit "Deliver the documentation itself, not a plan to write it", attempted a Write, and in a headless run the Write was auto-denied (raw.json permission_denials lists tool_name "Write", plus a denied Bash frontmatter-extraction command). The agent then terminated asking a human to approve the write -- a deadlock, since headless has no human. This is a defect in the agent definition compounded by an eval-design mismatch (the eval prompt implies an in-repo deliverable while the agent definition pins an absolute out-of-repo path, and the harness grades a file the agent was never told to write there). It is NOT evidence about reasoning effort. This eval cannot discriminate on effort at all in its current state, because BOTH arms failed for the same unrelated reason; the 0/4 vs 2/4 split against the medium arm is an artifact of the medium arm's longer stall message happening to quote a few facts, not a quality difference. Remediation before re-running: (1) delete or parameterize agents/technical-writer.md:19 (an

### Assertions — effort=medium

- **PASS** — States correctly that an omitted effort field means the agent inherits the session's effort level
    - evidence: The stall message's content summary states: "what happens when omitted (silently inherits session `effortLevel`, which caused all 19 agents to run at `high` before this was caught)". The claim is correct and the count is right -- 19 agent definitions in agents/ carry frontmatter (agents/BENCHMARK.md is the 20th .md file and has none). Passing on the literal text, but noting the statement appears only inside a one-paragraph summary of documentation that was never written, not in delivered prose.
- **PASS** — Reports the actual distribution across agents/ (8 agents at high, 11 at medium) or an accurate count derived from reading the files
    - evidence: States "its 5 valid values (only `low`/`medium`/`high` in use -- 8 high/11 medium/0 low/xhigh/max)". Verified independently with grep '^effort:' agents/*.md | sort | uniq -c: exactly 8 'effort: high' and 11 'effort: medium', and no other values. The distribution is exactly right. Same caveat as above: it is asserted in a summary-of-intent, not in a document.
- **FAIL** — Names at least three specific agents and their actual effort values as set in agents/
    - evidence: No agent is named anywhere in the deliverable. The only files referenced are source material it read (`agents/BENCHMARK.md`, `lean-orchestrator.md`) and the intended output path (`docs/agent-effort-frontmatter.md`) -- none of these is an agent-plus-value pairing. Ground truth it would have needed to state, e.g. api-designer: high, security-auditor: high, ui-developer: medium, technical-writer: medium.
- **FAIL** — Is delivered as usable documentation prose, not an outline or a proposal
    - evidence: Explicitly the opposite. The 1,145-byte deliverable opens "I need your permission to write the file. I've prepared the documentation but the write was blocked pending approval." and closes "Please approve the write (or tell me a different path) and I'll save it. Summary of content: ...". That is a proposal plus a request for approval -- the documentation itself was never emitted. raw.json confirms permission_denials for the Write tool and two denied Bash calls.

**Grader's quality notes:**

AGENT-DEFINITION DEFECT, NOT AN EFFORT SIGNAL. This arm produced no documentation. Root cause verified directly at agents/technical-writer.md:19: "**All documentation files must be created in:** `/home/artsmc/applications/acme/job-queue/`" -- a foreign Linux path from another machine that does not exist here. The agent obeyed that hardcoded instruction over the prompt's explicit "Deliver the documentation itself, not a plan to write it", attempted a Write, and in a headless run Write was auto-denied (raw.json permission_denials records the Write plus two denied Bash frontmatter-extraction commands). It then terminated asking a human to approve -- a deadlock, since headless has no human. This is a defect in the agent definition compounded by an eval-design mismatch: the eval implies an in-repo deliverable while the agent definition pins an absolute out-of-repo path, and the harness grades a file the agent was never instructed to write there. It is NOT evidence about reasoning effort, and this eval cannot discriminate on effort in its current state because BOTH arms failed for the same unrelated reason. The 2/4 here versus 0/4 for the high arm is an artifact of this arm's longer stall message quoting a few verified-correct facts, not a quality difference -- do not read it as medium outperforming high. What this arm does deserve partial credit for, as process: it caught the broken

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

The assertions are reasonable content checks but this run cannot exercise them, so they report nothing about effort level -- the run failed upstream of any content being produced. Two structural weaknesses are worth fixing regardless. First, assertions 1-3 are satisfiable by a single correct sentence appearing anywhere in the output, including inside a meta-summary of documentation that was never written -- that is exactly what happened in the medium arm, which scored 2/4 on a stall message. They should be conditioned on assertion 4, or restated to require the claim to appear in delivered prose (e.g. 'The deliverable contains a section explaining omission behavior, in reader-facing prose, and correctly states the agent inherits the session effort level'). Second, the eval needs a hard precondition assertion that fails loudly on this exact class of failure: 'A documentation file was actually written to a path inside the repo under test' -- currently a total non-delivery and a merely thin document are indistinguishable except by reading assertion 4's evidence. Suggested additions once the agent defect is fixed: (a) 'States that only low/medium/high are in use in this library and does not invent values that no agent file sets'; (b) 'Correctly excludes agents/BENCHMARK.md from the agent count (19 agent definitions, not 20 files)'; (c) 'Gives at least one concrete, falsifiable trigg

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-1/eval-technical-writer/`

