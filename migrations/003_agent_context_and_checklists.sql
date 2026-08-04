-- Migration 003: Agent context cache, invocation tracking, and checklists
-- Date: 2026-08-03
-- Purpose: Tables behind the "Advanced" API surface in lib/project_database.py.
--
-- Covers the file cache (cache_file/get_cached_file/update_file_access), cache statistics,
-- agent invocation + file-read tracking (get_agent_metrics), and the checklist system
-- including verifications and reusable templates.
--
-- Note on ordering: agent_invocations.checklist_id references checklists(id) while
-- checklists.invocation_id references agent_invocations(id). SQLite resolves foreign key
-- targets at DML time, not DDL time, so the forward reference is fine.

BEGIN TRANSACTION;

-- ==================== FILE CACHE ====================
-- file_path is UNIQUE because cache_file(), get_cached_file(), invalidate_cache(), and
-- update_file_access() all address rows by path alone.

CREATE TABLE cached_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT NOT NULL UNIQUE,
    content_hash TEXT NOT NULL,
    content TEXT,
    file_size_bytes INTEGER NOT NULL DEFAULT 0,
    file_type TEXT NOT NULL DEFAULT 'markdown',
    cache_priority TEXT NOT NULL DEFAULT 'normal',
    access_count INTEGER NOT NULL DEFAULT 0,
    hit_count INTEGER NOT NULL DEFAULT 0,
    miss_count INTEGER NOT NULL DEFAULT 0,
    last_accessed TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_cached_files_file_path ON cached_files(file_path);
CREATE INDEX idx_cached_files_content_hash ON cached_files(content_hash);
CREATE INDEX idx_cached_files_cache_priority ON cached_files(cache_priority);
CREATE INDEX idx_cached_files_last_accessed ON cached_files(last_accessed);

-- ==================== CACHE STATISTICS ====================
-- Keyed on (stat_date, file_path) where a NULL file_path means global stats for the day.

CREATE TABLE cache_statistics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stat_date TEXT NOT NULL,
    file_path TEXT,
    total_reads INTEGER NOT NULL DEFAULT 0,
    cache_hits INTEGER NOT NULL DEFAULT 0,
    cache_misses INTEGER NOT NULL DEFAULT 0,
    hit_rate_percent REAL NOT NULL DEFAULT 0.0,
    tokens_saved INTEGER NOT NULL DEFAULT 0,
    avg_lookup_time_ms REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX idx_cache_statistics_date_path ON cache_statistics(stat_date, file_path);
CREATE INDEX idx_cache_statistics_stat_date ON cache_statistics(stat_date);

-- ==================== AGENT INVOCATIONS ====================
-- The counter columns are NOT NULL DEFAULT 0 because get_agent_metrics() sums them in
-- Python without None-guards; duration_seconds is derived, like the run tables in 001.

CREATE TABLE agent_invocations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_name TEXT NOT NULL,
    purpose TEXT NOT NULL,
    phase_run_id INTEGER,
    task_run_id INTEGER,
    parent_invocation_id INTEGER,
    checklist_id INTEGER,
    metadata TEXT,
    status TEXT NOT NULL DEFAULT 'in-progress'
        CHECK (status IN ('in-progress', 'completed', 'failed', 'cancelled')),
    error_message TEXT,
    summary TEXT,
    total_files_read INTEGER NOT NULL DEFAULT 0,
    cache_hits INTEGER NOT NULL DEFAULT 0,
    cache_misses INTEGER NOT NULL DEFAULT 0,
    estimated_tokens_used INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    duration_seconds INTEGER GENERATED ALWAYS AS (
        CAST(ROUND((julianday(completed_at) - julianday(started_at)) * 86400.0) AS INTEGER)
    ) VIRTUAL,
    FOREIGN KEY (phase_run_id) REFERENCES phase_runs(id) ON DELETE SET NULL,
    FOREIGN KEY (task_run_id) REFERENCES task_runs(id) ON DELETE SET NULL,
    FOREIGN KEY (parent_invocation_id) REFERENCES agent_invocations(id) ON DELETE SET NULL,
    FOREIGN KEY (checklist_id) REFERENCES checklists(id) ON DELETE SET NULL
);

CREATE INDEX idx_agent_invocations_agent_name ON agent_invocations(agent_name);
CREATE INDEX idx_agent_invocations_status ON agent_invocations(status);
CREATE INDEX idx_agent_invocations_phase_run_id ON agent_invocations(phase_run_id);
CREATE INDEX idx_agent_invocations_task_run_id ON agent_invocations(task_run_id);
CREATE INDEX idx_agent_invocations_parent_invocation_id ON agent_invocations(parent_invocation_id);
CREATE INDEX idx_agent_invocations_started_at ON agent_invocations(started_at);

-- ==================== AGENT FILE READS ====================

CREATE TABLE agent_file_reads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invocation_id INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    cache_status TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL DEFAULT 0,
    estimated_tokens INTEGER NOT NULL DEFAULT 0,
    read_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (invocation_id) REFERENCES agent_invocations(id) ON DELETE CASCADE
);

CREATE INDEX idx_agent_file_reads_invocation_id ON agent_file_reads(invocation_id);
CREATE INDEX idx_agent_file_reads_file_path ON agent_file_reads(file_path);
CREATE INDEX idx_agent_file_reads_read_at ON agent_file_reads(read_at);

-- ==================== CHECKLISTS ====================
-- get_checklist_progress() promises completed_items and completion_percent, but no Python
-- code path writes them, so triggers below keep them in sync with checklist_items.

