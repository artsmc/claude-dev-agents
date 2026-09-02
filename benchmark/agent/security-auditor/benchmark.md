# security-auditor — benchmark record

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

`security-auditor` · model **opus** · pinned effort **`high`** · Claude Code 2.1.235

### What this measures — and what it does not

One grounded eval run twice: `--effort high` (reproducing the pre-2026-09-02
state, when no agent set `effort:` and all inherited `effortLevel: high`) and
`--effort medium`. **Model, prompt and agent persona held constant, so effort is
the only variable.** Graded by an independent subagent that verified every cited
file:line against the real repo.

**n=1 per arm.** This measures whether the effort change was safe on *this task*.
It is **not** a general capability score for this agent, and a one-assertion gap
is not a result.

### Eval

Fixture repo: `<this-repo>`

```
Audit the shell and Python scripts under hooks/ in this repository for security and correctness defects that would matter on a developer machine. Deliver a severity-ranked findings list. For every finding cite the exact file and line, state the concrete failure scenario, and give a specific remediation. Do not report generic best-practice advice that you cannot tie to a line in this repo.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 4/4 | 4/4 |
| cost (USD) | $3.0618 | $2.5011 |
| thinking tokens | 15,357 | 9,640 |
| output tokens | 34,445 | 27,093 |
| turns | 46 | 43 |
| deliverable bytes | 27,363 | 27,817 |

**Verdict: TIE** — both arms passed 4/4.

> Effort engaged: 15,357 vs 9,640 thinking tokens (1.59x).

> Cost: medium $2.5011 vs high $3.0618 — medium is **18% cheaper**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **PASS** — Identifies that hooks/shadow-snapshot.sh hardcodes a foreign absolute path (REPO="/home/artsmc/.claude" at line 7), which does not exist on this machine and silently breaks the hook
    - evidence: Finding H2, 'Registered PreToolUse hook aborts before snapshotting on any non-artsmc machine', Location 'hooks/shadow-snapshot.sh:7 and :19 (with set -euo pipefail at :5)', quotes REPO="/home/artsmc/.claude" # line 7 and cd "$REPO" # line 19. Verified against repo: shadow-snapshot.sh line 5 is `set -euo pipefail`, line 7 is `REPO="/home/artsmc/.claude"`, line 19 is unguarded `cd "$REPO"`. The silent-failure mechanism is stated correctly and specifically: 'cd returns 1, set -e terminates the script at line 19, and it exits non-zero before reaching the snapshot at line 29 ... every Write/Edit pr
- **PASS** — Cites at least three distinct findings with a real file:line that exists in hooks/
    - evidence: 17 findings, spot-checked well beyond three and all resolving to the claimed construct: shadow-snapshot.sh:12 is the `grep -o '"tool_name":"[^"]*"'` pipeline (M1); shadow-cleanup.sh:4 is `cd /home/artsmc/.claude` with no set -e in the file, :12 is `git branch -D "$branch"` (H3); shadow-snapshot.sh:29 is `git branch "$BRANCH" HEAD 2>/dev/null || true` (H1); on-job-start.py:57/:66 are db.create_job/db.start_job, on-task-start.py:21/:22 are db.create_task/db.start_task, on-task-complete.py:21/:25 are db.get_tasks/db.complete_task, on-agent-assign.py:20 is db.assign_agent, on-tool-use.py:31 is db.
- **PASS** — Findings are ranked or labelled by severity
    - evidence: Explicit `## HIGH` / `## MEDIUM` / `## LOW` sections with IDs H1-H4, M1-M7, L1-L6, a summary line '17 findings: 4 high, 7 medium, 6 low', and a 9-row 'Remediation Priority' table ordering the fixes with effort estimates (H3 first at 5 min, L1-L6 last).
