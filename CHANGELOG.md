# Changelog

All notable changes to the claude-dev-agents library are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions predate strict SemVer and track library milestones.

## [0.8.0] — 2026-08-04

### Added
- **Graph orchestration: a new `workflows/` layer for Claude Code's `Workflow` tool.** Opt-in dynamic multi-agent graphs, scripted in plain JavaScript, never auto-selected — triggered only by a skill instructing `Workflow` or the new `graph-workflow` breadth cue. Shipped in three phases:
  - **Phase A — foundation.** `workflows/` added as an eighth entry in `LINK_DIRS` in both `install.sh` and `uninstall.sh` (it did not exist before; verified against both scripts). A registry probe (research gate) settled an open question: repo-authored workflows resolve **only** via `Workflow({ scriptPath })`, never `Workflow({ name })` — user-level `~/.claude/workflows/` does not participate in named-workflow lookup. `docs/graph-orchestration.md` records this plus the full principle-to-convention mapping (14 principles), the hard runtime constraints (plain JS only, no filesystem/Node API access in the script body, `Date.now()`/`Math.random()`/argless `new Date()` throw, concurrency capped at `min(16, cores-2)`, ≤15 agents/workflow as a guideline), and the three canonical inline schemas (`TASK_RESULT`, `FINDING`, `VERDICT`). New `skills/graph-workflow/` skill (the 49th skill) is the opt-in entry point; a data-only `graph-workflow` entry was appended to `hooks/reasoning-skills/signatures.json`'s breadth cue (`dispatch.py` itself was not touched).
  - **Phase B — `/start-phase-execute --graph`.** `skills/start-phase-execute/scripts/emit_graph.py` (stdlib-only DAG extractor, two modes: `--plan-id` against PM-DB or `--task-list` against a markdown task list) feeds `workflows/phase-execute-graph.js`, which streams execution along real dependency edges (`pipeline()`) instead of `--team`'s per-wave barrier, with Rule 1 model/effort routing expressed as explicit graph edges. `--graph` is wired into `/start-phase-execute` as a **forced-only** mode — `--team`'s internals and auto-detection are byte-unchanged, and auto-detect never selects `graph`. Graph runs are recorded into PM-DB via a new `record_graph_run.py` batch script (no new tables; `test_schema_v2.py` still 108/108 after).
  - **Phase C — diverse-lens verify, judge panels, and converging sweeps.** Three more workflow scripts wrap existing analyzers/skills without replacing them: `workflows/security-quality-assess-verify.js` and `workflows/architecture-quality-assess-verify.js` (perspective-diverse refute-by-default verification: three distinct lenses — correctness/security/reproduces — must reach majority non-refutation before a finding survives); `workflows/spec-review-judge-panel.js` (N-angle critique panel — completeness/testability/over-specification — with parallel judges and a synthesis step, as an optional Phase 2b for `/spec-review`); `workflows/code-duplication-loop-until-dry.js` (finder loop converging on K=2 consecutive empty rounds, deduping against every finding ever seen — not just confirmed — so judge-rejected findings never resurface).

### Measured (Phase C false-positive reduction)
- `security-quality-assess` diverse-lens verify: 55 of 124 raw findings re-verified against the fixture set; **4 refuted (7.3% false-positive reduction)**, **0 true positives lost** (cross-checked at both line-level and package-level against `expected_findings.json`).
- `architecture-quality-assess` diverse-lens verify: 2 of 2 raw violations verified (100% of raw output at this fixture scale); **both refuted, unanimously (3/3 lenses)**, and independently confirmed as genuine false positives by manual code inspection — **0 true positives lost** (none existed in the raw output to lose; disclosed as n=2, not cherry-picked).
- `spec-review` judge panel: verified live against a planted-gap fixture (`skills/spec-review/evals/fixtures/weak-spec-standard/`) — caught two requirements (FR-2, FR-3) missing acceptance criteria that `critique_plan.py`'s existing file-level check structurally cannot see (it checks "does an Acceptance Criteria heading exist anywhere in the file," never "does every requirement have one").
- `code-duplication` loop-until-dry: converges correctly on both a synthetic fixture and this repo's own detector modules; a control run with the "dedupe against confirmed-only" variant (the FR-16 failure mode) never converges and hits the round cap instead, reproducing the bug this design avoids.

