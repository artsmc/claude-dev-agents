#!/usr/bin/env python3
"""
Record a completed `--graph` run's results into PM-DB.

WHY THIS SCRIPT EXISTS (see TR.md secs 1 and 3 in the graph-orchestration job-queue docs):
`workflows/phase-execute-graph.js` runs inside a Workflow-script sandbox that structurally
cannot touch the filesystem or call Python, so it cannot invoke `hooks/pm-db/*.py` itself.
Its entire per-task result set (`TASK_RESULT[]`) only exists once, bundled into the single
JSON object the `Workflow()` call returns after every node has already finished — unlike
`--team` mode, there is no per-task lifecycle event an orchestrator could hook into mid-run
(no "task N just started" / "task N just finished" moment to pipe into
`on-task-run-start.py` / `on-task-run-complete.py` one at a time).

So this script is the batch-mode counterpart to that per-task hook pair: the orchestrator
feeds it the *entire* `Workflow()` return value in one shot, after the graph run has already
finished, and it internally performs, for every entry in `results[]`, the same sequence of
`lib/project_database.py` calls that the existing granular hooks perform one task at a time
for `--team` runs:

    create_task_run -> start_task_run -> complete_task_run / update_task_run_status
                                       -> update_task_status   (the `tasks` table)

That last call (`update_task_status`) is the one gap in the existing hook set: neither
`on-task-run-start.py` nor `on-task-run-complete.py` ever touches `tasks.status` — only
`task_runs.status`. Team-mode runs get `tasks.status` set some other way outside these hooks
(the orchestrating skill calling `update_task_status` directly). Graph mode needs the same
thing, so this script does it explicitly, using the very method the v2 schema tests
(`skills/pm-db/tests/test_schema_v2.py`) already exercise.

It calls ONLY pre-existing `ProjectDatabase` methods — no new tables, no schema changes, no
parallel mechanism, and it does not touch `lib/project_database.py` itself.

DESIGN NOTE — why a single consuming script rather than per-task hook chaining:
`references/tracking.md` documents the existing convention of one hook call per lifecycle
event (start phase run, then per task: start/complete, then complete phase run). That
convention assumes the caller *has* individual lifecycle events to hook into. A finished
`--graph` run does not — it hands back one JSON blob covering every task at once. Asking the
orchestrator to hand-slice that blob into N separate `on-task-run-start.py` /
`on-task-run-complete.py` invocations would (a) still miss `tasks.status` entirely, per the
gap above, and (b) be strictly more shell/jq work than one call. A single script that loops
over `results[]` internally and performs the same underlying writes is the batch-shaped
equivalent of the granular hooks, not a competing mechanism.

Phase-run open/close is intentionally NOT duplicated here: `on-phase-run-start.py` and
`on-phase-run-complete.py` are already mode-agnostic (they only need
`phase_name`/`project_name` and `exit_code`/`summary`), so the orchestrator keeps calling
those two hooks unmodified, exactly as documented in `references/tracking.md`, once before
invoking the graph workflow and once after this script returns. Set `"complete_phase_run":
true` in the input (below) only if you want this script to do that final call for you in the
same breath, using totals/gate it already has in hand.

STATUS MAPPING (deliberate, not a bug):
`tasks.status`     CHECK ('pending','in-progress','completed','blocked','skipped')  -- no 'failed'
`task_runs.status` CHECK ('pending','in-progress','completed','failed','skipped')   -- no 'blocked'
Both CHECK constraints pre-date this script (see `migrations/001_initial_schema.sql`) and are
NOT to be changed (no migrations, per Task 12's constraints). A graph TASK_RESULT.status of
'failed' or 'blocked' therefore cannot land on an identical vocabulary word in both tables at
once; each is mapped to the nearest legal value in ITS OWN table:

  TASK_RESULT.status | task_runs.status (how)                  | tasks.status
  --------------------|------------------------------------------|-------------
  completed           | completed   (complete_task_run, exit 0)  | completed
  failed               | failed      (complete_task_run, exit 1)  | blocked   (no 'failed' member)
  blocked              | failed      (complete_task_run, exit 1)  | blocked   (no 'blocked' member)
  skipped              | skipped     (update_task_run_status)     | skipped

Input (JSON via stdin):
{
  "phase_run_id": 2,                 // required — already created via on-phase-run-start.py
  "assigned_agent": "graph",         // optional, default "graph"
  "graph_result": { ... },           // required — the exact Workflow() return value
  "complete_phase_run": false,       // optional, default false (see note above)
  "db_path": null                    // optional, test-only override of ~/.claude/projects.db
}

Output (JSON on stdout): summary of what was recorded, or {"error": ...} on stderr (exit 0
either way, matching the non-blocking convention of every other script in hooks/pm-db/).

Usage:
    echo '{"phase_run_id": 2, "graph_result": {...}}' \\
      | python3 skills/start-phase-execute/scripts/record_graph_run.py
"""
import sys
import json
from pathlib import Path

lib_path = Path.home() / ".claude" / "lib"
sys.path.insert(0, str(lib_path))

from project_database import ProjectDatabase  # noqa: E402

# TASK_RESULT.status -> task_runs.status handling.
# 'completed'/'failed' go through complete_task_run() (binary exit-code semantics).
# 'skipped' goes through update_task_run_status() directly — a skipped node never actually
# ran, so recording exit_code 0/1 via complete_task_run would misrepresent it.
# 'blocked' has no task_runs member, so it is folded into 'failed' (exit_code 1) — the
# nearest legal "did not succeed" state for a run record.
TASK_RUN_EXIT_CODE = {
    'completed': 0,
    'failed': 1,
    'blocked': 1,
}

