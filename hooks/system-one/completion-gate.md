---
name: system-one-completion-gate
trigger: on-task-complete
description: Jev verifies that the task's evidence (diff, test/lint output, task-update) actually demonstrates completion during the start-phase-execute quality gate
enabled: true
silent: false
advisory: true
priority: normal
filter:
  context: start-phase-execute
---

# System One: Completion Gate

Runs inside `start-phase-execute` **Phase 4 (Quality Gate)** after lint/build
pass and before the task-update file is written and committed. Pairs with
`prove-it-live-before-done`: Jev is a second opinion on the *evidence*, not a
substitute for exercising the artifact.

## State (computed by the skill)

```json
{
  "task": "<task title + acceptance criteria>",
  "declared_files": ["apps/api/src/routes/auth.ts", "…"],
  "changed_files": ["apps/api/src/routes/auth.ts", "apps/web/src/x.tsx"],
  "undeclared_changed_count": 1,
  "diff_excerpt": "<first ~150 lines of git diff --stat + key hunks>",
  "lint": "pass", "build": "pass", "tests": "12 passed, 0 failed",
  "agent_summary": "<what the agent said it did>"
}
```

## Questions

```json
{
  "evidence_proves_done": { "type": "noul", "instructions": "Does the evidence demonstrate the task's acceptance criteria are met, as opposed to merely claimed?",
    "criteria": { "true": "The diff and outputs show the required behaviour exists and passes checks.", "false": "Claims without matching changes, missing pieces, or checks that did not run." } },
  "scope_respected": { "type": "noul", "instructions": "Did the change stay within the declared files and the task's scope?",
    "criteria": { "true": "Changes are confined to declared files or obviously required neighbours.", "false": "Unrelated files or features were touched." } },
  "review_severity": { "type": "score", "instructions": "How serious are the issues visible in this diff?",
    "criteria": [ "None or cosmetic", "Should fix before merge", "Blocking: correctness, security, or data risk" ] }
}
```

## Presentation

```
Jev completion check: evidence-proves-done 0.91 · scope-respected 0.44 · severity 1/2
⚠ Scope: 1 undeclared file changed (apps/web/src/x.tsx). Review before committing.
```

## Rules

- `evidence_proves_done < 0.50` → surface with the excerpt that failed; suggest
  `prove-it-live-before-done` steps. The gate still passes only on lint/build/review as before.
- `review_severity` index 2 → list it under the AI code review findings.
- Never commits, never blocks; the existing gate rules decide.
