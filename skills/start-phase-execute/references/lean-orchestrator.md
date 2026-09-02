# Lean Orchestrator Protocol (--team mode)

Canonical cost-discipline protocol for team execution. Read before spawning any team agent.
The spawn-prompt mechanics (claim → gates → commit loop) live in `team-mode-examples.md`;
**this protocol governs what context flows into and out of every spawn.**

## Why this exists (30-day mined evidence, 2026-06-09 → 07-09)

The lesson from the mining is NOT "avoid fan-out." It is "fan out with a lean parent":

- Subagents were only **14.9% of total corpus cost**. Workers are cheap.
- The waste is the **orchestrator main loop**: it re-reads its ever-growing accumulated
  context on every API call, 50–100+ calls per user turn. In the worst session
  (07-07/08 max, 56 turns, 5,356 API calls, 145.7M proxy units = **7.3% of the entire
  month**), the main loop alone was **71% of cost** — not the 70 subagents it spawned.
- Fan-out sessions cost **3.4× per turn at identical effort** (xhigh fan-out 2.92M vs
  flat 0.86M proxy/turn) — driven by loop length (96.7–195 calls/turn vs 19–36 flat)
  and context carriage, not by the children.
- 96.1% of all tokens are cache reads — but only **60.2% of cost**, because a
  cache read is priced at 0.1× base input. Cache *writes* are 3.7% of tokens and
  **32.4% of cost** at 12.4× a read's unit price. Every token of accumulated
  parent state is re-billed on every call.

Cost/turn = (calls/turn) × (context/call). Team mode necessarily raises calls/turn;
this protocol attacks the other factor so the product stays sane.

> **Correction, 2026-09-02 (measured).** Earlier revisions of this section cited
> "cache-read per call grew 180k→251k (+40%)" and "95.5% of all 4.75B tokens" from
> `~/.claude/job-queue/feature-skill-efficiency/findings/`. **That directory does
> not exist**, and the growth figure was most likely an artifact: Claude Code
> writes one JSONL row per content block, all sharing a single `usage` object, so
> aggregating rows double-counts by **2.02×**. Re-derived from 24,800 calls
> deduped on `requestId` (`<local-cost-analysis-workspace>/`):
> main-loop context averages **321,175/call**, and the main loop is **84.6% of
> cost** against subagents' 15.4% — which does confirm the original
> "lean parent, cheap workers" conclusion.

---

## Rule 1 — Worker routing table

| Task profile | Model | Effort | Examples |
|---|---|---|---|
| Down-route: fully specified + self-contained + executable gate | haiku | medium | single-file utilities/scripts from a crisp spec, boilerplate with a runnable acceptance test, format conversions |
| **Default: implementation / mechanical** | **sonnet** | **medium** | CRUD endpoints, components from spec, tests, refactors with a known pattern, config, migrations, docs |
| Ambiguous requirements (spec leaves real design choices) | sonnet | high | "design the retry strategy", unclear API shape |
| Cross-cutting design (defines contracts ≥2 other tasks consume, touches 3+ modules) | opus | medium–high | shared type layer, event schema, auth middleware others build on |
| Security-sensitive (authn/authz, crypto, secrets, payment, input-validation surfaces) | opus | high | + require the worker to state its threat assumptions in its report |

- Escalate **per-task, on these criteria only** — never blanket-escalate a whole wave
  because the feature "feels big."
- Evidence for the default: controlled effort A/B on bounded tasks scored **medium 9.50/10
  vs xhigh 9.78/10 at +11% tokens** (and +27% wall time) — the dial buys ~0.3 points.
  Body A/B showed lean scoped context *helps*: mastra-dev −45% tokens with quality
  8.5→9.5; document-hub-initialize −15% tokens, tied 10/10. Same-session medium vs high
  phases produced 1,339 vs 1,098 output tokens/call. Scoping beats cranking the dial.
- **Haiku down-routing (measured 2026-07-09, third fixture arm):** Haiku workers went
  **6/6 PASS with zero retries and zero escalations**, quality 9.28 vs Sonnet-workers 9.49
  and naive-Fable 9.78 — the leanest parent (296k) and cheapest arm price-weighted (88.5%
  of tokens on the cheapest tier). Down-route ONLY when all three hold: the spec is complete
  (no design choices left), the task is self-contained (no cross-task contracts), and a
  runnable gate verifies it — the Wave Gate + retry ladder (haiku retry → sonnet escalation)
  makes haiku-first safe because failures escalate automatically at bounded cost. Expect
  ~0.2–0.5 more edge-case spec slippage and craft dings (hand-rolled CLI parsing, fragile
  error dispatch); when exact spec fidelity or code craft matters, stay on Sonnet.
- Haiku is also right for non-execution roles: monitor/watchdog agents, mechanical
  extraction/reformatting, read-only status summarization. It is **wrong for the trigger-eval
  router** (measured: 88% agreement vs Sonnet with false triggers exactly on near-miss
  boundaries — e.g. GitHub-vs-GitLab) and for judges, orchestrators, and anything ambiguous.

