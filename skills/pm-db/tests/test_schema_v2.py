#!/usr/bin/env python3
"""
Schema conformance test for PM-DB v2.

Builds a throwaway database from migrations/*.sql, then exercises every public method of
lib/project_database.py against it. Any missing table, missing column, or wrong constraint
surfaces as a sqlite3 error, so this pins the schema to its only real consumer.

Unlike the other suites in this directory, this one targets the current v2 API
(phases / phase_plans / phase_runs) rather than the retired v1 API (specs / jobs).

Usage:
    python3 skills/pm-db/tests/test_schema_v2.py
"""
import sqlite3
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(REPO / "lib"))
from project_database import ProjectDatabase  # noqa: E402

failures = []
checks = 0


def check(label, fn):
    """Run fn, record pass/fail."""
    global checks
    checks += 1
    try:
        result = fn()
        print(f"  ok    {label}")
        return result
    except Exception as e:
        failures.append((label, f"{type(e).__name__}: {e}"))
        print(f"  FAIL  {label}\n          {type(e).__name__}: {e}")
        return None


def build_db(path):
    conn = sqlite3.connect(path)
    for sql_file in sorted((REPO / "migrations").glob("*.sql")):
        conn.executescript(sql_file.read_text())
    conn.close()


tmpdir = tempfile.mkdtemp()
db_path = str(Path(tmpdir) / "test.db")
build_db(db_path)

db = ProjectDatabase(db_path=db_path)

print("\n== projects ==")
pid = check("create_project", lambda: db.create_project("proj-a", "/tmp/proj-a", "desc"))
check("get_project", lambda: db.get_project(pid))
check("get_project_by_name", lambda: db.get_project_by_name("proj-a"))
check("list_projects", lambda: db.list_projects())

print("\n== phases ==")
ph = check("create_phase", lambda: db.create_phase(pid, "feature-auth", "feature",
                                                   "job-queue/feature-auth",
                                                   "planning/feature-auth",
                                                   "auth work", "planning"))
check("update_phase_status", lambda: db.update_phase_status(ph, "in-progress"))
check("get_phase", lambda: db.get_phase(ph))
check("list_phases (project filter)", lambda: db.list_phases(project_id=pid))
check("list_phases (status filter)", lambda: db.list_phases(status="in-progress"))

print("\n== phase plans ==")
plan = check("create_phase_plan (auto revision)",
             lambda: db.create_phase_plan(ph, "wave-based breakdown"))
plan2 = check("create_phase_plan (explicit revision)",
              lambda: db.create_phase_plan(ph, "revised", revision=2))
check("approve_phase_plan", lambda: db.approve_phase_plan(plan, "tech-lead"))
check("get_phase_plan", lambda: db.get_phase_plan(plan))
check("list_phase_plans", lambda: db.list_phase_plans(ph))

print("\n== plan documents ==")
doc = check("add_plan_document", lambda: db.add_plan_document(plan, "frd", "FRD",
                                                              "# Requirements", "docs/frd.md"))
check("update_plan_document", lambda: db.update_plan_document(doc, "# Requirements v2"))
check("get_plan_documents", lambda: db.get_plan_documents(plan))
check("get_plan_document", lambda: db.get_plan_document(plan, "frd"))

print("\n== tasks ==")
t1 = check("create_task", lambda: db.create_task(plan, "1.0", "Setup middleware",
                                                 "wire it up", 1, 1, "high", "medium", "1"))
t2 = check("create_task (wave 2)", lambda: db.create_task(plan, "2.1a", "Add tests",
                                                          "cover it", 2, 2, "medium",
                                                          "large", "2"))
check("update_task_status", lambda: db.update_task_status(t1, "completed"))
check("get_task", lambda: db.get_task(t1))
check("list_tasks", lambda: db.list_tasks(plan))
check("list_tasks (sub_phase)", lambda: db.list_tasks(plan, sub_phase="2"))
check("get_tasks_by_wave", lambda: db.get_tasks_by_wave(plan, 2))
check("get_tasks_by_sub_phase", lambda: db.get_tasks_by_sub_phase(plan, "1"))

