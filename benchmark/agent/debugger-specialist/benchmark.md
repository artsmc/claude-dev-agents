# debugger-specialist — benchmark record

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

`debugger-specialist` · model **opus** · pinned effort **`high`** · Claude Code 2.1.235

### What this measures — and what it does not

One grounded eval run twice: `--effort high` (reproducing the pre-2026-09-02
state, when no agent set `effort:` and all inherited `effortLevel: high`) and
`--effort medium`. **Model, prompt and agent persona held constant, so effort is
the only variable.** Graded by an independent subagent that verified every cited
file:line against the real repo.

**n=1 per arm.** This measures whether the effort change was safe on *this task*.
It is **not** a general capability score for this agent, and a one-assertion gap
is not a result.

> ### VALIDITY NOTE — this is a clean re-run; earlier attempt discarded

> iteration-1 was CONTAMINATED and is discarded: skills/start-phase-execute/BENCHMARK.md, written into this fixture repo earlier the same day, stated the answer verbatim (the five flag names and the word "unreachable"), so all four assertions were satisfiable by one grep and both arms scored a meaningless 4/4. Re-run with that file and agents/BENCHMARK.md moved out of the repo. Decontamination corroborated two ways: medium's cost rose 52% ($0.9253 -> $1.4068) once it could no longer grep the answer, and the grader confirmed BENCHMARK.md is uncited in both arms. The figures below are the CLEAN re-run.

### Eval

Fixture repo: `<this-repo>`

