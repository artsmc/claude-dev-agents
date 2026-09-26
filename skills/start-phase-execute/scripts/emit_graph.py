#!/usr/bin/env python3
"""
emit_graph.py - Extract a task DAG (nodes + edges) as JSON.

Two input modes, selected by exactly one of:
  --plan-id N        Read the DAG from PM-DB (lib/project_database.py).
  --task-list PATH   Parse a team-mode markdown task list (the
                      "## Task N:" contract documented in
                      skills/start-phase-execute/references/team-mode-examples.md
                      and docs/team-skills-implementation-guide.md).

Both modes emit the identical JSON shape on stdout:

    {
      "tasks": [
        {
          "task_key": str,
          "name": str,
          "depends_on": [str, ...],
          "wave": int,
          "priority": str | null,
          "difficulty": str | null,
          "agent_type": str | null,
          "estimated_time": number | null
        },
        ...
      ],
      "edges": [
        {"from": str, "to": str, "type": str},
        ...
      ]
    }

Fields that a given source cannot supply are emitted as `null` rather than
omitted, so downstream consumers (e.g. a Workflow `args` payload) can rely on
a fixed schema regardless of which mode produced it:
  - PM-DB's `tasks` table (migrations/001_initial_schema.sql) has no
    `agent_type` or `estimated_time` columns -> those are always null in
    --plan-id mode.
  - The markdown contract has no `priority` or `difficulty` fields -> those
    are always null in --task-list mode.

Edge direction mirrors PM-DB's `get_dependency_graph()` convention exactly:
`{"from": prerequisite_task_key, "to": dependent_task_key}` -- i.e. `from`
must complete before `to`. This script never inverts that direction, in
either mode.

Waves are always recomputed here (never trusted verbatim from a stored
`wave` column) by leveling the dependency graph, mirroring team mode's
`createWaves()` algorithm byte-for-byte in spirit: repeatedly take every
task whose dependencies are all satisfied as the next wave; if no task
qualifies while tasks remain, the graph has a cycle. This both guarantees
wave numbers are consistent with the edges reported here and gives the
required cycle-detection behavior identically in both modes.

Deliberately does not call input() or otherwise touch stdin -- it must run
cleanly as a non-interactive subprocess. All failures are reported via a
non-zero exit code and a message on stderr, never a prompt.

Stdlib only. No pip dependencies.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


# Resolve via the real file location (not sys.argv[0]) so this still works
# when invoked through the ~/.claude symlink rather than the repo checkout.
SCRIPT_PATH = Path(__file__).resolve()
# scripts/ -> start-phase-execute/ -> skills/ -> repo root
REPO_ROOT = SCRIPT_PATH.parents[3]


class CycleError(Exception):
    """Raised when the dependency graph cannot be fully leveled into waves."""

    def __init__(self, offending_task_keys: List[str]):
        self.offending_task_keys = offending_task_keys
        super().__init__(
            "Circular dependency detected among tasks: "
            + ", ".join(offending_task_keys)
        )


# ==================== SHARED: WAVE / CYCLE COMPUTATION ====================


def compute_waves(
    task_keys: List[str], deps: Dict[str, List[str]]
) -> Dict[str, int]:
    """
    Level a dependency graph into 1-indexed waves.

    Mirrors team mode's createWaves(): repeatedly collect every remaining
    task whose dependencies are all in the completed set. If a pass over the
    remaining tasks yields an empty ready-set while tasks are still
    remaining, the graph is circular (or references a dependency that never
    resolves) -- raise CycleError naming every task still stuck.

    Args:
        task_keys: All task_key identifiers in the graph.
        deps: Map of task_key -> list of prerequisite task_keys.

    Returns:
        Map of task_key -> wave number (starting at 1).

    Raises:
        CycleError: if the ready-set is empty while tasks remain.
    """
    remaining_order = list(task_keys)
    remaining_set = set(task_keys)
    completed: set = set()
    waves: Dict[str, int] = {}
    wave_num = 0

    while remaining_set:
        wave_num += 1
        ready = [
            tk
            for tk in remaining_order
            if tk in remaining_set
            and all(dep in completed for dep in deps.get(tk, []))
        ]

        if not ready:
            raise CycleError(sorted(remaining_set))

        for tk in ready:
            waves[tk] = wave_num
            completed.add(tk)
            remaining_set.discard(tk)

    return waves


# ==================== MODE 1: PM-DB (--plan-id) ====================


def build_from_plan(plan_id: int, db_path: Optional[str]) -> Dict[str, Any]:
    """Build the DAG JSON from PM-DB via lib/project_database.py."""
    repo_root_str = str(REPO_ROOT)
    if repo_root_str not in sys.path:
        sys.path.insert(0, repo_root_str)

    from lib.project_database import ProjectDatabase  # noqa: E402 (lazy, path-dependent import)

    db = ProjectDatabase(db_path) if db_path else ProjectDatabase()
    try:
        rows = db.list_tasks(plan_id)
        if not rows:
            raise ValueError(
                f"No tasks found for plan_id={plan_id}. "
                "Verify the plan exists and has tasks (list_phase_plans / list_tasks)."
            )

        id_to_key = {r["id"]: r["task_key"] for r in rows}

        graph = db.get_dependency_graph(plan_id)

        deps: Dict[str, List[str]] = {r["task_key"]: [] for r in rows}
        edges: List[Dict[str, str]] = []
        for e in graph["edges"]:
            # get_dependency_graph() returns {from: depends_on_task_id, to: task_id}
            # i.e. `from` must complete before `to`. Preserved verbatim below.
            from_key = id_to_key.get(e["from"])
            to_key = id_to_key.get(e["to"])
            if from_key is None or to_key is None:
                # Dependency references a task outside this plan's task set;
                # skip defensively rather than crash on a data anomaly.
                continue
            deps.setdefault(to_key, []).append(from_key)
            edges.append({"from": from_key, "to": to_key, "type": e.get("type", "blocks")})

        task_keys = [r["task_key"] for r in rows]
        waves = compute_waves(task_keys, deps)

        tasks = []
        for r in rows:
            tk = r["task_key"]
            tasks.append(
                {
                    "task_key": tk,
                    "name": r["name"],
                    "depends_on": sorted(set(deps.get(tk, []))),
                    "wave": waves[tk],
                    "priority": r.get("priority"),
                    "difficulty": r.get("difficulty"),
                    # PM-DB's tasks table has no agent_type / estimated_time
                    # columns (migrations/001_initial_schema.sql) -- those
                    # concepts only exist in the markdown contract.
                    "agent_type": None,
                    "estimated_time": None,
                }
            )

        edges.sort(key=lambda e: (e["from"], e["to"]))
        return {"tasks": tasks, "edges": edges}
    finally:
        db.close()


# ==================== MODE 2: MARKDOWN (--task-list) ====================

_TASK_HEADING_RE = re.compile(r"^##\s*Task\s+(\S+?)\s*:\s*(.*)$", re.IGNORECASE)
_AGENT_RE = re.compile(r"^(?:agent(?:_type)?)\s*:\s*(.+)$", re.IGNORECASE)
_ESTIMATED_RE = re.compile(r"^estimated[_ ]time\s*:\s*(.+)$", re.IGNORECASE)
_DEPENDS_RE = re.compile(r"^(?:depends\s+on|blocked\s+by)\s*:\s*(.+)$", re.IGNORECASE)
_TASK_WORD_RE = re.compile(r"^tasks?\s+", re.IGNORECASE)
_NONE_VALUES = {"none", "n/a", "na", "nothing", "-", ""}


def _parse_estimated_time(raw: str):
    """Extract a leading numeric value (minutes) from a value like '20 minutes'."""
    m = re.match(r"^\s*(\d+(?:\.\d+)?)", raw)
    if not m:
        return None
    value = float(m.group(1))
    return int(value) if value.is_integer() else value


def _parse_depends_value(raw: str) -> List[str]:
    """Parse a 'Depends on:' / 'Blocked by:' value into a list of task_key strings."""
    raw = raw.strip()
    if raw.lower() in _NONE_VALUES:
        return []

    parts = re.split(r",|\band\b", raw, flags=re.IGNORECASE)
    keys: List[str] = []
    for part in parts:
        part = part.strip().rstrip(".")
        if not part or part.lower() in _NONE_VALUES:
            continue
        cleaned = _TASK_WORD_RE.sub("", part).strip()
        if cleaned:
            keys.append(cleaned)
    return keys


def _clean_line(line: str) -> str:
    """Strip markdown bullet/bold decoration around a 'Label: value' line."""
    stripped = line.strip().replace("**", "").replace("__", "")
    stripped = re.sub(r"^[-*]\s*", "", stripped).strip()
    return stripped


def parse_markdown_tasks(text: str) -> List[Dict[str, Any]]:
    """
    Parse the team-mode '## Task N:' markdown contract into raw task dicts.

    Recognized per-task fields (case-insensitive, tolerant of markdown bold
    and bullet decoration):
      - Heading:        "## Task N: <name>"
      - "Agent:" or "agent_type:"        -> agent_type
      - "Estimated time:" / "estimated_time:" -> estimated_time (minutes)
      - "Depends on:" or "Blocked by:"   -> depends_on (list of task_key)
    """
    tasks: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for raw_line in text.splitlines():
        heading_match = _TASK_HEADING_RE.match(raw_line.strip())
        if heading_match:
            if current is not None:
                tasks.append(current)
            task_key, title = heading_match.group(1), heading_match.group(2).strip()
            current = {
                "task_key": task_key,
                "name": title,
                "depends_on": [],
                "agent_type": None,
                "estimated_time": None,
            }
            continue

        if current is None:
            continue  # preamble before the first heading

        line = _clean_line(raw_line)
        if not line:
            continue

        m = _AGENT_RE.match(line)
        if m:
            current["agent_type"] = m.group(1).strip()
            continue

        m = _ESTIMATED_RE.match(line)
        if m:
            current["estimated_time"] = _parse_estimated_time(m.group(1).strip())
            continue

        m = _DEPENDS_RE.match(line)
        if m:
            current["depends_on"] = _parse_depends_value(m.group(1))
            continue

    if current is not None:
        tasks.append(current)

    return tasks


def build_from_markdown(path: Path) -> Dict[str, Any]:
    """Build the DAG JSON from a team-mode markdown task list."""
    text = path.read_text(encoding="utf-8")
    parsed = parse_markdown_tasks(text)

    if not parsed:
        raise ValueError(f"No '## Task N:' sections found in {path}")

    seen: set = set()
    for t in parsed:
        if t["task_key"] in seen:
            raise ValueError(f"Duplicate task_key '{t['task_key']}' in {path}")
        seen.add(t["task_key"])

    task_keys = [t["task_key"] for t in parsed]
    deps = {t["task_key"]: list(dict.fromkeys(t["depends_on"])) for t in parsed}

    waves = compute_waves(task_keys, deps)

    tasks = []
    edges: List[Dict[str, str]] = []
    for t in parsed:
        tk = t["task_key"]
        tasks.append(
            {
                "task_key": tk,
                "name": t["name"],
                "depends_on": sorted(deps[tk]),
                "wave": waves[tk],
                # The markdown contract has no priority/difficulty fields.
                "priority": None,
                "difficulty": None,
                "agent_type": t["agent_type"],
                "estimated_time": t["estimated_time"],
            }
        )
        for dep in deps[tk]:
            edges.append({"from": dep, "to": tk, "type": "blocks"})

    edges.sort(key=lambda e: (e["from"], e["to"]))
    return {"tasks": tasks, "edges": edges}


# ==================== CLI ====================


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="emit_graph.py",
        description=(
            "Extract a task DAG (nodes + edges) as JSON from either PM-DB or a "
            "team-mode markdown task list, for consumption by a Claude Code "
            "Workflow script's `args`."
        ),
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--plan-id",
        type=int,
        metavar="N",
        help="PM-DB phase_plans.id to read the DAG from",
    )
    source.add_argument(
        "--task-list",
        type=str,
        metavar="PATH",
        help="Path to a team-mode markdown task list",
    )
    parser.add_argument(
        "--db-path",
        type=str,
        default=None,
        metavar="PATH",
        help=(
            "Override the PM-DB path (default: ~/.claude/projects.db). "
            "Only used with --plan-id."
        ),
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        if args.plan_id is not None:
            graph = build_from_plan(args.plan_id, args.db_path)
        else:
            task_list_path = Path(args.task_list)
            if not task_list_path.is_absolute():
                task_list_path = Path.cwd() / task_list_path
            task_list_path = task_list_path.resolve()

            if not task_list_path.is_file():
                print(
                    f"emit_graph.py: task list not found: {task_list_path}",
                    file=sys.stderr,
                )
                return 1

            graph = build_from_markdown(task_list_path)
    except CycleError as exc:
        print(f"emit_graph.py: {exc}", file=sys.stderr)
        return 1
    except (ValueError, OSError) as exc:
        print(f"emit_graph.py: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # last-resort guard: never leak a raw traceback
        print(f"emit_graph.py: unexpected error: {exc}", file=sys.stderr)
        return 1

    json.dump(graph, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
