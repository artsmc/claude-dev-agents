# Graph Orchestration — Mapping Document

**Status:** Phase 1 foundation (FR-2). Authoritative reference for `skills/graph-workflow/`
(Task 6) and the `--graph` execution mode of `start-phase-execute` (Task 10, Phase 2).

**Purpose.** Claude Code's `Workflow` tool (dynamic multi-agent graphs) independently arrived at
most of the same conclusions this harness already reached through `team_mode` and
`lean-orchestrator.md`. This document exists so that work does not re-derive that mapping from
scratch, and so the few things that genuinely cannot be inferred — execution constraints, schemas,
the invocation-style probe result — are recorded once and cited everywhere else.

**Sources:** `FRD.md` §2/§5/§6, `FRS.md` FR-1–FR-5, `TR.md` §1–§2, `GS.md`,
`planning/task-updates/task-2-registry-probe.md`. Read those for the full requirements; this file
is the load-bearing summary those specs point at.

---

## 1. Principle → convention mapping (all 14 principles)

The Workflow tool's design rests on 14 distinct ideas. Six of them are things this harness already
does under a different name — reuse the existing convention, do not build a parallel mechanism.
The remaining eight are genuinely new to the harness and are marked as such.

| # | Principle | Existing harness convention | What materially changes |
|---|---|---|---|
| 1/2 | The DAG itself (real data-dependency edges, not organizational grouping) | **PM-DB already stores it**: `tasks.wave`, `task_dependencies`, `get_dependency_graph()` | Substrate only — the same DAG becomes executable via `pipeline()`/`parallel()` edges instead of `team_mode`'s wave-by-wave polling loop. |
| 3 | Node contracts (schema per node, bounded input, one job) | Rule 2 "scoped snapshots" + Rule 3 compact-report output contract | The contract becomes a JSON schema enforced at the tool-call layer (`TASK_RESULT`, §3 below), not a prose convention a worker may or may not honour. |
| 4 | Edges are plain code, never agents — flatten/dedupe/filter (`flatMap`, `Set`) is deterministic and free; never spawn an agent to do plumbing | new — team mode has no equivalent concept of a "free edge" | Plumbing between nodes is written directly in the script body; no subagent is ever invoked to combine, dedupe, or filter results. |
| 5 | Fan-out (independent work runs concurrently) | team mode's per-wave spawn | Fan-out is scheduled per-dependency via `pipeline()`, not per-wave; concurrency is capped at `min(16, cores-2)` (TR §1), not "however many tasks are in the wave." |
| 6 | Fan-in barrier (sync only when genuinely needed) | Rule 6 "Wave Gate" | The gate becomes structural — a script literally cannot finish while an awaited promise is unresolved — rather than a discipline the orchestrator has to remember to apply (this is what SC4 makes a guarantee instead of a habit). |
| 7 | `pipeline()` is the default topology; reach for a `parallel()` barrier only when stage N genuinely needs ALL of stage N-1 together (cross-set dedupe, early-exit on a total count, "compare against the other findings") | new — team mode's wave barrier is unconditional, this makes it conditional | Default topology flips from "barrier every wave" to "stream past your own satisfied dependencies"; `parallel()` becomes the exception, reserved for genuine whole-set needs. |
| 8/13 | Topology selection is a judgment call per task shape, and topologies compose freely: diamond (fan-out→reduce→synthesize), pipeline (default), loop-until-dry (unknown-size discovery), router (conditional edge), judge panel, adversarial verify — pick and combine by what the work needs, not by habit | new | Topology becomes an explicit per-task-shape choice instead of the single fixed wave shape team mode always uses. See §4 below for the selection guide. |
| 9 | Verify before reporting findings: independent skeptics/lenses try to REFUTE a claim; it survives only on majority non-refutation; default to "refuted" under uncertainty | new — closest existing analogue is code review, but nothing structural enforces it today | Findings pass through a refute-by-default verifier fan-out (`VERDICT` schema, §3 below) before reaching a report; this is Phase 3's contribution to `security-quality-assess` / `architecture-quality-assess` / `spec-review` (FR-14, FR-15). |
| 10 | Isolation (worktree only for concurrent writers) | tmux + git-worktree-per-unit in `fleet-dispatch-and-watch` | Isolation becomes a per-node flag (`isolation: 'worktree'`) applied only when nodes write concurrently, not a standing process-level setup — it costs ~200–500ms + disk per agent, so it is a seatbelt, not a default tax. |
| 11 | Unknown-size discovery converges by deduping against **everything seen**, not just confirmed results — otherwise judge-rejected findings resurface every round and the loop never goes dry; a hard round cap backstops convergence | new | `code-duplication`'s loop-until-dry (FR-16) dedupes against the full seen-set, including judge-rejected findings, plus a hard cap on rounds — without this, deduping against "confirmed only" makes the loop pay to rediscover the same dead ends forever. |
| 12 | Model tiering (route by task profile) | Rule 1 worker routing table (haiku/sonnet/opus) | Tiering becomes a per-node `model`/`effort` option, and the haiku-retry → sonnet-escalation ladder becomes an explicit graph edge — reusing Rule 1's benchmarked table verbatim (6/6 pass, zero escalations), never a second table. |
| 14 | No silent caps: any bounded coverage (top-N, sampling, no-retry) must be logged/disclosed — silent truncation reads as "covered everything" when it did not | new | Every Phase 3 workflow logs whatever it dropped (FR-17); a summary that omits a bounded limit reads as complete coverage when it was not, and the same rule applies to partial-success reporting on failed nodes. |