### A/B Benchmark — `--team` vs `--graph` (Phase 2 acceptance gate, Task 14)
A real, end-to-end 6-task benchmark (not simulated) was run both ways from a byte-identical clean baseline. **Result: a split decision, reported honestly in both directions — not a clean win for either mode:**
- **`--graph` won decisively** on total tokens (348,660 vs 2,419,400 — **6.9x fewer**, all-model-corrected total, since the harness's own token formula silently drops a real ~45%-sized haiku bucket for `--team`), top-level session turns (5 vs 33 — **6.6x fewer**), and wall-clock cross-checked against independent git-log timestamps (~194s vs ~295s — **~1.5x faster**; the CLI's own `duration_ms` field was found to be untrustworthy for the graph arm and is not used as the headline number).
- **`--team` won on real dollar cost** — $1.1670 vs $1.4453 (**graph is 24% more expensive in dollars**, despite using 6.9x fewer tokens). Cause: ~45% of `--team`'s much larger token volume landed on the far-cheaper haiku-tier CLI-internal-overhead bucket, while `--graph`'s volume was almost entirely (99.6%) sonnet-priced. Deliverable pass rate was **6/6 identical in both arms** — no quality difference either way.
- **This was an n=1 trial.** Per the FRD, `--team` remains the default and recommended mode; `--graph` ships as opt-in only and is **not** promoted to auto-detect on this evidence. A re-run at n≥3 is recommended before trusting the dollar-cost inversion as a stable finding rather than noise from this specific trial's internal call mix.

### Documentation
- `docs/graph-orchestration.md` (new) — the mapping document: all 14 Workflow-tool principles mapped to existing harness conventions or marked new, the hard runtime constraints, the three canonical schemas as copy-paste blocks, and the topology-selection guide.
- `skills/start-phase-execute/references/lean-orchestrator.md` updated to note which of its rules the `--graph` path enforces **structurally** (Rule 6 wave gate, Rule 3 compact return) rather than by discipline, and that graph mode attacks the `calls/turn` cost factor the document identifies but `--team` cannot address, since the parent stops being the scheduler. The existing cost analysis is preserved and cited, not rewritten.
- `skills/graph-workflow/SKILL.md`, `skills/fleet-dispatch-and-watch/SKILL.md`, and `skills/orchestration/SKILL.md` now cross-reference each other with one-line discriminators (in-session/one-machine vs cross-machine/tmux+SSH vs Orca-app-native), framed as composition, not competition.
- README.md: `workflows/` added to the directory tree and the install/uninstall symlink table (`LINK_DIRS` now has 8 entries, verified by reading `install.sh` and `uninstall.sh` directly); `graph-workflow` added to the skill catalog as its own "Graph Orchestration" section; skill count corrected 48 → **49** everywhere it appears (verified via a fresh `SKILL.md` glob, not assumed); architecture overview expanded from five to six cooperating layers to include `workflows/`; System Overview, Statistics, and Flagship System sections updated to reflect the new tools and the honest A/B result.

## [0.7.1] — 2026-08-03

### Added
- **`migrations/` — the PM-DB schema.** The database schema had no source anywhere in the repo: no `migrations/` directory, no `.sql` file ever tracked in git, and no `CREATE TABLE` in `lib/project_database.py` (which only queries). `init_db.py` therefore failed at `Error: Migrations directory not found: migrations` and `projects.db` could never be created. Reconstructed from every SQL statement in `project_database.py`, cross-checked against the required-table list in `init_db.py:verify_schema()` and the documented `.tables` output in README.md:
  - `001_initial_schema.sql` — 15 core tables + `schema_version`
  - `002_legacy_specs.sql` — `specs_legacy`, for the v1→v2 migration helpers
  - `003_agent_context_and_checklists.sql` — file cache, cache statistics, agent invocation tracking, checklists/items/verifications/templates
  - 25 tables, 77 indexes, 3 triggers. `health-check.sh` goes from 2 failures to 8/8 passing.
- `skills/pm-db/tests/test_schema_v2.py` — schema conformance test (108 checks): builds a throwaway database from `migrations/*.sql` and exercises every public `ProjectDatabase` method plus FK/CASCADE/UNIQUE/CHECK behaviour. The pre-existing suites cannot cover this — they all target the retired v1 API.

### Fixed
- **`export_to_memory_bank.py` rewritten for the v2 API.** It called `db.list_jobs()`, `db.get_tasks(job_id)`, and `db.generate_dashboard()` — none of which exist — and queried a `jobs` table dropped in v2, so it failed immediately. Jobs are now mapped onto `phase_runs`. Three further bugs fixed in the process: its output headings did not match the sections `validate_memorybank.py` requires (so its output produced an *invalid* Memory Bank); its queries were global rather than per-project (every project got identical data); and tasks were double-counted across plan revisions (now resolved to one effective plan per phase).
- `init_db.py` passed no migrations path to `run_migrations()`, so the relative default `"migrations"` resolved against the current working directory and init only worked from the repo root. Now passes an absolute repo-root path via `Path(__file__).resolve()`, which follows the `~/.claude` symlink correctly.
- README: PM-DB table count corrected in 6 places (17 → 25); the `.tables` listing in PM-DB Advanced Queries was missing `specs_legacy` and all eight advanced tables, and is now grouped by originating migration.

