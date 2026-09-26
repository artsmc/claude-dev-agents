-- Migration 001: PM-DB v2 initial schema
-- Date: 2026-08-03
-- Purpose: Core phase-based execution tracking schema.
--
-- Reconstructed from lib/project_database.py (the only consumer of this schema),
-- the required-table list in skills/pm-db/scripts/init_db.py:verify_schema(), and the
-- documented `.tables` output in README.md. Conventions follow
-- skills/pm-db/references/DEVELOPMENT.md: INTEGER PRIMARY KEY AUTOINCREMENT ids,
-- TEXT timestamps defaulting to datetime('now'), FKs with ON DELETE CASCADE,
-- idx_<table>_<column> index names.
--
-- CHECK constraints are applied only to columns the Python layer already validates
-- (its valid_statuses lists), so the database rejects exactly what the API rejects and
-- nothing more.

BEGIN TRANSACTION;

-- ==================== SCHEMA VERSIONING ====================

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    description TEXT NOT NULL,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ==================== PROJECTS ====================

CREATE TABLE projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    filesystem_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_projects_name ON projects(name);
CREATE INDEX idx_projects_created_at ON projects(created_at);

-- ==================== PHASES ====================

CREATE TABLE phases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    phase_type TEXT NOT NULL DEFAULT 'feature',
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'planning', 'approved', 'in-progress', 'completed', 'archived')),
    job_queue_rel_path TEXT,
    planning_rel_path TEXT,
    approved_plan_id INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (approved_plan_id) REFERENCES phase_plans(id) ON DELETE SET NULL
);

CREATE INDEX idx_phases_project_id ON phases(project_id);
CREATE INDEX idx_phases_status ON phases(status);
CREATE INDEX idx_phases_created_at ON phases(created_at);

-- ==================== PHASE PLANS (versioned planning) ====================

CREATE TABLE phase_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_id INTEGER NOT NULL,
    revision INTEGER NOT NULL,
    planning_approach TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    approved_by TEXT,
    approved_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_id) REFERENCES phases(id) ON DELETE CASCADE,
    UNIQUE (phase_id, revision)
);

CREATE INDEX idx_phase_plans_phase_id ON phase_plans(phase_id);
CREATE INDEX idx_phase_plans_status ON phase_plans(status);

-- ==================== PLAN DOCUMENTS (FRD/FRS/GS/TR/task-list) ====================

CREATE TABLE plan_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_plan_id INTEGER NOT NULL,
    doc_type TEXT NOT NULL,
    doc_name TEXT NOT NULL,
    content TEXT,
    file_path TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_plan_id) REFERENCES phase_plans(id) ON DELETE CASCADE
);

CREATE INDEX idx_plan_documents_phase_plan_id ON plan_documents(phase_plan_id);
CREATE INDEX idx_plan_documents_doc_type ON plan_documents(doc_type);

-- ==================== TASKS ====================

CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_plan_id INTEGER NOT NULL,
    task_key TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    execution_order INTEGER NOT NULL DEFAULT 0,
    wave INTEGER NOT NULL DEFAULT 1,
    priority TEXT NOT NULL DEFAULT 'medium',
    difficulty TEXT NOT NULL DEFAULT 'medium',
    sub_phase TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'in-progress', 'completed', 'blocked', 'skipped')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_plan_id) REFERENCES phase_plans(id) ON DELETE CASCADE
);

CREATE INDEX idx_tasks_phase_plan_id ON tasks(phase_plan_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_wave ON tasks(wave);
CREATE INDEX idx_tasks_sub_phase ON tasks(sub_phase);
CREATE INDEX idx_tasks_execution_order ON tasks(execution_order);

-- ==================== TASK DEPENDENCIES ====================

CREATE TABLE task_dependencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    depends_on_task_id INTEGER NOT NULL,
    dependency_type TEXT NOT NULL DEFAULT 'blocks',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (depends_on_task_id) REFERENCES tasks(id) ON DELETE CASCADE
);