**All 14 accounted for:** 1/2, 3, 4, 5, 6, 7, 8/13, 9, 10, 11, 12, 14 — twelve table rows, fourteen
distinct principle numbers, none skipped.

---

## 2. Hard constraints on workflow scripts (TR §1 — authoritative, reproduced verbatim)

These are properties of the `Workflow` tool's runtime, not preferences. Several rule out
otherwise-obvious designs, so read this before writing any script.

| Constraint | Consequence for this feature |
|---|---|
| **No filesystem or Node API access** in the script body | **A shared importable schema module is impossible.** Schemas are inlined per script (§3 below). PM-DB writes must happen inside nodes or after the run (FRS FR-12). |
| Plain **JavaScript**, not TypeScript | No type annotations, interfaces, or generics — they fail to parse. |
| `Date.now()`, `Math.random()`, argless `new Date()` **throw** | Would break resume. Pass timestamps via `args`; stamp results after the run; vary agents by index, not randomness. |
| Script body runs in an async context | `await` directly at top level. |
| Concurrency capped at `min(16, cores-2)` | Excess queues and still completes; a 40-task list runs ~10-at-a-time, not 40. |
| Session guideline: **≤15 agents** per workflow | Large task lists must chunk or deliberately exceed it. |
| Max 4096 items per `parallel()`/`pipeline()` call | Not a practical limit here. |
| Workflows are **opt-in** | Triggered by a skill instructing `Workflow` (FRS FR-4/FR-6/FR-14–16) or the cue (FR-3). |
| `meta` must be a **pure literal** | No variables, calls, spreads, or interpolation in `meta`. `phases[]` titles must match `phase()` calls exactly. |
| A thunk that throws resolves to `null`; it does not reject the batch | **Every result set must be `.filter(Boolean)`-ed** before use. This is the isolation mechanism (§10). |
| `agent()` returns `null` if the user skips it or it dies after retries | Same filtering requirement. |

**Resume:** each invocation persists its script and returns a `runId`; relaunch with
`{scriptPath, resumeFromRunId}` replays the unchanged prefix from cache. Before diagnosing an
empty result, read `<transcriptDir>/journal.jsonl` — it records each agent's actual return value.

---

## 3. Canonical schemas (TR §2 — inline these; they cannot be imported)

Because workflow scripts have no filesystem or module access, an importable shared schema file is
impossible. **Every consuming script must copy-paste its own inline copy** of whichever of these
three it needs. The blocks below are exact and ready to paste as-is.

### `TASK_RESULT` — Phase 2 node contract (formalizes Rule 3's compact report)

```js
const TASK_RESULT = {
  type: 'object', additionalProperties: false,
  properties: {
    task_key:              { type: 'string' },
    status:                { type: 'string', enum: ['completed', 'failed', 'blocked', 'skipped'] },
    artifact_paths:        { type: 'array', items: { type: 'string' } },
    verification_evidence: { type: 'string' },
    notes:                 { type: 'string' },
  },
  required: ['task_key', 'status', 'artifact_paths', 'verification_evidence'],
};
```

`status` values match `tasks.status` in PM-DB (`CHECK` constraint:
`pending`/`in-progress`/`completed`/`blocked`/`skipped`) minus the non-terminal ones — so results
map straight to `update_task_status()` with no translation. `artifact_paths` carries **paths, never
contents** (Rule 2 anti-pattern: no diffs or logs across the edge).

### `FINDING` — Phase 3 discovery contract

```js
const FINDING = {
  type: 'object', additionalProperties: false,
  properties: {
    id:       { type: 'string' },
    file:     { type: 'string' },
    line:     { type: 'integer' },
    severity: { type: 'string', enum: ['critical', 'high', 'medium', 'low'] },
    category: { type: 'string' },
    summary:  { type: 'string' },
    evidence: { type: 'string' },
  },
  required: ['id', 'file', 'severity', 'summary', 'evidence'],
};
```

### `VERDICT` — verifier contract

