# Agent benchmark record

**Date: 2026-09-02** · Claude Code 2.1.235 · investigation artifacts in
`<local-cost-analysis-workspace>/`
(`FINDINGS.md`, `RECOMMENDATIONS.md`, `calls.db`, `exp/`)

> ## Review cadence — monthly
>
> **Re-run and append a new dated section every month. Next due: 2026-10-02.**
> Append; do not overwrite. The value of this file is the trend, and a figure with
> no date attached is unusable — model releases, pricing changes, and Claude Code
> version bumps all move these numbers.
>
> Each month, record: the Claude Code version, the corpus size, and any figure
> that moved by more than ~10% from the prior month. Re-run:
>
> `<local-cost-analysis-workspace>` is a private analysis directory outside this
> repository — the scripts below live there, not here.
>
> ```
> cd <local-cost-analysis-workspace>
> python3 extract.py     # rebuild calls.db from ~/.claude transcripts (~1.4s)
> python3 baseline.py    # main-loop vs subagent split, context/call, floor
> python3 cost.py        # dollar model at current list prices
> python3 marginal.py    # the accumulation tax + lifespan unit economics
> ```
>
> **Check the price table in `cost.py` against
> platform.claude.com/docs/en/about-claude/pricing before trusting any dollar
> figure** — it is hardcoded, and a silent price change would invalidate every
> cost number without changing a token count.
>
> Two watch items specific to this file: whether `effort` still behaves as
> measured below (re-run the probe if a new model ships), and whether the
> per-agent model tiers still match `lean-orchestrator.md` Rule 1.

---

## SCOPE — read this before quoting anything below

| Question | Benchmarked? | Where |
|---|---|---|
| Does frontmatter `effort` change reasoning behaviour? | **YES** — measured | §"Measured: does frontmatter `effort` actually do anything?" |
| Is effort quality-neutral on mechanical work? | **YES** — measured (26 vs 27 thinking tokens) | same section |
| What does the whole system's cost actually consist of? | **YES** — 25,339 deduped calls from `~/.claude` history | §"Measured: the cost context" |
| Does per-agent model/effort tiering fragment the prompt cache? | **YES** — measured and refuted | same section |
| Does the new session config beat the old on real work? | **YES** — 4 verbatim historical prompts, 16 runs | §"Not measured", last bullet |
| **How well does any individual agent perform its job?** | **NO** | — |
| **Did pinning effort change any agent's output quality?** | **NO** | — |
| **Pass rate / tokens / latency per agent?** | **NO** | — |

**In one line: this file benchmarks the effort *mechanism* and the *cost model*
that justify the assignments below. It does not benchmark the 19 agents.**
No agent was run against a task eval set and graded. The `effort` values in the
table are reasoned assignments derived from measured cost behaviour — they are
**not** empirically optimised per agent.

Every number in this file is measured, not estimated. Where something is modelled
or extrapolated it says so.

---

## What changed

All 19 agents previously set `model:` but **not** `effort:`. Because `effort`
defaults to "inherits from session" and `~/.claude/settings.json` carried
`effortLevel: high`, **every agent was silently running at `high`** — one full
tier above the `sonnet/medium` default that this repo's own
`skills/start-phase-execute/references/lean-orchestrator.md` Rule 1 prescribes.

Each agent now pins `effort` explicitly. Session defaults were also changed to
`model: sonnet`, `effortLevel: medium`.

## Measured: does frontmatter `effort` actually do anything?

Probe agents identical except for the `effort` value, same prompt, thinking tokens
read from `usage.output_tokens_details.thinking_tokens`:

| probe | thinking tokens | ratio |
|---|---|---|
| hard problem, CLI `--effort low` → `high` | 788 → 2,138 | **2.71×** |
| hard problem, frontmatter `effort: low` → `high` | 1,498 → 2,400 | **1.60×** |
| **easy problem, frontmatter `low` → `high`** | **26 → 27** | **1.04× (no effect)** |

**The load-bearing result is the third row.** Effort scales reasoning only on work
that actually requires reasoning. On mechanical tasks `low` and `high` are
indistinguishable, so pinning mechanical agents to `medium` costs nothing in
quality, while pinning genuinely hard roles to `high` buys real reasoning. That is
the entire justification for the split below.

Caveat: frontmatter `low` (1,498) produced roughly 2× CLI `low` (788). The two
paths are **not** interchangeable — do not assume a frontmatter tier equals the
same CLI tier.

## Assignment principle

Effort adds thinking tokens **per call**, so its cost scales with a role's call
count. Spend it where call count is low and leverage is high (one-shot planning
and contract design, whose output constrains everything downstream); withhold it
where call count is high and the work is mechanical. Rule 1's security-sensitive
and cross-cutting-design rows take `high` regardless.

Nothing is set to `xhigh` or `max`: this repo's own A/B measured medium 9.50 vs
xhigh 9.78 at +11% tokens, so the top of the dial buys ~0.3 points.

