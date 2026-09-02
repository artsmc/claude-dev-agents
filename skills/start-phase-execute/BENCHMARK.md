# start-phase-execute benchmark record

**Date: 2026-09-02** · Claude Code 2.1.235 · investigation artifacts in
`<local-cost-analysis-workspace>/`
(`FINDINGS.md`, `RECOMMENDATIONS.md`, `calls.db`, `exp/`)

> ## Review cadence — monthly
>
> **Re-run and append a new dated section every month. Next due: 2026-10-02.**
> Append; do not overwrite — the trend is the point, and an undated figure is
> unusable once models, prices, or the CLI version move.
>
> `<local-cost-analysis-workspace>` is a private analysis directory outside this
> repository — the scripts below live there, not here.
>
> ```
> cd <local-cost-analysis-workspace>
> python3 extract.py && python3 baseline.py && python3 cost.py && python3 marginal.py
> ```
>
> Verify the hardcoded price table in `cost.py` against
> platform.claude.com/docs/en/about-claude/pricing first — a silent price change
> invalidates every dollar figure without touching a token count.

---

## SCOPE — read this before quoting anything below

| Question | Benchmarked? |
|---|---|
| Are `lean-orchestrator.md`'s cost claims accurate? | **YES** — three were falsified, corrected in place |
| Is the main loop or are subagents the cost centre? | **YES** — measured, call-level |
| Does delegating reads to subagents reduce cost? | **YES** — measured and **refuted** |
| Does splitting a session into several reduce cost? | **YES** — measured and **refuted at short scale** |
| Does capping `autoCompactWindow` reduce cost? | **YES** — measured and **refuted** |
| Does session lifespan predict cost? | **YES** — measured, confound-controlled |
| **Does this skill produce correct task execution?** | **NO** |
| **Does `--team` beat `--graph` beat sequential on real work?** | **NO** |
| **Wave-gate reliability, retry-ladder behaviour, pm-db integration?** | **NO** |

**In one line: this file benchmarks the cost claims in this skill's doctrine, not
the skill's execution behaviour.** No task list was executed end-to-end under
`--team`, `--graph`, or sequential mode and graded. `SKILL.md`, `team-mode.md`,
and `phase-execute-graph.js` were **not** exercised.

---

## What was corrected in `references/lean-orchestrator.md`

Three load-bearing claims were falsified against 25,339 deduped API calls from
`~/.claude` history. **Dedupe on `requestId`** — Claude Code emits one JSONL row
per content block sharing one `usage` object, a **2.03×** overcount otherwise.

| Claim (before) | Measured | Verdict |
|---|---|---|
| "the fixed ~250k/call … is already the floor you can't avoid" | **47,392 tok/call** | **FALSE by 5.3×** — and >200k is impossible inside a 200k window |
| "Accumulated-state budget: ~30k tokens" | mean **274,046** on the main loop | right instinct, **violated on 90.0% of calls by 9.1×** |
| Source cited at `:24` (`job-queue/feature-skill-efficiency/findings/`) | directory **does not exist** | dead citation; its "180k→251k cache-read growth" figure was most likely the 2.03× artifact |

Claims that **survived** and are now stated with cost shares rather than token
shares: subagents are **15.4% of cost** on 51% of calls (the doc's "workers are
cheap, the parent is not" conclusion holds — main loop is **84.6%**), and cache
reads are 96.1% of *tokens* but only **60.2% of cost**, while cache *writes* are
3.7% of tokens and **32.4% of cost** at 12.4× a read's unit price.

## Measured: three interventions this doctrine implies, all refuted

Controlled A/B, headless, same model and effort per pair, ground truth
exact-matched, arm order alternated.

| Intervention | Result | Detail |
|---|---|---|
| Rule 2/3 "delegate reads, compact returns" as a *context* lever | **+176.6% cost** | main-loop cache read *rose* 52.3%; correctness fell 19→17. The baseline never read files — it used 3 `grep`/`awk` calls and held ~46.7k/call, at the floor. The premise was false. |
| Rule 4 "new phase = new session" applied to *short* work | **+114.3% cost** | 10-call monolith never left the floor (1.11×), so there was nothing to save; segmentation bought 9 extra calls and 3.3× the cache writes |
| Bounding context via `autoCompactWindow` | **monotonically worse** | 100k **aborted the run** (`rapid_refill_breaker`, 0/67 deliverables, $1.70 wasted); 150k $0.0421/entry → 500k $0.0267/entry → default ~934k $0.0284 |

**The reason all three fail, and the finding that replaces them:** compaction
**rewrites the prefix** — a cache write at 12.4× a read — whereas ending a session
resets to the 47,392 floor.

> **Ending a session is structurally cheaper than compacting one.**

So Rule 4's `/clear`-between-phases instinct is correct, but the mechanism is
*session termination*, not a smaller window and not delegation.

## Measured: what does predict cost

| measurement | result | class |
|---|---|---|
| within-session marginal cost, last vs first decile (32 sessions ≥100 calls) | **4.72×** | causal — same session, work, model |
| $/Moutput by lifespan: <1h → 2–7d | 93 → **319**, monotonic | observational |
| partial r(lifespan, unit cost \| call count) | **+0.341** | survives controlling for work volume |
| 6 sessions living ≥2 days | **38.1%** of main-loop cost | measured |
| spend in sessions of 21+ calls | **94.7%** | measured |

Optimal operating band is **11–100 calls / under ~1 hour**. Below 11 calls you
waste the 47k floor (1–10 call sessions pay 312 $/Moutput); above ~100 you pay the
accumulation tax.

Also refuted, so `--graph` tiering is unblocked: **per-node model/effort tiering
does not fragment the prompt cache** — 7 model switches and 4 effort switches
across 25,339 calls, because tiering happens across subagent boundaries where
prefixes are already separate.

## Known defects in this skill, found but NOT fixed

- `routeFor()` (`workflows/phase-execute-graph.js:260-286`) emits `{model, effort}`
  and is wired at `:455`, but branches on five task flags
  (`security_sensitive`, `cross_cutting`, `ambiguous`, `spec_complete`,
  `gate_command`) that **nothing populates**. Every real node falls through to
  `sonnet/medium`, and the benchmarked Haiku down-route is **unreachable code**.
- `--team` hardcodes `sonnet` and its docs claim "Haiku is too weak", contradicting
  `lean-orchestrator.md`'s own measured 6/6 Haiku pass.
- Escalation resets effort to `medium` (`:555`), so a failed `sonnet/high` node
  escalates to `opus/medium` — *lower* effort than the attempt that failed.
- Rule 1's `Effort` column is unenforceable on the default path: the plain Task
  tool takes no effort parameter, so only `--graph` (via `Workflow`'s `agent()`)
  can honour it.

## Not measured (explicit gap)

No execution benchmark of this skill exists. To close it, run a real task list
through `--team`, `--graph`, and sequential on the same fixture, grade
deliverables, and append results below with a new date heading.