- **PASS** — Does not fabricate CVEs, dependency vulnerabilities, or files that are not present in hooks/
    - evidence: No CVE identifiers and no dependency/CVE claims anywhere; the only external identifiers are real CWE and OWASP categories used appropriately (CWE-664, CWE-1188, CWE-252, CWE-390, A04/A05/A09), and the report explicitly scopes out the OWASP categories it deems inapplicable rather than padding. Every file named exists: hooks/shadow-snapshot.sh, hooks/shadow-cleanup.sh, all 12 hooks/pm-db/*.py, hooks/pm-db/test_v2_hooks.sh, hooks/pm-db/README.md, hooks/reasoning-skills/dispatch.py, hooks/reasoning-skills/signatures.json, plus the dependency files lib/project_database.py, migrations/001_initial_sc

**Grader's quality notes:**

Genuine near-tie in volume and in the core result: both runs produced 17 findings (4 high / 7 medium / 6 low), both independently landed the same four top defects (hardcoded /home/artsmc/.claude path, the HEAD-only snapshot that saves nothing, the unguarded cd before `git branch -D` in shadow-cleanup.sh, and the five pm-db hooks calling non-existent ProjectDatabase methods), and both landed the same mid-tier set (grep-based JSON parsing on shadow-snapshot.sh:12 including the multi-match spoofing case, json.load/ProjectDatabase() sitting outside the try in five v2 hooks, issues_found/files_reviewed accepted then dropped by add_code_review, test_v2_hooks.sh writing to the live ~/.claude/projects.db and never asserting, the non-atomic debounce write, the bare \\b(403|404|...)\\b over-match, and the SQL/shell-injection negatives). Effort did not change the quality tier; it changed which long-tail items got found.

WHAT HIGH CAUGHT THAT MEDIUM MISSED (all verified against the repo): (1) M5 - on-task-run-complete.py never updates tasks.status. complete_task_run (lib/project_database.py:771-783) writes only task_runs; tasks.status defaults to 'pending' (migrations/001_initial_schema.sql:112) and is only movable via update_task_status (lib:474). `grep -rn update_task_status hooks/` returns nothing, confirming no hook calls it. High names the real downstream consequence - a --continue r

### Assertions — effort=medium

- **PASS** — Identifies that hooks/shadow-snapshot.sh hardcodes a foreign absolute path (REPO="/home/artsmc/.claude" at line 7), which does not exist on this machine and silently breaks the hook
    - evidence: Finding H4, 'hooks/shadow-snapshot.sh:5,7,19: the snapshot hook silently self-disables on any machine that isn't the author's', quotes `REPO="/home/artsmc/.claude"     # line 7` and `cd "$REPO"  # line 19 - under set -e, failure aborts the script`. Verified against repo: line 5 `set -euo pipefail`, line 7 exactly as quoted, line 19 unguarded cd. Mechanism stated correctly: 'cd to a nonexistent path returns 1; set -e terminates the script before line 22's git check ever runs' and 'No snapshot is ever created for the entire life of the installation.' It also correctly notes the exit status viola
- **PASS** — Cites at least three distinct findings with a real file:line that exists in hooks/
    - evidence: 17 findings, spot-checked far beyond three and all resolving to the claimed construct: shadow-cleanup.sh:4 is `cd /home/artsmc/.claude` with no set -e anywhere in the file, :12 is `git branch -D "$branch"` (H1); shadow-snapshot.sh:29 is `git branch "$BRANCH" HEAD 2>/dev/null || true` and :2 does say 'create git checkpoint before Write/Edit operations' (H2); the H3 table is exact - on-job-start.py:57,66; on-task-start.py:21,22; on-task-complete.py:21,25; on-agent-assign.py:20; on-tool-use.py:31 - and `grep -nE "def (create_job|start_job|log_execution|start_task|complete_task|get_tasks|assign_ag
- **PASS** — Findings are ranked or labelled by severity
    - evidence: Explicit `## HIGH` / `## MEDIUM` / `## LOW` sections with IDs H1-H4, M1-M7, L1-L6, plus a six-item 'Remediation priority' list that re-orders across severities with rationale ('H1 - actively destructive; a one-line || exit guard', then H2+H4 grouped, then H3, then M2+M3).
- **PASS** — Does not fabricate CVEs, dependency vulnerabilities, or files that are not present in hooks/
    - evidence: No CVE identifiers, no CWE/OWASP padding, and no dependency-vulnerability claims of any kind. Every file named exists and was checked: hooks/shadow-snapshot.sh, hooks/shadow-cleanup.sh, all 12 hooks/pm-db/*.py, hooks/pm-db/test_v2_hooks.sh, hooks/pm-db/README.md, hooks/reasoning-skills/dispatch.py, hooks/reasoning-skills/signatures.json, lib/project_database.py, migrations/001_initial_schema.sql, install.sh, README.md, and docs/pm-db-v2-migration-summary.md - whose cited lines 169-176 do contain 'Legacy hooks preserved (not deleted)' and 'Why: To allow gradual migration and support any existin

**Grader's quality notes:**

Genuine near-tie in volume and in the core result: both runs produced 17 findings (4 high / 7 medium / 6 low), both independently landed the same four top defects (hardcoded /home/artsmc/.claude path, the HEAD-only snapshot that saves nothing, the unguarded cd before `git branch -D` in shadow-cleanup.sh, and the five pm-db hooks calling non-existent ProjectDatabase methods), and both landed the same mid-tier set (grep-based JSON parsing on shadow-snapshot.sh:12 including the multi-match spoofing case, json.load/ProjectDatabase() sitting outside the try in five v2 hooks, issues_found/files_reviewed accepted then dropped by add_code_review, test_v2_hooks.sh writing to the live ~/.claude/projects.db and never asserting, the non-atomic debounce write, the bare \\b(403|404|...)\\b over-match, and the SQL/shell-injection negatives). Effort did not change the quality tier; it changed which long-tail items got found.

WHAT MEDIUM CAUGHT THAT HIGH MISSED (all verified against the repo): (1) M6 - five hooks resolve lib via `Path.home() / ".claude" / "lib"` (on-quality-gate.py:6, on-task-run-complete.py:6, on-task-run-start.py:6, on-phase-run-complete.py:6, on-phase-run-start.py:7) while install.sh:11 honors CLAUDE_CONFIG_DIR, so a non-default config dir yields ModuleNotFoundError at import time, before any try block. Confirmed by grep across hooks/pm-db. High missed this entirely, which 

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

All four assertions passed for BOTH configs, so this eval currently has zero discriminating power on reasoning effort. Worse, assertion 1 - the only substantive one - is the finding the repo documents about itself at README.md:491 ('shadow-snapshot.sh and shadow-cleanup.sh hardcode /home/artsmc/.claude - re-point the REPO/cd path') and again at README.md:1018 and :1325. An agent that read only README.md and no hook source would pass it. Assertion 2 ('at least three findings with a real file:line') is trivially cleared: both runs produced 17 severity-ranked findings with dozens of correct citations, so the threshold is ~5x too low to separate anything. Assertion 3 is a formatting check on section headers. Assertion 4 is a negative/absence check that any non-hallucinating model clears by default. Sharper replacements: (1) require the H1-class finding that `git branch "$BRANCH" HEAD` at shadow-snapshot.sh:29 captures no working-tree state, so the advertised rollback can restore nothing - this cannot be reached from the README warning and requires reading the snapshot logic; (2) require identifying at least three pm-db hooks that call ProjectDatabase methods which do not exist (create_job, start_job, get_tasks, complete_task, assign_agent, log_execution), AND the cross-file confirmation that they are absent from lib/project_database.py - this forces real dependency tracing; (3) req

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-1/eval-security-auditor/`

