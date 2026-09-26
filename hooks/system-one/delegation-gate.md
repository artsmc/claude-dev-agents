---
name: system-one-delegation-gate
trigger: on-plan
description: Per-task agent category, needs-opus, team-worth-it and complexity from Jev during start-phase-plan Step 3 and start-phase-execute Phase 2
enabled: true
silent: false
advisory: true
filter:
  context: start-phase
---

# System One: Delegation Gate

Runs after the model has drafted agent assignments and waves — `start-phase-plan`
**Step 3 (Analyze)** and `start-phase-execute` **Phase 2 (Planning)** — before
the plan is shown for approval.

## State (one request per task; batch all tasks' questions with task-prefixed names)

```json
{
  "task": "<task title + description>",
  "files_hint": ["apps/api/src/…"],
  "phase_task_count": 7,
  "distinct_concerns": ["backend", "tests"],
  "model_assignment": "express-api-developer (sonnet)"
}
```

## Questions (per task)

```json
{
  "category": { "type": "choice", "instructions": "Which agent category should own this task?",
    "criteria": {
      "backend": "Express/Next.js server code, Prisma, services.",
      "frontend": "React components, state, styling, accessibility.",
      "architecture": "System design, API contracts, Mastra agents/workflows.",
      "quality": "Tests, code review, security audit.",
      "documentation": "Specs, README, guides.",
      "infrastructure": "CI/CD, Docker, Terraform, deploy, debugging production." } },
  "needs_opus": { "type": "noul", "instructions": "Does this task genuinely need deep reasoning (architecture, security, root-cause debugging, orchestration)?",
    "criteria": { "true": "Novel design, security-critical, multi-system root cause, or coordination of other agents.", "false": "Implementation of a known pattern, review, or documentation." } },
  "complexity": { "type": "score", "instructions": "How complex is this task?",
    "criteria": [ "Trivial: one file, known pattern", "Moderate: several files, one concern", "Hard: cross-cutting, new pattern or unknowns" ] }
}
```

## Phase-level question (once)

```json
{
  "team_worth_it": { "type": "noul", "instructions": "Is a multi-agent team justified for this phase?",
    "criteria": { "true": "Four or more tasks across distinct concerns with genuine parallelism and no shared files.", "false": "Three or fewer tasks, or one concern, or heavy file overlap." } }
}
```

## Presentation (appended under the Proposed Plan)

```
Jev delegation check:
  Task 3 → I chose frontend-developer; Jev: architecture 0.62 (needs-opus 0.71) — consider strategic-planner
  Task 5 → agree (backend, complexity 1/2)
  Team: I proposed a 3-agent team; Jev team-worth-it 0.31 — consider single agent
```

Only rows that disagree are listed, plus one summary line when all agree.

## Rules

- Never changes an assignment. Mark approves the plan as before.
- `needs_opus ≥ 0.75` on a sonnet assignment, or `≤ 0.25` on an opus assignment → surface (cost either way).
- `team_worth_it` is a check on the 3-or-fewer rule, not a replacement for it.