CREATE INDEX idx_task_dependencies_task_id ON task_dependencies(task_id);
CREATE INDEX idx_task_dependencies_depends_on_task_id ON task_dependencies(depends_on_task_id);

-- ==================== PHASE RUNS (execution instances) ====================
-- duration_seconds is derived rather than stored: get_phase_metrics() reads it but no
-- code path ever writes it.

CREATE TABLE phase_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_id INTEGER NOT NULL,
    plan_id INTEGER NOT NULL,
    run_number INTEGER NOT NULL,
    assigned_agent TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'in-progress', 'completed', 'failed', 'cancelled')),
    exit_code INTEGER,
    summary TEXT,
    started_at TEXT,
    completed_at TEXT,
    duration_seconds INTEGER GENERATED ALWAYS AS (
        CAST(ROUND((julianday(completed_at) - julianday(started_at)) * 86400.0) AS INTEGER)
    ) VIRTUAL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_id) REFERENCES phases(id) ON DELETE CASCADE,
    FOREIGN KEY (plan_id) REFERENCES phase_plans(id) ON DELETE CASCADE,
    UNIQUE (phase_id, run_number)
);

CREATE INDEX idx_phase_runs_phase_id ON phase_runs(phase_id);
CREATE INDEX idx_phase_runs_plan_id ON phase_runs(plan_id);
CREATE INDEX idx_phase_runs_status ON phase_runs(status);
CREATE INDEX idx_phase_runs_created_at ON phase_runs(created_at);

-- ==================== TASK RUNS ====================

CREATE TABLE task_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_run_id INTEGER NOT NULL,
    task_id INTEGER NOT NULL,
    assigned_agent TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'in-progress', 'completed', 'failed', 'skipped')),
    exit_code INTEGER,
    started_at TEXT,
    completed_at TEXT,
    duration_seconds INTEGER GENERATED ALWAYS AS (
        CAST(ROUND((julianday(completed_at) - julianday(started_at)) * 86400.0) AS INTEGER)
    ) VIRTUAL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_run_id) REFERENCES phase_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
);

CREATE INDEX idx_task_runs_phase_run_id ON task_runs(phase_run_id);
CREATE INDEX idx_task_runs_task_id ON task_runs(task_id);
CREATE INDEX idx_task_runs_assigned_agent ON task_runs(assigned_agent);
CREATE INDEX idx_task_runs_status ON task_runs(status);
CREATE INDEX idx_task_runs_created_at ON task_runs(created_at);

-- ==================== TASK UPDATES (progress notes) ====================

CREATE TABLE task_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_run_id INTEGER NOT NULL,
    update_type TEXT NOT NULL,
    content TEXT NOT NULL,
    file_path TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (task_run_id) REFERENCES task_runs(id) ON DELETE CASCADE
);

CREATE INDEX idx_task_updates_task_run_id ON task_updates(task_run_id);
CREATE INDEX idx_task_updates_created_at ON task_updates(created_at);

-- ==================== QUALITY GATES ====================

CREATE TABLE quality_gates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_run_id INTEGER NOT NULL,
    gate_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'passed', 'failed', 'skipped')),
    result_summary TEXT,
    checked_by TEXT,
    checked_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_run_id) REFERENCES phase_runs(id) ON DELETE CASCADE
);

CREATE INDEX idx_quality_gates_phase_run_id ON quality_gates(phase_run_id);
CREATE INDEX idx_quality_gates_status ON quality_gates(status);
CREATE INDEX idx_quality_gates_created_at ON quality_gates(created_at);

-- ==================== CODE REVIEWS ====================

CREATE TABLE code_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_run_id INTEGER NOT NULL,
    reviewer TEXT NOT NULL,
    status TEXT NOT NULL,
    comments TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_run_id) REFERENCES phase_runs(id) ON DELETE CASCADE
);

CREATE INDEX idx_code_reviews_phase_run_id ON code_reviews(phase_run_id);
CREATE INDEX idx_code_reviews_created_at ON code_reviews(created_at);

-- ==================== RUN ARTIFACTS ====================

