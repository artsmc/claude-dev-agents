# SonarQube quality-gate report — output format

Detailed playbook for Workflow 4 from `SKILL.md`. Read this before reporting quality-gate results — the output format below is fixed. Use it **every time**, not just when the gate fails, so the user gets a consistent shape whether it's a quick "yep, green" or a full breakdown.

## Icon key (use consistently, don't invent new ones)

| Icon | Meaning |
|---|---|
| ✅ | Passed / OK |
| ❌ | Failed condition / gate |
| 🔴 | BLOCKER severity |
| 🟠 | HIGH / CRITICAL severity |
| 🟡 | MEDIUM severity |
| 🔵 | LOW / INFO severity |
| 🛡️ | Security hotspot (unreviewed) |
| ➖ | Metric present but not gating (informational only) |

## Report template

Always lead with a one-line verdict, then the tables, then a plain-language story. Never lead with a table — the verdict comes first so the user doesn't have to parse anything to get the headline.

```
## Quality Gate: ✅ PASSED — <project> (<branch or PR>)
```
or
```
## Quality Gate: ❌ FAILED — <project> (<branch or PR>)
```

### If failed: conditions table

Only the conditions that actually failed (from `sonarqube_quality_gate` `project_status`), each backed by the real metric value pulled via `sonarqube_measure`:

| Status | Metric | Threshold | Actual |
|---|---|---|---|
| ❌ | New Coverage | ≥ 80% | 62.4% |
| ❌ | New Duplicated Lines | < 3% | 5.1% |

Don't list passing conditions in this table — only what's blocking. If the user wants the full condition list, they'll ask.

### New issues breakdown (skip this table if zero new issues)

Group by severity, from `sonarqube_issue` `search` scoped to new code:

| Severity | Count | Top offender |
|---|---|---|
| 🔴 BLOCKER | 1 | `src/auth/session.ts:42` — hardcoded secret |
| 🟠 HIGH | 3 | `src/api/users.ts:118` — SQL built via string concat |
| 🟡 MEDIUM | 7 | — |

"Top offender" is the single most severe/representative issue at that level — don't list all 7 MEDIUM issues inline, just the count. Offer to list them if the user wants detail.

### Security hotspots (skip if none TO_REVIEW)

| Status | Count |
|---|---|
| 🛡️ To review | 2 |

### Story paragraph

Close with 2-4 sentences in plain language: what's actually blocking the merge, why it likely happened (new code vs. pre-existing debt), and the smallest concrete next step. This is the part that "tells the story" — the tables are the evidence, this is the verdict explained like you'd say it out loud to the user.

Example:
> The gate is failing because new code brought coverage down to 62% against an 80% floor — the new `session.ts` refactor added logic with no tests. There's also one blocker: a hardcoded secret in `session.ts:42` that needs to move to env config before this can merge. Everything else is pre-existing and not new-code-gating.

## When the gate passes

Still use the verdict line and, if there's anything non-gating worth flagging (e.g. hotspots to review, or a metric close to its threshold), one short table + a one-line story. Don't pad a clean pass with empty tables — if there's truly nothing to report beyond the pass, stop after the verdict line.

## Consistency rules

- Same icon meanings every time (table above) — don't switch symbols between runs.
- Always resolve raw metric values via `sonarqube_measure` rather than reporting only the gate's abstract condition name — "New Coverage" without a number isn't useful.
- Keep tables to what's actionable (failing conditions, new issues, unreviewed hotspots) — never dump the full raw issue list or full metric set inline.
- Read-only: this report never triggers `sonarqube_issue` transitions or `sonarqube_hotspot` status changes on its own (see boundary in `SKILL.md`).