CREATE TABLE checklists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invocation_id INTEGER NOT NULL,
    checklist_name TEXT NOT NULL,
    template_name TEXT,
    template_version INTEGER,
    total_items INTEGER NOT NULL DEFAULT 0,
    completed_items INTEGER NOT NULL DEFAULT 0,
    completion_percent REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'in-progress'
        CHECK (status IN ('in-progress', 'completed', 'partial', 'failed')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY (invocation_id) REFERENCES agent_invocations(id) ON DELETE CASCADE
);

CREATE INDEX idx_checklists_invocation_id ON checklists(invocation_id);
CREATE INDEX idx_checklists_status ON checklists(status);

-- ==================== CHECKLIST ITEMS ====================

CREATE TABLE checklist_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    checklist_id INTEGER NOT NULL,
    item_order INTEGER NOT NULL,
    item_key TEXT,
    description TEXT NOT NULL,
    category TEXT,
    priority TEXT DEFAULT 'medium',
    verification_type TEXT DEFAULT 'manual',
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'in-progress', 'completed', 'failed', 'skipped')),
    notes TEXT,
    started_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (checklist_id) REFERENCES checklists(id) ON DELETE CASCADE
);

CREATE INDEX idx_checklist_items_checklist_id ON checklist_items(checklist_id);
CREATE INDEX idx_checklist_items_status ON checklist_items(status);
CREATE INDEX idx_checklist_items_item_order ON checklist_items(item_order);

-- Progress rollup. The denominator is max(declared total_items, actual item count) so a
-- caller-declared total is honoured while percentages can never exceed 100.

CREATE TRIGGER trg_checklist_items_progress_insert
AFTER INSERT ON checklist_items
BEGIN
    UPDATE checklists
    SET completed_items = (
            SELECT COUNT(*) FROM checklist_items
            WHERE checklist_id = NEW.checklist_id AND status = 'completed'
        ),
        completion_percent = COALESCE(ROUND(
            (SELECT COUNT(*) FROM checklist_items
             WHERE checklist_id = NEW.checklist_id AND status = 'completed') * 100.0
            / NULLIF(MAX(total_items, (
                SELECT COUNT(*) FROM checklist_items WHERE checklist_id = NEW.checklist_id
            )), 0), 2), 0.0)
    WHERE id = NEW.checklist_id;
END;

CREATE TRIGGER trg_checklist_items_progress_update
AFTER UPDATE OF status ON checklist_items
BEGIN
    UPDATE checklists
    SET completed_items = (
            SELECT COUNT(*) FROM checklist_items
            WHERE checklist_id = NEW.checklist_id AND status = 'completed'
        ),
        completion_percent = COALESCE(ROUND(
            (SELECT COUNT(*) FROM checklist_items
             WHERE checklist_id = NEW.checklist_id AND status = 'completed') * 100.0
            / NULLIF(MAX(total_items, (
                SELECT COUNT(*) FROM checklist_items WHERE checklist_id = NEW.checklist_id
            )), 0), 2), 0.0)
    WHERE id = NEW.checklist_id;
END;

CREATE TRIGGER trg_checklist_items_progress_delete
AFTER DELETE ON checklist_items
BEGIN
    UPDATE checklists
    SET completed_items = (
            SELECT COUNT(*) FROM checklist_items
            WHERE checklist_id = OLD.checklist_id AND status = 'completed'
        ),
        completion_percent = COALESCE(ROUND(
            (SELECT COUNT(*) FROM checklist_items
             WHERE checklist_id = OLD.checklist_id AND status = 'completed') * 100.0
            / NULLIF(MAX(total_items, (
                SELECT COUNT(*) FROM checklist_items WHERE checklist_id = OLD.checklist_id
            )), 0), 2), 0.0)
    WHERE id = OLD.checklist_id;
END;

-- ==================== CHECKLIST VERIFICATIONS ====================

CREATE TABLE checklist_verifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    checklist_item_id INTEGER NOT NULL,
    result TEXT NOT NULL,
    verification_method TEXT NOT NULL,
    verified_by TEXT NOT NULL,
    evidence_text TEXT,
    evidence_file_path TEXT,
    quality_gate_id INTEGER,
    verified_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (checklist_item_id) REFERENCES checklist_items(id) ON DELETE CASCADE,
    FOREIGN KEY (quality_gate_id) REFERENCES quality_gates(id) ON DELETE SET NULL
);

CREATE INDEX idx_checklist_verifications_checklist_item_id
    ON checklist_verifications(checklist_item_id);
CREATE INDEX idx_checklist_verifications_quality_gate_id
    ON checklist_verifications(quality_gate_id);
CREATE INDEX idx_checklist_verifications_verified_at
    ON checklist_verifications(verified_at);

-- ==================== CHECKLIST TEMPLATES ====================
-- `items` holds a JSON array; get_checklist_template()/list_checklist_templates() json.loads
-- it, so it must never be NULL. Lookups are by (name, version) filtered on is_active.

CREATE TABLE checklist_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    agent_type TEXT NOT NULL,
    description TEXT,
    items TEXT NOT NULL,
    total_items INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (name, version)
);

CREATE INDEX idx_checklist_templates_name ON checklist_templates(name);
CREATE INDEX idx_checklist_templates_agent_type ON checklist_templates(agent_type);
CREATE INDEX idx_checklist_templates_is_active ON checklist_templates(is_active);

INSERT INTO schema_version (version, description, applied_at)
VALUES (3, 'Add file cache, cache statistics, agent invocation tracking, and checklists', datetime('now'));

COMMIT;
