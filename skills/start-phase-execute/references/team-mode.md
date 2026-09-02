# Team Mode — Full Procedure

Full procedure for `--team` execution (formerly the `/start-phase-execute-team` skill).
Multi-agent teams execute waves of tasks in parallel.

**Speedup:** 1.5-2x faster depending on task parallelism

> **Reference:** All TypeScript pseudocode (wave creation, TeamCreate/TaskCreate calls, the full agent spawn-prompt template, polling and shutdown loops), the complete 7-task worked example with display formats, and full error-recovery playbooks live in `references/team-mode-examples.md`. Read it before executing Part 3, and whenever you need the exact spawn prompt or a display/output format.
>
> **Cost discipline:** `references/lean-orchestrator.md` is mandatory and governs what context goes into every spawn prompt (scoped snapshots, paths not blobs), what comes back (compact returns), worker model/effort routing (Sonnet/medium default), and parent hygiene (~30k state budget, wave checkpoints, one-message dispatch).

---

## Mode Detection

**Step 0: Determine Execution Mode**

`--graph` is checked first because it is a forced-only mode that short-circuits team mode's
own wave/polling logic entirely (see "Graph Mode (--graph)" below) — it is never a candidate
for auto-detection. Everything below the `--graph` check is the **original, unmodified**
`--team` / `--sequential` / auto-detect logic, now nested one level under `else`; its content,
order, and output strings are unchanged.

```bash
# Check args for --graph flag FIRST — forced-only, never auto-detected.
if args contains "--graph":
    GRAPH_MODE=true
    USE_TEAM_MODE=false
    echo "◆ Graph mode: ENABLED (forced) — dependency-streamed Workflow execution"
else:
    GRAPH_MODE=false

    # Check args for --team flag
    if args contains "--team":
        USE_TEAM_MODE=true
        echo "⚡ Team mode: ENABLED (forced)"
    elif args contains "--sequential":
        USE_TEAM_MODE=false
        echo "📝 Team mode: DISABLED (sequential)"
    else:
        # Auto-detect based on task count and dependencies
        # NEVER selects graph mode — auto-detect only ever chooses team or sequential.
        task_count=$(grep -c "^## Task" "$task_list_file")

        if [ $task_count -ge 7 ]; then
            USE_TEAM_MODE=true
            echo "⚡ Team mode: ENABLED (auto-detected $task_count tasks)"
        else:
            USE_TEAM_MODE=false
            echo "📝 Team mode: DISABLED ($task_count tasks, threshold is 7)"
        fi
    fi
fi
```

**If `GRAPH_MODE == true`:** skip Part 3 (team-enhanced execution), the Fallback: Sequential
Execution section, and team creation/polling/teardown entirely — follow "Graph Mode (--graph)"
below instead. Parts 1-2 (directories, planning docs) still apply unchanged.

---

## Graph Mode (--graph)

**When to use:** forced only via `--graph` on the command line — never auto-detected; auto-detect
continues to choose only between `team` and `sequential`, exactly as before this change. Reach for
it on large, highly-parallel task graphs where team mode's wave barrier (every task in a wave must
finish before the next wave starts) is the bottleneck: graph mode streams each task the instant its
own dependencies settle, instead of waiting on slower wave-peers it does not actually depend on.

**Mechanical procedure** (replaces Part 3's wave-creation/team/polling logic; Parts 1-2 are shared
and unchanged):

1. **Parts 1-2 unchanged** — directories and the three planning docs are generated exactly as in
   team mode (Phase 1/2 in the main `SKILL.md`).

2. **Extract the DAG** by calling `emit_graph.py` in place of team mode's own markdown wave-parsing
   (Part 3.0-3.1). Pick the mode matching how this run was started:
   ```bash
   # From a PM-DB plan:
   python3 skills/start-phase-execute/scripts/emit_graph.py --plan-id {plan_id}
   # From a markdown task list (the normal start-phase-execute case):
   python3 skills/start-phase-execute/scripts/emit_graph.py --task-list "{task_list_file}"
   ```
   Both modes print the identical `{"tasks": [...], "edges": [...]}` JSON shape on stdout. Parse
   it into a real JSON value — never pass it along as a JSON-encoded string.