Note this **inverts** two archetypes from the original design sketch — an
orchestrator/manager role should be `medium` (30–100+ calls/turn, so effort
multiplies hardest) and a planner should be `high` (one shot, cheapest possible
place to spend a dial).

## Per-agent assignment

| agent | model | effort | rationale |
|---|---|---|---|
| accessibility-specialist | sonnet-5 | medium | remediation against a fixed WCAG checklist; mechanical |
| api-designer | sonnet-5 | **high** | Rule 1 cross-cutting: defines contracts other tasks consume |
| database-schema-specialist | sonnet-5 | **high** | Rule 1 cross-cutting + migrations are hard to reverse |
| debugger-specialist | opus-5 | **high** | root-cause analysis is the ambiguous case Rule 1 escalates |
| devops-infrastructure | sonnet-5 | medium | IaC/pipeline work follows known patterns |
| express-api-developer | sonnet-5 | medium | Rule 1 default: implementation from spec |
| frontend-developer | sonnet-5 | medium | Rule 1 default: implementation from spec |
| mastra-core-developer | opus-5 | medium | implementation within an established framework |
| mastra-framework-expert | sonnet-5 | **high** | routing/architecture decisions others build on |
| nextjs-backend-developer | sonnet-5 | medium | Rule 1 default: implementation from spec |
| nextjs-code-reviewer | sonnet-5 | medium | review against known criteria; many small calls |
| nextjs-qa-developer | sonnet-5 | medium | tests from acceptance criteria; mechanical |
| refactoring-specialist | opus-5 | **high** | behaviour preservation is the delicate case |
| security-auditor | opus-5 | **high** | Rule 1 security-sensitive |
| spec-writer | sonnet-5 | **high** | one-shot; output constrains all downstream routing |
| strategic-planner | opus-5 | **high** | one-shot planning, lowest call count, highest leverage |
| team-lead | sonnet-5 | medium | orchestrator: highest call count, effort multiplies hardest |
| technical-writer | sonnet-5 | medium | docs from existing material; mechanical |
| ui-developer | sonnet-5 | medium | implementation + craft iteration, many calls |

**Distribution: 8 high / 11 medium / 0 low / 0 xhigh / 0 max.**
Verified 2026-09-02: 19/19 parse with a valid `effort` value; `security-auditor`
loads and executes cleanly via `--agent` (`is_error: false`).

## Measured: the cost context these assignments serve

From 25,339 deduped API calls across ~700 `~/.claude` transcripts. **Dedupe on
`requestId`** — Claude Code emits one JSONL row per content block sharing a single
`usage` object, a **2.03×** overcount otherwise.

- **92.6% of cost is context carriage**, not generation; output is 7.4%.
- **84.6% of cost is the main loop**; subagents are **15.4%** on 51% of calls.
  Workers are cheap; the parent is not.
- **94.7% of spend sits in sessions of 21+ calls.**
- Effort is therefore a **second-order** lever. It moves output tokens (7.4% of
  cost). Do not expect large savings from this file alone.

Refuted here, so nobody re-litigates it: **per-agent model/effort tiering does
NOT fragment the prompt cache.** Measured 7 model switches and 4 effort switches
across 25,339 calls — tiering happens across subagent boundaries where prefixes
are already separate. Tiering is free.

## Per-agent outcome benchmark — 2026-09-02 (gap now closed)

The `agent-benchmark` agent-outcome harness was run: **8 of 19 agents**, each on a
grounded eval, each eval run at `--effort high` and `--effort medium` with model,
prompt and persona held constant. 18 headless runs, $13.90, graded by 6
independent subagents that verified every cited file:line against the real repo.

**Per-agent detail lives in `benchmark/agent/<agent>/benchmark.md`** — full
assertion-by-assertion evidence, grader quality notes, and the grader's critique
of my own assertions. Index:

| agent | high | medium | cost delta | verdict |
|---|---|---|---|---|
| [security-auditor](../benchmark/agent/security-auditor/benchmark.md) | 4/4 | 4/4 | medium 18% cheaper | TIE |
| [debugger-specialist](../benchmark/agent/debugger-specialist/benchmark.md) | 4/4 | 4/4 | medium 10% cheaper | TIE (clean re-run) |
| [devops-infrastructure](../benchmark/agent/devops-infrastructure/benchmark.md) | 4/4 | 4/4 | medium 66% cheaper | TIE |
| [nextjs-backend-developer](../benchmark/agent/nextjs-backend-developer/benchmark.md) | 4/4 | 4/4 | medium 14% cheaper | TIE |
| [nextjs-qa-developer](../benchmark/agent/nextjs-qa-developer/benchmark.md) | 4/4 | 4/4 | medium 12% cheaper | TIE |
| [ui-developer](../benchmark/agent/ui-developer/benchmark.md) | 4/4 | 4/4 | medium 62% cheaper | TIE |
| [nextjs-code-reviewer](../benchmark/agent/nextjs-code-reviewer/benchmark.md) | **4/4** | **3/4** | medium 40% cheaper | INCONCLUSIVE |
| [technical-writer](../benchmark/agent/technical-writer/benchmark.md) | 0/4 | 2/4 | medium 9% dearer | **VOID** |