## Rule 2 — Scoped snapshot (every worker spawn prompt)

Workers don't inherit conversation history — that is a feature. Hand each exactly this:

```
GOAL: <one sentence: what "done" looks like>
TASK: <task id + subject, from task-list.md>
INPUTS (paths, NOT contents):
  - Spec: {path}#{section}
  - Files to modify: {paths, from system-changes.md}
  - Patterns to follow: {path to exemplar file / memory-bank/systemPatterns.md}
CONSTRAINTS: <project rules, do-not-touch files, interface it must conform to>
ACCEPTANCE: <checkable criteria + exact gate commands (lint/build/test)>
OUTPUT CONTRACT: <the compact-return format from Rule 3 + where full artifacts go>
```

- **Paths, not payloads.** The worker reads files itself with fresh context. A pasted
  blob is billed in the parent's output AND rides in the worker's cache on every one
  of its calls.
- **Unavoidable large handoff** (log excerpt, mined dataset, generated spec that exists
  nowhere on disk): `mcp__headroom__headroom_compress` it, pass the hash + a one-line
  summary; the worker expands with `mcp__headroom__headroom_retrieve`.
- Never paste the parent's conversation history, prior worker reports, or "context so far."

## Rule 3 — Compact-return contract

Workers end their run by writing full detail to FILES, then replying with only:

```
STATUS: completed | failed | blocked
ARTIFACTS: <paths created/modified>
VERIFIED: <evidence: gate results, test counts, commit hash>
NOTES: <=2 sentences (blockers, decisions the parent must know)
```

Full detail — diffs, gate output, reasoning, alternatives considered — goes to
`{planning_folder}/task-updates/task-{n}-{slug}.md`, never into the reply.
Why: every token a worker returns becomes parent accumulated state, re-read on every
parent call for the rest of the session (30–100+ calls/turn on real work). A 5k-token
worker essay costs its size × the parent's remaining call count.

## Rule 4 — Parent hygiene

- **Accumulated-state budget: ~30k tokens.** The parent's variable context (task table,
  wave status, compact returns) stays under ~30k — don't stack conversation fat on top
  of the fixed per-call floor.
  > **Correction, 2026-09-02 (measured).** This rule previously claimed "the fixed
  > ~250k/call (system, skills, MCP schemas) is already the floor you can't avoid."
  > The measured floor is **47,392 tokens/call** — false by 5.3×, and a 250k floor
  > is structurally impossible inside a 200k window. 74% of the real floor is base
  > system prompt plus built-in tool schemas (Anthropic-controlled); skills and the
  > agent roster are ~37%, the only user-reducible part. Separately, MCP tool
  > *deferral* is already saving **51,922 tokens/call** — never raise
  > `ENABLE_TOOL_SEARCH` or route MCP-heavy subagents to a model that disables it.
  >
  > The 30k budget itself is the right instinct but is **violated on 90.0% of
  > main-loop calls, by a mean factor of 9.1×** (mean accumulated state: 274,046).
  > Discipline alone has demonstrably failed to hold it, so treat the real control
  > as **session lifespan**: sessions living 2–7 days pay **3.4×** per unit of work
  > delivered versus sessions under an hour, and that holds after controlling for
  > call count (partial r = +0.341). End the session; don't just resolve to be tidy.
- **Parallel dispatch in one turn:** all Task spawns for a wave in a single message.
  N sequential spawn turns ≈ N× the parent-loop overhead for zero extra parallelism.
- **Never re-read worker artifacts you don't need.** Trust STATUS/VERIFIED + pm-db.
  Open a task-update file only when a gate failed or the next wave consumes its contract.
- **Wave checkpoints:** after each wave, persist state OUTSIDE the window — tick
  task-list.md checkboxes, fire `on-task-run-complete.py` / pm-db hooks. The session can
  then `/clear` (61 uses last month — good habit) or die, and Phase 1.3 resume detection
  rebuilds from disk instead of from a 5,000-call transcript.
- **End the orchestrator at closeout.** The 7.3%-of-month session happened because one
  max session chained spec-plan → review ×4 → phase-plan ×3 → execute-team ×4. New
  phase = new session.

## Rule 5 — Failure handling

- Retry = **fresh worker + the SAME scoped snapshot + the specific failure evidence**
  (failing gate output, error signature, path to the failed attempt's task-update file).
  Never the parent's history, never "here's everything that happened so far."
- 1st retry: same routing (sonnet/medium). 2nd failure: escalate one step on the Rule 1
  table (sonnet/high or opus), still scoped. 3rd failure: stop and surface to Mark with
  the evidence trail.
- Worker context is disposable — don't resurrect or message a failed worker to "continue";
  its accumulated confusion is the thing you're paying to discard.

## Rule 6 — The Wave Gate (a wave is NOT done until proven done)

Lean dispatch makes it *cheap* to abandon workers — so this rule is hard: **the parent
never ends its turn or session while a wave is in flight.** A wave completes only when:

1. Every worker's compact return is collected (or its failure/timeout is recorded), AND
2. The wave's verification gate actually ran (quality-gate script, test suite, VERIFY
   command) with its output in hand, AND