3. **Invoke the workflow by `scriptPath`, never by `name`** — user-level `~/.claude/workflows/`
   does not participate in the named-workflow registry; this was settled empirically
   (`docs/graph-orchestration.md` §6):
   ```js
   Workflow({
     scriptPath: '~/.claude/workflows/phase-execute-graph.js',
     args: {
       tasks: <graph.tasks>,           // real JSON array from emit_graph.py, never JSON.stringify'd
       edges: <graph.edges>,           // real JSON array from emit_graph.py, never JSON.stringify'd
       repo_root: '{monorepo_root}',
       planning_folder: '{planning_folder}',
       run_started_at: '{ISO timestamp captured by the caller}', // the workflow script cannot call Date.now()/new Date()
       task_list_path: '{task_list_file}',   // optional, improves per-node agent prompts
       isolation: 'off',               // REQUIRED — see note below
     },
   })
   ```

   **`isolation: 'off'` is mandatory on every invocation from this skill.**
   `phase-execute-graph.js` defaults `isolation` to `'auto'`, which puts any two
   concurrently-runnable writer nodes into their own git worktrees — but this skill has no
   filesystem access to merge those worktrees back afterward. Passing `'off'` keeps every writer
   in the main working tree, which is what this skill's own Phase 4 quality gate and git commit
   already expect. Omitting this flag means every parallel-writer wave scatters its output across
   unmerged worktrees that nothing here ever reconciles.

4. **Use the returned fields for Phase 4/5 reporting**, in place of team mode's wave-polling loop
   (Part 3.4) and completion check (Part 3.5):
   - `results` — one `TASK_RESULT` per task (`task_key`, `status`, `artifact_paths`,
     `verification_evidence`, `notes`). Feed each into Phase 4's per-task update file and commit
     steps; the `status` vocabulary already matches PM-DB's `tasks.status` — no translation needed.
   - `incomplete` — the named list of tasks that did not complete (`task_key`, `name`, `status`,
     `reason`). Surface these explicitly in the Phase 5 closeout; never drop them from the summary.
   - `gate` — the closing refute-by-default verification verdict (`ran`, `refuted`, `lens`,
     `confidence`, `reasoning`, `skipped_reason`). A `refuted: true` (or `ran: false`) gate blocks
     Phase 5 closeout exactly like a failed lint/build check would in sequential or team mode — fix
     the underlying issue and re-run before declaring the phase complete.
   - `disclosures` and `routing` are additional detail worth including in the phase summary
     (bounded-coverage notices, per-node model/effort routing) but are not required for the
     pass/fail decision.

5. **Skip entirely:** team mode's Part 3.2-3.6 (`TeamCreate` / `TaskCreate` / wave polling /
   `TeamDelete`) and the "Fallback: Sequential Execution" section — graph mode never creates a
   team and never polls `TaskList`.

---

## Part 1: Create Directories

[Same as Phase 1 in the main SKILL.md]

## Part 2: Generate Planning Docs

[Same as Phase 2 in the main SKILL.md]

---

## Part 3: Execute Tasks (Team-Enhanced)

Full pseudocode and worked example for every step below: `references/team-mode-examples.md`.

- **3.0 Parse task list** — Read `$task_list_file`; for each `## Task N:` section extract: id, subject, agent_type, depends_on (from "Depends on:" / "Blocked by:"), estimated_time.

  **Rule 1 routing annotations (optional, `--graph` only — added 2026-09-02).**
  `emit_graph.py` also parses five per-task flags, and `routeFor()` in
  `workflows/phase-execute-graph.js` branches on them. **They are the only Rule 1
  inputs that cannot be inferred structurally, so they must be asserted by the
  planner and are never guessed** — a wrong guess would silently route security
  work to a cheap tier. Omitting them is safe: every flag defaults to
  false/None, which routes to `sonnet/medium` exactly as before.

  | annotation | effect via `routeFor()` |
  |---|---|
  | `- **security_sensitive:** true` | `opus/high` (Rule 1 security-sensitive) |
  | `- **cross_cutting:** true` | `opus/high` (defines contracts ≥2 tasks consume) |
  | `- **ambiguous:** true` | `sonnet/high` (real design choices left open) |
  | `- **spec_complete:** true` + `- **gate_command:** \`npm run typecheck\`` | `haiku/medium` down-route, but only for a task with no downstream consumers |
  | `- **read_only:** true` | skips worktree isolation |

  Accepts `true/yes/y/1` (case-insensitive); anything else is false.

  > **Why this matters.** Before this, nothing anywhere emitted these flags, so
  > every real graph node fell through to the `sonnet/medium` default and the
  > benchmarked Haiku down-route was **unreachable code**. Annotate the tasks
  > where you can genuinely assert the property, and leave the rest alone.
