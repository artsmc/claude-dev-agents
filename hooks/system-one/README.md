# System One Hooks

Advisory decision gates backed by TypeSafe Jev (`skills/typesafe-system-one`).
Each hook asks Jev a small set of typed questions about state the skill already
has, then prints Jev's answer **beside** the model's own judgment. Disagreement
is surfaced to Mark; the hook never auto-resolves it and never blocks.

| Hook | Consumer | Questions |
|---|---|---|
| `triage-gate.md` | `spec-plan` Phase 2 | `choice` tier · `noul` security-sensitive · `score` research depth |
| `delegation-gate.md` | `start-phase-plan` Step 3, `start-phase-execute` Phase 2 | `choice` agent category · `noul` needs-opus · `noul` team-worth-it · `score` complexity |
| `completion-gate.md` | `start-phase-execute` Phase 4 | `noul` evidence proves task · `noul` diff within declared files · `score` review severity |

## Contract

- **Fail open.** All hooks call `skills/typesafe-system-one/scripts/jev_decide.py`,
  which exits 0 and prints `{"skipped": …}` when `OPENROUTER_API_KEY` is absent or
  the call fails. The hook then prints `Jev: no opinion` and the skill proceeds
  unchanged.
- **Advisory, never authoritative.** A Jev answer never changes a tier, an agent
  assignment, or a gate verdict by itself. It adds one line to the confirmation
  the user already sees.
- **Facts in code, judgment in Jev.** Counts (tasks, apps, files), dates and
  diff sizes are computed by the skill and placed in `state`; Jev is never asked
  to count or compare numbers.
- **Pinned model.** `typesafe/jev-1.13`. Override with `JEV_MODEL` only for
  exploration.
- **Key separation.** `OPENROUTER_API_KEY` is Jev-only. Agents and generators use
  their own provider keys.

## Enabling / disabling

Hooks are markdown-defined and read by the consuming skill. Set
`enabled: false` in a hook's frontmatter to silence it, or unset
`OPENROUTER_API_KEY` to disable all three at once.

## Calibration

Thresholds mentioned in each hook are initial defaults. Collect labeled cases
(`skills/typesafe-system-one/calibration/<hook>/<question>.jsonl`) as the
gates run and re-derive with `scripts/jev_calibrate.py` (≥200 items).