# TASK_RESULT.status -> tasks.status. tasks.status has no 'failed' member, so 'failed' folds
# into 'blocked' — the nearest legal terminal non-success state at the task level.
TASK_STATUS = {
    'completed': 'completed',
    'failed': 'blocked',
    'blocked': 'blocked',
    'skipped': 'skipped',
}

VALID_RESULT_STATUSES = set(TASK_STATUS.keys())


def record_task_result(db, phase_run_id, task_lookup, result, assigned_agent):
    """Record one TASK_RESULT into task_runs + tasks. Returns a summary dict."""
    task_key = result.get('task_key')
    status = result.get('status')

    task = task_lookup.get(task_key)
    if not task:
        return {"task_key": task_key, "status": status, "error": f"task_key '{task_key}' not found in plan"}

    if status not in VALID_RESULT_STATUSES:
        return {"task_key": task_key, "status": status, "error": f"unrecognized status '{status}'"}

    task_run_id = db.create_task_run(
        phase_run_id=phase_run_id,
        task_id=task['id'],
        assigned_agent=assigned_agent,
    )
    db.start_task_run(task_run_id)

    if status == 'skipped':
        db.update_task_run_status(task_run_id, 'skipped')
        task_run_status = 'skipped'
    else:
        exit_code = TASK_RUN_EXIT_CODE[status]
        db.complete_task_run(task_run_id, exit_code)
        task_run_status = 'completed' if exit_code == 0 else 'failed'

    task_status = TASK_STATUS[status]
    db.update_task_status(task['id'], task_status)

    return {
        "task_key": task_key,
        "task_id": task['id'],
        "task_run_id": task_run_id,
        "graph_status": status,
        "task_run_status": task_run_status,
        "task_status": task_status,
    }


def record_gate(db, phase_run_id, gate):
    """Record the graph run's gate verdict as a quality_gates row. Returns a summary dict."""
    if not gate:
        return None

    if not gate.get('ran'):
        status = 'skipped'
        summary = gate.get('skipped_reason') or gate.get('reasoning') or 'graph gate did not run'
    else:
        status = 'failed' if gate.get('refuted', True) else 'passed'
        summary = gate.get('reasoning') or ''
        extras = []
        if gate.get('lens'):
            extras.append(f"lens={gate['lens']}")
        if gate.get('confidence'):
            extras.append(f"confidence={gate['confidence']}")
        if extras:
            summary = f"{summary} [{', '.join(extras)}]".strip()

    gate_id = db.add_quality_gate(
        phase_run_id=phase_run_id,
        gate_type='graph_verification',
        status=status,
        result_summary=summary,
        checked_by='graph:gate',
    )
    return {"gate_id": gate_id, "status": status}


def build_phase_run_summary(graph_result, gate_result):
    totals = graph_result.get('totals') or {}
    return (
        f"graph run: {totals.get('completed', 0)}/{totals.get('tasks', 0)} completed, "
        f"{totals.get('failed', 0)} failed, {totals.get('blocked', 0)} blocked, "
        f"{totals.get('skipped', 0)} skipped, {totals.get('escalated', 0)} escalated; "
        f"gate={gate_result['status'] if gate_result else 'n/a'}"
    )


def main():
    payload = json.load(sys.stdin)

    phase_run_id = payload.get('phase_run_id')
    assigned_agent = payload.get('assigned_agent', 'graph')
    graph_result = payload.get('graph_result')
    also_complete_phase_run = payload.get('complete_phase_run', False)
    db_path = payload.get('db_path')  # test-only override; production always uses default

    if phase_run_id is None:
        error = {"error": "phase_run_id is required (create it via on-phase-run-start.py first, same as --team)"}
        print(json.dumps(error), file=sys.stderr)
        return error

    if not graph_result or 'results' not in graph_result:
        error = {"error": "graph_result.results is required (the Workflow() return value)"}
        print(json.dumps(error), file=sys.stderr)
        return error

    db = ProjectDatabase(db_path=db_path) if db_path else ProjectDatabase()

    try:
        run = db.get_phase_run(phase_run_id)
        if not run:
            error = {"error": f"Phase run {phase_run_id} not found"}
            print(json.dumps(error), file=sys.stderr)
            return error

        tasks = db.list_tasks(run['plan_id'])
        task_lookup = {t['task_key']: t for t in tasks}

        task_results = [
            record_task_result(db, phase_run_id, task_lookup, r, assigned_agent)
            for r in graph_result.get('results', [])
        ]

        gate_result = record_gate(db, phase_run_id, graph_result.get('gate'))

        result = {
            "phase_run_id": phase_run_id,
            "mode": "graph",
            "tasks_recorded": len(task_results),
            "task_results": task_results,
            "gate": gate_result,
            "totals": graph_result.get('totals'),
            "partial_success": graph_result.get('partial_success'),
        }

        if also_complete_phase_run:
            totals = graph_result.get('totals') or {}
            partial = graph_result.get('partial_success', False)
            gate = graph_result.get('gate') or {}
            gate_failed = bool(gate.get('ran')) and gate.get('refuted', True)
            exit_code = 1 if (partial or gate_failed) else 0
            summary = build_phase_run_summary(graph_result, gate_result)
            db.complete_phase_run(phase_run_id, exit_code, summary)
            result['phase_run_completed'] = {"exit_code": exit_code, "summary": summary}

        print(json.dumps(result))
        return result

    except Exception as e:
        error = {"error": str(e)}
        print(json.dumps(error), file=sys.stderr)
        return error
    finally:
        db.close()


if __name__ == "__main__":
    main()