### Removed
- **The vestigial Prisma layer.** Nothing in the framework ever read PM-DB through Prisma — all 13 pm-db hooks, `backup_db.py`, `restore_db.py`, `health-check.sh`, and the pm-db scripts use the Python `ProjectDatabase` layer, and no TypeScript in the repo touches `projects.db`. Deleted `prisma.config.ts` and the `/lib/generated/prisma` gitignore entry, and corrected the README's claims of "both a Python and a generated Prisma access layer" and a "generated TypeScript Prisma client (16 model files)" — neither was ever true. Prisma references in `agents/express-api-developer.md` and the `database-schema-specialist` modules are unrelated and retained: those personas write Prisma for *other* projects.

## [0.7.0] — 2026-07-31

### Added
- **Orca desktop skill suite** (3 skills), vendored from `~/.agents/skills/` so they travel with the repo:
  - `computer-use` — inspect and operate local desktop app windows through accessibility trees, screenshots, and safe UI actions
  - `orca-cli` — operate Orca-managed worktrees, folder contexts, terminals, repos, automations, and the browser embedded inside the Orca app
  - `orchestration` — structured multi-agent coordination: threaded messages, blocking ask/reply flows, task DAGs, decision gates, coordinator loops
- `find-skills` — discover and install skills from the open agent skills ecosystem
- `CHANGELOG.md` (this file); README Version History now links here

### Fixed
- The four skills above previously existed only as **broken symlinks** into `~/.agents/skills/` (unresolvable through the repo's symlink install), so Claude Code never loaded them. Vendoring the real content makes them load everywhere the repo is installed.
- README skill counts and catalog: `agent-benchmark` (added in 0.6.0) was never counted or listed; inventory corrected to 48 skills and the skill cataloged under Skill Tooling & Meta-Build.

## [0.6.0] — 2026-07-30

### Changed
- **Claude 5 migration**: all 19 agents re-pinned to the Claude 5 family (`claude-sonnet-5` / `claude-opus-5`); team-lead orchestrator moved Opus → Sonnet (benchmark-validated at parity or better); retired model IDs replaced in mastra-dev and headroom skills
- All 19 agents gained "Working Non-Interactively" deliver-plus-flag guidance (validated: devops eval 0/6 → 5/6); team-lead gained a scheduling-correctness checklist

### Added
- `agent-benchmark` skill — headless agent-outcome harness (assertion-graded, pass rate / tokens / cost / latency) + library-wide skill-trigger benchmark (`run_eval.sh`, `run_trigger_benchmark.py`) with clean-baseline methodology
- Trigger-eval coverage expanded 17 → 44 skills (744 queries mined from real transcripts)
- jira-sandbox MCP setup documented in jira skill READMEs

### Improved (benchmark-validated)
- Mastra family: API-surface trigger clauses on all 11 descriptions (library routing accuracy 91.7% → ~95.8%, zero new false-fires)
- prove-it-live-before-done, scope-question-and-delegate, research-gated-build-plan: recall +0.2–0.38 via generalized trigger patterns
- spec-plan: fixed monorepo tier over-escalation; start-phase-plan: deployment deferred out of mixed build+deploy phases
- security-quality-assess / agent-benchmark: false-fire boundary clauses

## [0.5.0] — 2026-07-16

### Changed
- Repo went private; dropped the "this repo *is* `~/.claude/`" install model in favor of `install.sh`/`uninstall.sh` symlinking `agents/ skills/ hooks/ lib/ scripts/ bin/ sounds/` into `~/.claude/` from a clone kept anywhere
- jira-reader/jira-writer folded into the repo; secret-file gitignore rules ported
- README gained a table of contents with Installation listed first

### Added
- gitlab-maintainer: SonarQube quality-gate workflow (Workflow 4)

## [0.4.0] — 2026-07-09

### Changed
- Skill-efficiency overhaul: 5 skills archived (4 merged, 1 retired); −41% on-trigger SKILL.md chars; −14% always-in-context description overhead
- Fixed stale reasoning-skills "wired hook" claim

### Added
- jira-reader, jira-writer, headroom-context-compression skills

## [0.3.0] — 2026-06-09

### Added
- Reasoning-skills cue hook (`dispatch.py` + `signatures.json`)
- refactoring-specialist agent
- README installation section