**Headline: 23 of 24 assertions passed in each arm. The downgrade held quality.**

### The finding that was not predicted

Effort does **not** change whether an agent succeeds. It changes **which
long-tail items surface — and the sets are complementary, not nested.** In every
tie the two arms found *different* real defects:

- security-auditor: high uniquely caught the `tasks.status` desync, an unchecked
  rowcount and `dispatch.py`'s 0644 mode; medium uniquely caught five
  `Path.home()` sys.path hooks, a missing `busy_timeout` and the
  `signatures.json` trust boundary.
- devops-infrastructure: high caught the non-atomic loop under `set -euo
  pipefail`; medium caught silent overwrite of user-edited built-ins. Both missed
  `uninstall.sh` and so both gave wrong recovery advice.
- ui-developer / qa-developer: high bought citation precision; medium found the
  UUID regex `i`-flag, a non-responsive `1fr 1fr` grid and a
  `window.confirm`-vs-`Dialog` inconsistency that high missed.

**Implication: for exhaustive audit work, union two `medium` runs rather than pay
for one `high` run.** That is cheaper *and* broader. It is the opposite of the
intuition behind pinning 8 agents to `high`.

### Follow-up: the two failures became prompt fixes, and were re-measured

Both quality failures this benchmark found turned out to be **agent-definition
gaps, not model limits** — the tell being that `devops-infrastructure` failed
*identically at both tiers*. Both were fixed and re-run (iteration-4; per-agent
detail in the two files below):

| agent | fix | result |
|---|---|---|
| `nextjs-code-reviewer` | "Check Intent Before You Report" — read adjacent tests before flagging an omission | false positive **gone at both tiers**; medium 3/4 → **4/4** |
| `devops-infrastructure` | "Read the inverse operation" — read the teardown counterpart before describing recovery | wrong recovery advice **gone at both tiers**; both **4/4** |

Grader confirmed **no overfitting**: both arms applied the new rules to several
unrelated candidate findings, not just the one the baseline exposed.

**The fixes are not free.** `nextjs-code-reviewer` medium went 4 → 14 turns and
$0.2773 → $0.5246; the agent now does work it previously skipped. Compare costs
against the *new* prompt at both tiers, never against the old baseline.

**Final effort decisions, both now measured rather than reasoned:**

- **`devops-infrastructure` stays `medium`** — matched high at 4/4, with *more*
  precise citations and one hazard high missed.
- **`nextjs-code-reviewer` stays `high`, but the original reason is retired.** The
  false-positive risk that justified it is fixed at both tiers now. The pin rests
  on a new finding: high surfaced a genuine high-severity defect medium missed,
  while medium's own top finding rested on a false premise, for ~17% more cost.

**A methodology rule this produced, the hard way.** The first attempt at these
fixes (iteration-3) was **discarded**: the provenance notes named the exact
findings, and since an agent definition *is* the system prompt, that handed both
arms their answers. **The rule belongs in the agent definition; the evidence
belongs only in these benchmark files.** Both definitions now carry an inline
warning to that effect.

### Limits of this benchmark, stated plainly

- **n=1 per arm.** Only a ≥2-assertion gap is treated as a result; the single
  code-reviewer gap is labelled INCONCLUSIVE for that reason.
- **11 of 19 agents untested** — the mastra/express/frontend/accessibility/
  spec-writer/strategic-planner/team-lead/api-designer/database-schema set had no
  groundable fixture in either repo.
- **4 of 8 assertion sets failed to discriminate** between configs (graders'
  own judgement). security-auditor assertion 1 was answerable from
  `README.md:491`; nextjs-backend assertion 1 was derivable from the test path
  handed to the agent.
- **2 of 8 evals were contaminated by files written into the fixture repo earlier
  the same day** (`agents/BENCHMARK.md`, `skills/start-phase-execute/BENCHMARK.md`
  state two answers verbatim). debugger-specialist was re-run clean;
  technical-writer is void anyway. **Move both files out of the repo before any
  future run** — `rerun_clean.sh` does this with a restore trap.
- **Wall-clock latency is unusable** — runs executed concurrently.

### Defect found in this repo by the benchmark

`agents/technical-writer.md:19` hardcodes `**All documentation files must be
created in:** /home/artsmc/applications/acme/job-queue/` — the original author's
Linux path. The agent obeys it over the prompt, attempts a Write, and deadlocks on
the auto-denied permission: both arms produced 175 and 1,141 bytes instead of
documentation. **`/home/artsmc` appears in 31 files**, including
`agents/mastra-core-developer.md:42-44` and
`agents/modules/technical-writer-style.md:322-323`. This ships on the
`github-release` branch and makes those agents non-functional for anyone else.

To extend: add evals for the 11 untested agents, sharpen the 4 non-discriminating
assertion sets, then re-run and append a new dated section.