CREATE TABLE run_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_run_id INTEGER NOT NULL,
    artifact_type TEXT NOT NULL,
    artifact_name TEXT NOT NULL,
    file_path TEXT,
    file_size_bytes INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_run_id) REFERENCES phase_runs(id) ON DELETE CASCADE
);

CREATE INDEX idx_run_artifacts_phase_run_id ON run_artifacts(phase_run_id);
CREATE INDEX idx_run_artifacts_artifact_type ON run_artifacts(artifact_type);
CREATE INDEX idx_run_artifacts_created_at ON run_artifacts(created_at);

-- ==================== PHASE METRICS ====================
-- One row per phase, recalculated by get_phase_metrics(). The aggregate columns stay
-- nullable on purpose: that recalculation writes SUM(...) results, which SQLite returns
-- as NULL when a phase has no runs, tasks, or gates yet.

CREATE TABLE phase_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_id INTEGER NOT NULL UNIQUE,
    total_runs INTEGER DEFAULT 0,
    successful_runs INTEGER DEFAULT 0,
    failed_runs INTEGER DEFAULT 0,
    avg_duration_seconds REAL,
    total_tasks INTEGER DEFAULT 0,
    completed_tasks INTEGER DEFAULT 0,
    blocked_tasks INTEGER DEFAULT 0,
    total_quality_gates INTEGER DEFAULT 0,
    passed_quality_gates INTEGER DEFAULT 0,
    last_calculated_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_id) REFERENCES phases(id) ON DELETE CASCADE
);

CREATE INDEX idx_phase_metrics_phase_id ON phase_metrics(phase_id);

-- ==================== AGENT ASSIGNMENTS ====================
-- Required by init_db.py:verify_schema() and listed in README.md, but no method in
-- lib/project_database.py touches it. The v1 API documented in references/API_REFERENCE.md
-- keyed it on job_id/task_id; v2 dropped the jobs table, so the equivalent v2 anchors
-- (phase_runs / task_runs) are used here. The CHECK mirrors the ValueError that the
-- documented assign_agent() raised when both anchors were omitted.

CREATE TABLE agent_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_type TEXT NOT NULL,
    phase_run_id INTEGER,
    task_run_id INTEGER,
    status TEXT NOT NULL DEFAULT 'assigned',
    exit_code INTEGER,
    assigned_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY (phase_run_id) REFERENCES phase_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (task_run_id) REFERENCES task_runs(id) ON DELETE CASCADE,
    CHECK (phase_run_id IS NOT NULL OR task_run_id IS NOT NULL)
);

CREATE INDEX idx_agent_assignments_phase_run_id ON agent_assignments(phase_run_id);
CREATE INDEX idx_agent_assignments_task_run_id ON agent_assignments(task_run_id);
CREATE INDEX idx_agent_assignments_agent_type ON agent_assignments(agent_type);
CREATE INDEX idx_agent_assignments_assigned_at ON agent_assignments(assigned_at);

-- ==================== EXECUTION LOGS ====================
-- Same provenance as agent_assignments: required by verify_schema(), unused by the
-- current Python layer, re-anchored from v1 job_id/task_id to v2 run ids.

CREATE TABLE execution_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_run_id INTEGER,
    task_run_id INTEGER,
    command TEXT NOT NULL,
    output TEXT,
    exit_code INTEGER,
    duration_ms INTEGER,
    executed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (phase_run_id) REFERENCES phase_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (task_run_id) REFERENCES task_runs(id) ON DELETE CASCADE
);

CREATE INDEX idx_execution_logs_phase_run_id ON execution_logs(phase_run_id);
CREATE INDEX idx_execution_logs_task_run_id ON execution_logs(task_run_id);
CREATE INDEX idx_execution_logs_executed_at ON execution_logs(executed_at);

-- ==================== VERSION ====================

INSERT INTO schema_version (version, description, applied_at)
VALUES (1, 'PM-DB v2 initial schema: projects, phases, plans, tasks, runs, gates, metrics', datetime('now'));

COMMIT;