print("\n== task dependencies ==")
check("add_task_dependency", lambda: db.add_task_dependency(t2, t1, "blocks"))
check("get_task_dependencies", lambda: db.get_task_dependencies(t2))
check("get_dependency_graph", lambda: db.get_dependency_graph(plan))

print("\n== phase runs ==")
run = check("create_phase_run", lambda: db.create_phase_run(ph, plan, "backend-agent"))
run2 = check("create_phase_run (2nd -> run_number 2)",
             lambda: db.create_phase_run(ph, plan, "backend-agent"))
check("start_phase_run", lambda: db.start_phase_run(run))
check("complete_phase_run", lambda: db.complete_phase_run(run, 0, "all good"))
check("update_phase_run_status", lambda: db.update_phase_run_status(run2, "cancelled"))
check("get_phase_run", lambda: db.get_phase_run(run))
check("list_phase_runs", lambda: db.list_phase_runs(phase_id=ph))
check("list_phase_runs (status)", lambda: db.list_phase_runs(status="completed"))


def check_duration():
    row = db.get_phase_run(run)
    if "duration_seconds" not in row.keys():
        raise AssertionError("duration_seconds column absent")
    if row["duration_seconds"] is None:
        raise AssertionError("duration_seconds not derived after completion")
    return row["duration_seconds"]


check("phase_runs.duration_seconds derived", check_duration)

print("\n== task runs ==")
tr = check("create_task_run", lambda: db.create_task_run(run, t1, "backend-agent"))
check("start_task_run", lambda: db.start_task_run(tr))
check("complete_task_run", lambda: db.complete_task_run(tr, 0))
check("update_task_run_status (+reassign)",
      lambda: db.update_task_run_status(tr, "completed", "qa-engineer"))
check("get_task_run", lambda: db.get_task_run(tr))
check("list_task_runs", lambda: db.list_task_runs(phase_run_id=run))
check("list_task_runs (agent)", lambda: db.list_task_runs(assigned_agent="qa-engineer"))
check("get_task_run_history", lambda: db.get_task_run_history(t1))
check("get_agent_workload", lambda: db.get_agent_workload("qa-engineer"))

print("\n== task updates ==")
check("add_task_update", lambda: db.add_task_update(tr, "progress", "halfway", "src/a.py"))
check("get_task_updates", lambda: db.get_task_updates(tr))

print("\n== quality gates ==")
gate = check("add_quality_gate", lambda: db.add_quality_gate(run, "testing", "pending",
                                                             None, "qa-engineer"))
check("update_quality_gate", lambda: db.update_quality_gate(gate, "passed", "42 tests"))
check("get_quality_gates", lambda: db.get_quality_gates(run))

print("\n== code reviews ==")
check("add_code_review", lambda: db.add_code_review(run, "code-reviewer", "LGTM",
                                                    "passed", ["none"], ["src/a.py"]))
check("get_code_reviews", lambda: db.get_code_reviews(run))

print("\n== run artifacts ==")
check("add_run_artifact", lambda: db.add_run_artifact(run, "log", "run.log",
                                                      "logs/run.log", 2048))
check("get_run_artifacts", lambda: db.get_run_artifacts(run))

print("\n== metrics & reporting ==")
check("get_phase_metrics (creates row)", lambda: db.get_phase_metrics(ph))
check("get_phase_metrics (recalc)", lambda: db.get_phase_metrics(ph))
check("generate_phase_dashboard", lambda: db.generate_phase_dashboard(ph))
check("get_phase_timeline", lambda: db.get_phase_timeline(ph))


# Empty phase: exercises the SUM()->NULL path through phase_metrics
def metrics_empty_phase():
    empty = db.create_phase(pid, "empty-phase")
    return db.get_phase_metrics(empty)


check("get_phase_metrics (no runs/tasks -> NULL aggregates)", metrics_empty_phase)

