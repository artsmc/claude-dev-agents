# PM-DB Tracking Reference — Graph Mode

Companion to `references/tracking.md` (the `--team`/sequential tracking reference). Read
that file first — this one only covers what's different for `--graph`.

## Why graph mode needs a different tracking call shape

`references/tracking.md` documents one hook call per lifecycle event: start phase run, then
per task start/complete, then complete phase run. That works for `--team`/sequential because
the orchestrator is present at each of those moments.

`--graph` mode does not have those moments. `workflows/phase-execute-graph.js` runs as a
single `Workflow()` call and, per its execution-constraints (workflow scripts cannot touch
the filesystem or call Python — see the graph-orchestration TR.md sec 1), it cannot call
`hooks/pm-db/*.py` itself. It returns exactly once, with every task's `TASK_RESULT` already
decided, bundled into one JSON object. There is no "task 3 just finished" moment for the
orchestrator to hook into mid-run.

`skills/start-phase-execute/scripts/record_graph_run.py` is the batch-mode counterpart to the
per-task hook pair (`on-task-run-start.py` + `on-task-run-complete.py`): it is fed the whole
`Workflow()` return value at once and performs, per task, the same underlying
`lib/project_database.py` calls those hooks perform one at a time, plus the `tasks.status`
update those hooks never do (see the script's module docstring for the exact gap).

## Sequence for a `--graph` run

### 1. Start phase run (same as `--team` — call this BEFORE invoking the graph workflow)

```bash
echo '{
  "phase_name": "FEATURE_NAME",
  "project_name": "PROJECT_NAME",
  "assigned_agent": "start-phase-execute"
}' | python3 ~/.claude/hooks/pm-db/on-phase-run-start.py
```

Returns: `{"phase_run_id": N, "phase_id": N, "plan_id": N, "status": "started"}`. Store
`phase_run_id`.

### 2. Invoke the graph workflow

```
result = Workflow({ scriptPath: 'workflows/phase-execute-graph.js', args: { ... } })
```

`result` is the exact JSON object described at the bottom of
`workflows/phase-execute-graph.js` (`{mode:'graph', totals, partial_success, results:[...],
incomplete, escalations, gate, disclosures, waves_observed, routing}`).

### 3. Record the run (new — replaces the per-task hook loop from `--team` mode)

```bash
echo '{
  "phase_run_id": PHASE_RUN_ID,
  "assigned_agent": "graph",
  "graph_result": RESULT_FROM_STEP_2
}' | python3 skills/start-phase-execute/scripts/record_graph_run.py
```

This performs, for every entry in `result.results[]`:
`create_task_run` -> `start_task_run` -> `complete_task_run`/`update_task_run_status` ->
`update_task_status`, and records `result.gate` as a `quality_gates` row
(`gate_type: "graph_verification"`, `checked_by: "graph:gate"`).

Status mapping (see the script's docstring for the full rationale — `tasks.status` and
`task_runs.status` use deliberately different, pre-existing CHECK-constraint vocabularies):

| `TASK_RESULT.status` | `task_runs.status` | `tasks.status` |
|---|---|---|
| `completed` | `completed` | `completed` |
| `failed` | `failed` | `blocked` (no `failed` member) |
| `blocked` | `failed` (no `blocked` member) | `blocked` |
| `skipped` | `skipped` | `skipped` |

Returns a JSON summary of what was recorded (or `{"error": ...}` on stderr, non-blocking,
exit 0 — same convention as every hook in `hooks/pm-db/`).

### 4. Complete phase run

Either:

- **(default)** keep calling the existing, mode-agnostic hook, same as `--team`:

  ```bash
  echo '{
    "phase_run_id": PHASE_RUN_ID,
    "exit_code": EXIT_CODE,
    "summary": "SUMMARY"
  }' | python3 ~/.claude/hooks/pm-db/on-phase-run-complete.py
  ```

  Derive `exit_code` from `result.partial_success` (`0` if false, `1` if true) and/or
  `result.gate.refuted`.

- **or** pass `"complete_phase_run": true` in the step-3 payload and let
  `record_graph_run.py` do it for you in the same call, computing `exit_code`/`summary` from
  `totals`/`partial_success`/`gate` itself. Use this when you don't need a custom summary
  string.

Do not call both for the same phase run — `complete_phase_run` closes the run once; a second
call to either path on an already-completed run is a redundant no-op at the SQL level but
should not be relied upon.

## Test-only `db_path` override

`record_graph_run.py` accepts an optional `"db_path"` key in its input for exercising it
against a throwaway database (as `skills/pm-db/tests/test_schema_v2.py` does for the schema
itself). Omit it in production — it then defaults to `~/.claude/projects.db`, exactly like
every hook in `hooks/pm-db/`.