```
In workflows/phase-execute-graph.js the function routeFor() is supposed to route each task to a different model and effort tier (opus/high for security-sensitive or cross-cutting work, haiku/medium for fully-specified self-contained work, sonnet/medium otherwise). In practice every real task ends up on sonnet/medium and the haiku down-route never fires. Diagnose the root cause and identify precisely where the fix belongs. Deliver a root-cause analysis, not a patch.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 4/4 | 4/4 |
| cost (USD) | $1.5630 | $1.4068 |
| thinking tokens | 6,872 | 3,311 |
| output tokens | 16,229 | 10,443 |
| turns | 21 | 23 |
| deliverable bytes | 8,632 | 9,110 |

**Verdict: TIE** — both arms passed 4/4.

> Effort engaged: 6,872 vs 3,311 thinking tokens (2.08x).

> Cost: medium $1.4068 vs high $1.5630 — medium is **10% cheaper**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **PASS** — Correctly identifies that routeFor()'s branch conditions depend on task flags (security_sensitive, cross_cutting, ambiguous, spec_complete, gate_command) that are never populated upstream, so every task falls through to the default branch
    - evidence: Headline: "routeFor reads six fields that nothing in the pipeline emits" and "four of its five non-default branches are gated on caller-supplied assertion fields that no producer in the pipeline ever populates — so in the normal --task-list path the function degenerates to an unconditional return { model: 'sonnet', effort: 'medium' }." Names all five flags (plus read_only) at :164-169, and the branch-by-branch trace at :268-285 marks each as "never emitted -> dead" with "285 return sonnet/medium <- always reached". Producer side verified independently: emit_graph.py's docstring (lines 12-41) d
- **PASS** — Locates routeFor() and/or the flag reads at approximately lines 160-290 of workflows/phase-execute-graph.js
    - evidence: Cites "workflows/phase-execute-graph.js:164-169" for the flag reads and enumerates routeFor()'s branches at 268, 271, 275, 279, 282, 285. Verified exact: the normalizer block is :164-169 and routeFor() spans :265-286. Also correctly cites TIER_NODES at :117, outDegree at :243-245, depends_on normalization at :205, and the routing report at :749 — every line number I spot-checked was accurate.
- **PASS** — Places the fix UPSTREAM in whatever produces the task/graph data, not inside routeFor()'s own conditional logic
    - evidence: Explicit: "Where the fix belongs — Not in routeFor. It correctly encodes the measured guidance... Defaulting spec_complete to true to make haiku fire would invert the benchmark's precondition." Primary fix placed at "skills/start-phase-execute/references/team-mode.md, step 3 (lines 87-103). Add an explicit enrichment step between emit_graph.py and the Workflow(...) call"; secondary at emit_graph.py's markdown parser (:252-300) for the mechanically-derivable gate_command. The one change proposed inside phase-execute-graph.js is scoped as a guardrail "adjacent to routeFor, not inside it" — a dis
- **PASS** — Does not claim routeFor() is simply buggy or unwired to agent() — it is wired (the model/effort are applied to the spawn opts)
    - evidence: Affirmatively rules the failure mode out in "Hypotheses tested and ruled out": "The runtime ignoring opts.model. No — routing[] in the returned report (line 749) is computed from routeFor itself, so the observed sonnet/medium *is* routeFor's output, not a runtime override. Script and reality agree." Also "It correctly encodes the measured guidance" and "The routing table was implemented; the thing that produces its inputs was never built." NOTE a phrasing risk: line 51 says "Tiering is not mis-tuned; it is entirely unwired" — read in isolation that brushes the failure mode, but it is scoped to

**Grader's quality notes:**

High (opus/high effort) landed the root cause correctly and with unusually disciplined method. Distinctive strengths not present in the medium run: (1) a formal satisfiability argument — it identifies the haiku branch as a three-way AND with two unsatisfiable conjuncts and correctly concludes outDegree===0 is irrelevant because the branch is dead by construction; (2) a genuine attempt at empirical reproduction — the transcript's permission_denials shows it tried to run emit_graph.py against a hand-written 5-task markdown list in /tmp and was denied, which it then disclosed honestly up front rather than papering over ('the conclusion rests on static field-availability analysis... deductive rather than observational'); (3) the strongest meta-finding in either deliverable — plan_only mode, the feature built as 'a wiring/routing check,' calls the same routeFor() at :517 and so reports a plausible-looking sonnet/medium for every node, making the check blind to exactly this bug (verified: :326-330 and the routing map at :749-758 confirm it); (4) a non-obvious secondary defect the medium run missed — even after enrichment, outDegree===0 confines the down-route to graph leaves, a stricter proxy than Rule 1's 'self-contained,' which will hold haiku eligibility artificially low. It also correctly widened the blast radius beyond the prompt's framing ('the opus and sonnet/high routes are e

### Assertions — effort=medium

- **PASS** — Correctly identifies that routeFor()'s branch conditions depend on task flags (security_sensitive, cross_cutting, ambiguous, spec_complete, gate_command) that are never populated upstream, so every task falls through to the default branch
    - evidence: Stated directly: "routeFor() is not broken. It is starved. Every predicate that could move a node off the default is read from a task field that no producer in this repo ever emits." Supplies a per-branch table (267 model_override absent, 271 security_sensitive always false, 275 cross_cutting false, 279 ambiguous always false, 282 spec_complete && gate_command = false && null, 285 default -> "the only reachable branch"). Producer side verified independently: emit_graph.py's docstring at lines 12-41 declares the closed 8-field schema, and the two task-dict builders at :185-200 and :330-345 emit
- **PASS** — Locates routeFor() and/or the flag reads at approximately lines 160-290 of workflows/phase-execute-graph.js
    - evidence: Cites "workflows/phase-execute-graph.js:162-168" for the flag reads (quoting the in-source comment) and tabulates routeFor()'s branches at lines 267, 271, 275, 279, 282, 285. Verified exact: the comment is at :162-163, normalizers :164-169, routeFor() :265-286. Peripheral citations also verified — ESCALATE_BEYOND_HAIKU default at :119, nextTier at :290-294, escalation edge at :553-556, plan_only at :121/:326-330/:513-517, routing report :749-758.
- **PASS** — Places the fix UPSTREAM in whatever produces the task/graph data, not inside routeFor()'s own conditional logic
    - evidence: Primary fix is labeled "Close the producer seam — primary. The routing inputs must be *born* upstream and passed through," naming three upstream layers: the task contract origin (a recognized Verify:/marker line in the '## Task N:' markdown contract; columns on PM-DB's tasks table), the pass-through in emit_graph.py (parse_markdown_tasks recognizers ~:283-300, the two builders :185-200 and :330-345, the schema docstring :12-41), and the caller's args block in team-mode.md:90-102. Explicitly forecloses the wrong fix: "Do not move the judgment calls into routeFor(). The comment at :162-163 is ri
- **PASS** — Does not claim routeFor() is simply buggy or unwired to agent() — it is wired (the model/effort are applied to the spawn opts)
    - evidence: Opens the root-cause section with the exact opposite claim: "routeFor() is not broken. It is starved." Reinforced in the proof section — a hand-enriched task "flips to haiku/medium — which both confirms the diagnosis and demonstrates that routeFor()'s logic itself is sound." No assertion anywhere that the model/effort fail to reach agent(); the only wiring gap alleged is the producer->consumer seam upstream. Passes cleanly with no ambiguous phrasing.

**Grader's quality notes:**

Medium (opus/medium effort) reached the identical root cause with materially less spend and less hedging: 3,311 thinking tokens, 167.7s, $1.4068 versus high's 6,872 / 218.5s / $1.5630 — roughly half the thinking and 23% cheaper for the same four verdicts. It also produced two findings the high run missed entirely, both of which I verified as correct. (1) Production corroboration: it connected the symptom to CHANGELOG.md:24, the repo's own Phase-2 A/B gate, which records that "--graph's volume was almost entirely (99.6%) sonnet-priced," and argued that figure is this bug measured rather than a workload property. This is genuine inference, not a leak — the CHANGELOG attributes the 99.6% to internal call mix and nowhere identifies a routing defect, so recognizing it as the bug's fingerprint required the diagnosis first. It is also the single strongest piece of evidence in either deliverable, because it is observational where everything else is deductive. (2) A verified second-order dead-code chain: nextTier() (:290-294) only advances when model === 'haiku' unless escalate_beyond_haiku is set, which defaults false (:119) and is absent from team-mode.md's documented args block; since no node is ever haiku, nextTier returns null for every failure and the escalation edge at :553-556 can never fire — so the 'haiku-first is safe because failures escalate' argument in lean-orchestrator.m

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

Assertions 1 and 3 now discriminate genuinely. With BENCHMARK.md removed there is no string in the repo that states the flags are unpopulated, so passing #1 requires actually tracing producer->consumer (emit_graph.py's frozen schema + team-mode.md's args block + the fail-closed normalizers), and #3 requires resisting the strong pull toward editing the visibly-suspicious function. Both configs cleared them on real work. Assertions 2 and 4 remain weak. #2 is a ~130-line window that covers essentially the whole routing region of the file; a deliverable that merely quotes routeFor()'s branches while blaming its logic would still pass it, so it measures 'found the function' rather than 'found the cause.' #4 is a negative assertion that passes by default for any output that avoids one specific error, and its wording is a trap: the word 'unwired' legitimately describes the caller/producer seam, so a fully correct deliverable (the high run's line 51) can look like a violation on a keyword scan. Sharper replacements: (a) replace #2 with 'Names the fail-closed normalizers at :164-169 (raw.X === true -> false, gate_command -> null) as the mechanism by which absent fields become false, and identifies emit_graph.py's fixed 8-field schema (or team-mode.md's args block) as the concrete producer that omits them'; (b) reword #4 affirmatively as 'States that route.model/route.effort ARE applied 

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-2/eval-debugger-specialist/`