print("\n== legacy specs ==")


def insert_legacy():
    db.conn.execute(
        """
        INSERT INTO specs_legacy (project_id, name, description, status,
                                  frd_content, frs_content, gs_content, tr_content,
                                  task_list_content)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (pid, "legacy-feature", "old spec", "draft", "# FRD", "# FRS", "# GS", "# TR",
         "# Tasks")
    )
    db.conn.commit()
    return db.conn.execute("SELECT MAX(id) FROM specs_legacy").fetchone()[0]


spec_id = check("insert specs_legacy row", insert_legacy)
check("list_legacy_specs", lambda: db.list_legacy_specs())
check("migrate_spec_to_phase", lambda: db.migrate_spec_to_phase(spec_id))

print("\n== file cache ==")
check("calculate_file_hash", lambda: db.calculate_file_hash("hello"))
check("cache_file (insert)", lambda: db.cache_file("docs/a.md", "content A",
                                                   "markdown", "high"))
check("cache_file (same content)", lambda: db.cache_file("docs/a.md", "content A"))
check("cache_file (changed content)", lambda: db.cache_file("docs/a.md", "content B"))
check("get_cached_file", lambda: db.get_cached_file("docs/a.md"))
check("update_file_access (hit)", lambda: db.update_file_access("docs/a.md", True))
check("update_file_access (miss)", lambda: db.update_file_access("docs/a.md", False))
check("invalidate_cache", lambda: db.invalidate_cache("docs/a.md"))

print("\n== cache statistics ==")
check("update_cache_statistics (insert)",
      lambda: db.update_cache_statistics("2026-08-03", None, 10, 7, 3, 5000, 1.25))
check("update_cache_statistics (update)",
      lambda: db.update_cache_statistics("2026-08-03", None, 20, 15, 5, 9000, 1.10))
check("update_cache_statistics (per-file)",
      lambda: db.update_cache_statistics("2026-08-03", "docs/a.md", 4, 3, 1, 800, 0.9))
check("get_cache_stats (global)", lambda: db.get_cache_stats("2026-08-03"))
check("get_cache_stats (per-file)", lambda: db.get_cache_stats("2026-08-03", "docs/a.md"))

print("\n== agent invocations ==")
inv = check("create_agent_invocation",
            lambda: db.create_agent_invocation("nextjs-backend-developer", "implementation",
                                               run, tr, None, {"model": "opus"}))
child = check("create_agent_invocation (nested)",
              lambda: db.create_agent_invocation("qa-engineer", "testing",
                                                 parent_invocation_id=inv))
check("log_file_read (hit)", lambda: db.log_file_read(inv, "src/a.py", "hit", 4096))
check("log_file_read (miss)", lambda: db.log_file_read(inv, "src/b.py", "miss", 8192))
check("get_agent_file_reads", lambda: db.get_agent_file_reads(inv))
check("complete_agent_invocation", lambda: db.complete_agent_invocation(inv, "completed",
                                                                       None, "done"))
check("get_agent_invocation", lambda: db.get_agent_invocation(inv))
check("list_agent_invocations", lambda: db.list_agent_invocations())
check("list_agent_invocations (filters)",
      lambda: db.list_agent_invocations(agent_name="qa-engineer", status="in-progress"))
check("get_agent_metrics", lambda: db.get_agent_metrics())
check("get_agent_metrics (filtered)",
      lambda: db.get_agent_metrics(agent_name="qa-engineer", start_date="2020-01-01",
                                   end_date="2030-01-01"))

print("\n== checklists ==")
cl = check("create_checklist", lambda: db.create_checklist(child, "review-checklist", 3,
                                                           "code-review", 1))
items = check("create_checklist_items", lambda: db.create_checklist_items(cl, [
    {"description": "No secrets committed", "item_order": 1, "item_key": "sec-1",
     "category": "security", "priority": "critical", "verification_type": "automated"},
    {"description": "Tests pass", "item_order": 2},
    {"description": "Docs updated", "item_order": 3},
]))
check("update_checklist_item (in-progress)",
      lambda: db.update_checklist_item(items[0], "in-progress", "looking"))
check("update_checklist_item (completed)",
      lambda: db.update_checklist_item(items[0], "completed", "clean"))
check("get_checklist_progress", lambda: db.get_checklist_progress(cl))
check("get_checklist (with items)", lambda: db.get_checklist(cl))


def check_rollup():
    row = db.get_checklist_progress(cl)
    if row["completed_items"] != 1:
        raise AssertionError(f"completed_items={row['completed_items']}, expected 1")
    expected = round(1 / 3 * 100, 2)
    if abs(row["completion_percent"] - expected) > 0.01:
        raise AssertionError(
            f"completion_percent={row['completion_percent']}, expected {expected}")
    return row["completion_percent"]


check("checklist progress rollup (1/3 = 33.33%)", check_rollup)
check("complete_checklist", lambda: db.complete_checklist(cl, "partial"))

print("\n== checklist verifications ==")
check("add_checklist_verification",
      lambda: db.add_checklist_verification(items[0], "passed", "automated",
                                            "security-auditor", "gitleaks clean",
                                            "logs/gitleaks.txt", gate))
check("get_checklist_verifications", lambda: db.get_checklist_verifications(items[0]))

print("\n== checklist templates ==")
check("create_checklist_template",
      lambda: db.create_checklist_template("code-review", "code-reviewer",
                                           [{"description": "check X", "item_order": 1}],
                                           "standard review", 1))
check("create_checklist_template (v2)",
      lambda: db.create_checklist_template("code-review", "code-reviewer",
                                           [{"description": "check Y", "item_order": 1}],
                                           "revised", 2))
check("get_checklist_template (latest)", lambda: db.get_checklist_template("code-review"))
check("get_checklist_template (v1)", lambda: db.get_checklist_template("code-review", 1))
check("list_checklist_templates", lambda: db.list_checklist_templates())
check("list_checklist_templates (agent_type)",
      lambda: db.list_checklist_templates(agent_type="code-reviewer"))

print("\n== constraint behaviour ==")


def fk_enforced():
    try:
        db.conn.execute("INSERT INTO phases (project_id, name) VALUES (99999, 'orphan')")
        db.conn.commit()
    except sqlite3.IntegrityError:
        db.conn.rollback()
        return True
    raise AssertionError("foreign key on phases.project_id was not enforced")


check("FK enforcement (phases.project_id)", fk_enforced)


def cascade_works():
    p = db.create_project("cascade-test", "/tmp/cascade")
    x = db.create_phase(p, "doomed")
    db.conn.execute("DELETE FROM projects WHERE id = ?", (p,))
    db.conn.commit()
    if db.get_phase(x) is not None:
        raise AssertionError("ON DELETE CASCADE did not remove child phase")
    return True


check("ON DELETE CASCADE (projects -> phases)", cascade_works)


def unique_project_name():
    try:
        db.create_project("proj-a", "/tmp/dup")
    except sqlite3.IntegrityError:
        return True
    raise AssertionError("duplicate project name was allowed")


check("UNIQUE project name (documented IntegrityError)", unique_project_name)


def status_check_rejects():
    try:
        db.conn.execute("INSERT INTO tasks (phase_plan_id, task_key, name, status) "
                        "VALUES (?, 'x', 'bad', 'nonsense-status')", (plan,))
        db.conn.commit()
    except sqlite3.IntegrityError:
        db.conn.rollback()
        return True
    raise AssertionError("tasks.status CHECK did not reject an invalid status")


check("CHECK constraint (tasks.status)", status_check_rejects)

db.close()

print("\n" + "=" * 62)
if failures:
    print(f"FAILED: {len(failures)} of {checks} checks")
    for label, err in failures:
        print(f"  - {label}: {err}")
    sys.exit(1)
print(f"All {checks} checks passed against the reconstructed schema.")
