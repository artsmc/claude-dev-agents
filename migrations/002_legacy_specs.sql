-- Migration 002: Legacy spec table
-- Date: 2026-08-03
-- Purpose: Support the v1 -> v2 migration helpers in lib/project_database.py.
--
-- migrate_spec_to_phase() and list_legacy_specs() read specs_legacy. Column set is taken
-- from migrate_spec_to_phase(), which reads project_id, name, description, status and the
-- five *_content document fields. `status` feeds straight into create_phase(), so it must
-- hold a valid phase status.

BEGIN TRANSACTION;

CREATE TABLE specs_legacy (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'planning', 'approved', 'in-progress', 'completed', 'archived')),
    frd_content TEXT,
    frs_content TEXT,
    gs_content TEXT,
    tr_content TEXT,
    task_list_content TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE INDEX idx_specs_legacy_project_id ON specs_legacy(project_id);
CREATE INDEX idx_specs_legacy_created_at ON specs_legacy(created_at);

INSERT INTO schema_version (version, description, applied_at)
VALUES (2, 'Add specs_legacy for v1 spec migration helpers', datetime('now'));

COMMIT;