```js
const VERDICT = {
  type: 'object', additionalProperties: false,
  properties: {
    refuted:    { type: 'boolean' },
    lens:       { type: 'string', enum: ['correctness', 'security', 'reproduces'] },
    confidence: { type: 'string', enum: ['high', 'medium', 'low'] },
    reasoning:  { type: 'string' },
  },
  required: ['refuted', 'lens', 'reasoning'],
};
```

Verifiers are prompted to **refute** and to default to `refuted: true` under uncertainty; a finding
survives on majority non-refutation.

---

## 4. Topology selection guide

Pick the topology by the shape of the work, not by habit. `pipeline()` is the default; the others
are reached for deliberately when the work's shape demands them.

- **Pipeline (default).** A chain of stages where each node starts as soon as its own upstream
  dependencies resolve. Use this for anything that looks like a dependency chain — most of Phase 2
  execution (FR-8) is this shape. Reach for a `parallel()` barrier *within* a pipeline stage only
  when that stage genuinely needs the whole prior set together (cross-set dedupe, an early-exit on
  a total count, a prompt that compares one finding against "the others").

- **Diamond (fan-out → reduce → synthesize).** Independent nodes run concurrently on disjoint
  slices of the same problem (fan out), their results are combined deterministically in plain code
  (reduce — `flatMap`/`Set`, never an agent), then one node produces the final narrative
  (synthesize). Use this when the work is naturally "N independent lenses on the same target," e.g.
  one node per file or per security dimension in `security-quality-assess` (FR-14).

- **Loop-until-dry (unknown-size discovery).** The count of things to find is not known up front.
  Keep spawning finder nodes in rounds, deduping each round's output against **everything seen so
  far** (not just confirmed results — see principle 11 above), until K consecutive rounds surface
  nothing new. Backstop with a hard round cap so the loop always terminates. Use this for
  `code-duplication`'s sweep (FR-16) and any "keep looking until there's nothing left" task.

- **Router (conditional edge).** The next node to run depends on a prior node's output — a
  classification, a pass/fail gate, a severity threshold. Use this when the graph's shape is not
  fixed in advance but decided by data partway through the run (e.g. only escalate to a
  cross-cutting-design reviewer if a node flags ambiguity).

*Two related shapes appear in Phase 3 and are worth knowing but are not part of this table's core
four:* a **judge panel** (N independent critiques scored by parallel judges, synthesized from the
winner — `spec-review`, FR-15) and **adversarial verify** (perspective-diverse skeptics trying to
refute a finding — FR-14). Both are diamond-shaped variants with a verification stage bolted on;
they are called out separately because "verify before reporting" (principle 9) is a recurring
requirement, not just a topology.

---

## 5. When NOT to use a workflow

A workflow's coordination cost is not zero-cost in absolute terms — script authorship, node
contracts, and the mental overhead of choosing a topology all cost something. Reach for one only
when that cost is smaller than the coordination it replaces.

- **Single-file changes.** One file, one job, no independent sub-units to fan out — there is
  nothing here for a graph to parallelize.
- **Conversational turns.** Clarifying questions, quick lookups, anything answered in the current
  turn without spawning work — a workflow adds latency and structure a single response doesn't need.
- **Anything where coordination overhead would exceed the work itself.** If authoring the node
  contracts and topology would take longer than just doing the two or three things directly, do the
  two or three things directly.

This is additive, not a replacement: `--team` stays untouched and stays the default (FRD §5).
`--graph` is opt-in, triggered only by an explicit skill instruction (FR-4) or the breadth cue
(FR-3) — auto-detection never selects it.

---

## 6. Registry-probe outcome (settled — do not re-probe)

**`Workflow({name: '...'})` does not resolve for scripts placed in `~/.claude/workflows/`.** Only a
small built-in/pre-registered set of workflow names resolves this way. This was confirmed
empirically: `Workflow({name: 'hello'})` against a valid script in `workflows/hello.js` (linked to
`~/.claude/workflows/hello.js` by `install.sh`) returned
`Workflow "hello" not found. Available: deep-research, code-review` — i.e. user-level
`~/.claude/workflows/` does **not** participate in the named-workflow registry.

**The supported invocation style for repo-authored workflows is `scriptPath`:**

```js
Workflow({ scriptPath: '~/.claude/workflows/<file>.js' })
```

This was confirmed working: `Workflow({scriptPath: '~/.claude/workflows/hello.js'})` ran
successfully and returned `{"greeting":"hello from workflows/"}`.

**Consequence for G5.** The goal of shared, version-controlled graphs (G5) still holds — the file
still travels via git and the `install.sh` symlink, exactly as `agents/` and `skills/` do. Only the
call syntax differs from what was hoped for: every invocation of a repo-authored workflow must use
`scriptPath`, never `name`. `skills/graph-workflow/` (Task 6) and the `--graph` script (Task 10)
must both use `scriptPath` and must not attempt name-based lookup for user workflows.

Source of this finding: `planning/task-updates/task-2-registry-probe.md`.