- **3.1 Create waves** (if USE_TEAM_MODE) — Repeatedly collect all tasks whose dependencies are already completed into the next wave; an empty wave means a circular dependency (abort with error). Display the wave analysis: per-wave tasks and timing, sequential vs parallel estimate, speedup factor.
- **3.2 Create team** — `TeamCreate({ team_name: "phase-execution", description, agent_type: "general-purpose" })`; creates `~/.claude/teams/phase-execution/config.json` and `~/.claude/tasks/phase-execution/`.
- **3.3 Create task entries** — `TaskCreate` per task; description embeds the claim → execute → quality gates → self-review → commit → mark-complete loop, metadata carries agent_type/wave/estimated_time. Wire dependencies with `TaskUpdate({ addBlockedBy })`.
- **3.4 Execute waves** — Per wave, spawn one `Task` agent per task (`subagent_type` from the task, `team_name: "phase-execution"`, `model: "sonnet"` — Haiku is too weak). Use the full spawn-prompt template from the reference file; it makes each agent: claim its task, read requirements, verify blockers complete (recheck every 30s), execute following project patterns (Memory Bank, Documentation Hub), pass quality gates (lint/build/tests — HARD BLOCKS, fix before committing), self-review, git commit co-authored by the agent, mark complete, then claim the next unblocked task or go idle. Team lead polls `TaskList` every 10s until all wave tasks are `completed`; any `failed` task aborts the wave with an error.
- **3.5 Verify all complete** — `TaskList`; if any task is not `completed`, list id/subject/status/owner and abort.
- **3.6 Shut down team** — Read the team config's members, `SendMessage` a `shutdown_request` to each, wait ~5s for confirmations, then `TeamDelete`.

---

## Part 4: Task Updates & Commits

In team mode, each agent handles its own task updates and git commit during Step 3.4. Display a git-history summary of the agent commits (format in reference file).

## Part 5: Phase Closeout

Display the closeout summary: tasks completed, duration, quality gates passed, commits, per-wave breakdown, speedup analysis, agent utilization, peer communication, quality summary, and next steps (`/pm-db dashboard`, memory bank quick save, phase-summary.md). Full example in reference file.

---

## Fallback: Sequential Execution

**If USE_TEAM_MODE == false:** execute tasks one at a time with direct `Task` calls (no team), running quality gates and committing after each task — the standard start-phase-execute logic (Phases 3-4 in the main SKILL.md).

---

## Error Handling

Full recovery playbooks with example displays: `references/team-mode-examples.md`.

- **Team creation fails** — `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` not enabled: add it to `settings.json` env, retry with `--team`, or fall back to `--sequential`.
- **Agent spawn fails** — check `which tmux`; reduce parallelism (sequential mode) or spawn a replacement agent manually.
- **Task deadlock** — a blocking task stuck `in_progress` too long: `SendMessage` the owning agent, mark the task complete manually if the work is done, or spawn a replacement.
- **Quality gate fails** — automatic recovery: the agent fixes the issues, re-runs the gates, retries the commit. No manual intervention needed.

---

## Best Practices

1. **Context** — teammates don't inherit conversation history; put task details, file locations, API contracts in the spawn prompt.
2. **Task size** — self-contained units (function, test file, component); too small wastes coordination, too large risks wasted effort.
3. **File conflicts** — each teammate owns different files; concurrent edits to one file can overwrite.
4. **Monitor and steer** — check progress, redirect failing approaches, synthesize findings.
5. **Gate with hooks** — `TeammateIdle` exit 2 sends feedback; `TaskCompleted` exit 2 prevents completion.

---

## Token Usage & When to Use Team Mode

Team mode (7 tasks, 7 agents): ~450k tokens / 84 min vs sequential ~150k tokens / 127 min — 3x tokens for 1.5x speed.

- ✅ Complex features (2+ hours sequential), multiple independent modules, time more valuable than cost
- ❌ Simple changes (< 1 hour sequential), routine maintenance, single-file modifications

---

## Usage Examples

```bash
/start-phase-execute ./job-queue/feature-auth/task-list.md               # auto-detect: team mode at >= 7 tasks
/start-phase-execute ./job-queue/feature-profile/task-list.md --team     # force team mode even if < 7 tasks
/start-phase-execute ./job-queue/feature-logout/task-list.md --sequential # force sequential even if 7+ tasks
/start-phase-execute ./job-queue/feature-import/task-list.md --graph     # force graph mode (forced-only, never auto-detected)
```

---

## Integration with Hooks

`on-phase-run-start` (phase_run_id → spawn prompts), `on-task-run-start`/`-complete` (task_run_id, duration, exit code → PM-DB), `TeammateIdle` (exit 2 = feedback to idle agent), `TaskCompleted` (exit 2 = reject completion). Details in reference file.