3. Failures re-entered the Rule 5 retry loop or were surfaced.

If workers run as background processes (headless `claude -p`, tmux, remote), the parent
must actively wait: have each worker write a `DONE` marker + `RESULT.md` on exit, poll
markers in a bounded loop (e.g., every 30–60s with a hard per-wave timeout), and treat
timeout as failure with evidence. "Dispatched + checkpointed" is a *crash-recovery* state,
not a completion state — checkpoints exist so a crashed parent can resume, never so a
live parent can leave early. (Evidence: the first lean-fanout benchmark run scored 1/6 on
quality purely because the orchestrator ended with workers in flight and the gate never
ran — the code that existed was fine. Tokens −57% mean nothing if deliverables drop.)

## Graph Mode (`--graph`) — where these rules become structural instead of disciplinary

`--graph` (`workflows/phase-execute-graph.js`, invoked per `team-mode.md`'s "Graph Mode (--graph)"
section) is a second execution mode alongside `--team`, never a replacement for it — Rules 1–5
above still apply in full under `--graph` (see the second point below). What changes is *how* two
of these rules are enforced. Full principle-to-convention mapping: `docs/graph-orchestration.md`
§1, rows for principle 3 (node contracts) and principle 6 (fan-in barrier).

**1. Rule 6 (the Wave Gate) and Rule 3 (compact-return contract) become structural, not
disciplinary.** Under `--team`, a wave is "done" only if the orchestrator *remembers* to poll
`TaskList` until every agent reports, and *remembers* to run the verification gate before moving
on — Rule 6 above exists precisely because that discipline has failed before (the same 1/6-quality
benchmark failure cited just above: the orchestrator ended with workers in flight and the gate
never ran). Under `--graph`, `await pipeline(...)` cannot resolve while any node's `agent()` call
is still pending — every promise the script creates is awaited inside the stage function that owns
it, so there is no fire-and-forget path and no orchestrator "remembering" step to fail (see the
script's own comment, "Why the run cannot end with nodes in flight," at the `pipeline()` call). The
closing gate then runs *unconditionally* after that await settles, and if it produces no verdict it
defaults to `refuted: true` rather than a pass — the script's own comment on that default explicitly
names this same failure mode ("this is precisely the failure that scored a prior benchmark run
1/6"). Likewise, Rule 3's compact-return contract is no longer prose a worker may or may not honor:
every `agent()` call in the script passes `schema: TASK_RESULT`, so the shape of a worker's return
is enforced at the tool-call layer, not merely requested in a prompt.

**2. `--graph` attacks `calls/turn`, the one factor this document's own cost model says discipline
cannot reach.** The opening section above states it plainly: "Cost/turn = (calls/turn) ×
(context/call). Team mode necessarily raises calls/turn; this protocol attacks the other factor."
That "necessarily" holds because team mode's parent *is* the scheduler — it is the one polling
`TaskList`, one turn per poll, for as long as a wave is in flight, and no amount of Rule 1–5
discipline removes that polling loop. Under `--graph`, coordination is `await` inside a script, not
a polled conversation: the parent hands the whole graph to `Workflow(...)` in one call and is no
longer the scheduler for that wave, so those polling turns simply do not happen (`team-mode.md`'s
Graph Mode section: "graph mode never creates a team and never polls `TaskList`"). Be precise about
what this does and does not mean: it does **not** mean `--graph` is free, and it does **not** mean
Rules 1, 2, 4, and 5 stop applying — model routing, scoped snapshots, parent hygiene, and the
retry/escalation ladder are all still relevant, and `phase-execute-graph.js` implements them as
explicit graph edges (a `routeFor()` function reusing Rule 1's table verbatim, Rule 2's "paths, not
payloads" prompts, an explicit haiku-to-sonnet escalation edge for Rule 5) rather than discarding
them. What moves is one specific factor in the cost equation above: `calls/turn` for wave-gate
polling goes from "mitigated by discipline" to "structurally absent," while `context/call` — the
factor Rules 1, 2, and 4 exist to control — is unaffected and still needs them. This is a
structural claim about the shipped mechanism (verified by reading the script and confirmed live via
a `plan_only:true` invocation against a real DAG), not yet a cost measurement — an A/B benchmark of
`--graph` against the numbers above is separate, in-flight work and is not represented here.

## Anti-pattern checklist (each one observed in the corpus)

- ❌ Pasting file contents or prior worker output into spawn prompts
- ❌ Workers replying with full diffs/logs instead of paths
- ❌ Parent re-reading every artifact "to verify" when VERIFIED evidence + gates already ran
- ❌ Spawning wave agents one turn at a time
- ❌ Continuing into the next phase in the same orchestrator session
- ❌ Blanket opus/xhigh workers "because the feature is important"
- ❌ Ending the turn/session with workers in flight ("they'll notify me") — see Rule 6
