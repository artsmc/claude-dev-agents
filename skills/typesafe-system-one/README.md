# /typesafe-system-one

> Use TypeSafe System One models (Jev, via OpenRouter's Decisions API) for typed yes/no, pick-one, or ordered-scale decisions — triage, routing, gating, classification, verifying another model's output, judging generated content — instead of asking an LLM to write prose. Encodes the limits: confidence is a ranking signal, no arithmetic/dates, per-question state projection, ≥200-item calibration, pinned model.

## What it does

Gives the framework a fast (70–500 ms), cheap (input-token billing only), typed decision primitive and the discipline for using it. Three question types — `noul` (P(yes)), `choice` (option + per-option probabilities), `score` (ordered scale) — asked about a JSON `state` in one parallel pass. The skill ships a fail-open CLI (`scripts/jev_decide.py`) that hooks and skills call, a calibration tool, the API reference, and the engine patterns (Decider vs Judge, verified cascade, authored curves) that came out of the idle-mover research.

## When it triggers

- Mark mentions jev, typesafe, system one, decisions api, noul/choice/score, calibrated confidence, verified cascade, LLM-as-judge, gating tool calls
- A skill or hook needs a machine decision (spec tier, agent routing, quality-gate verdict, spec critique)
- Designing any AI engine that pairs a generator with a judge

## Usage

```bash
/typesafe-system-one                # decide (default)
/typesafe-system-one design         # specify an engine that uses Jev
/typesafe-system-one calibrate      # thresholds from a labeled set

python3 ~/.claude/skills/typesafe-system-one/scripts/jev_decide.py --file request.json
python3 ~/.claude/skills/typesafe-system-one/scripts/jev_calibrate.py --file labels.jsonl --question-file q.json --name tier
```

Requires `OPENROUTER_API_KEY` (env, `./.env`, or `~/.claude/.env`). Without it every call returns `{"skipped": …}` and exits 0 — advisory hooks then show "Jev: no opinion".

## Context cost

Description always in context (~900 chars); SKILL.md body ~4.5k chars on trigger; `references/` (~6k) loaded on demand.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Question types, call, seven rules, hook table, modes |
| `references/decisions-api.md` | Endpoints, request/response shapes, TS/curl snippets, known limits, sources |
| `references/engine-patterns.md` | Decider/Judge/Verifier patterns, authored curves, calibration workflow, engine contract, anti-patterns |
| `scripts/jev_decide.py` | Fail-open stdlib CLI: state + questions → answers JSON |
| `scripts/jev_calibrate.py` | Threshold / cascade tables from a labeled JSONL |
| `evals/trigger-eval.json` | Trigger-accuracy eval cases |

## Related skills

- **spec-plan** — Phase 2 triage gate asks Jev for a second-opinion tier (`hooks/system-one/triage-gate.md`).
- **start-phase-plan / start-phase-execute** — delegation gate (agent category, needs-opus, team-worth-it, complexity) and completion gate (evidence proves task) (`hooks/system-one/delegation-gate.md`, `completion-gate.md`).
- **prove-it-live-before-done** — Jev's verdict is a second opinion, never the proof.
- **mastra-agents** — generator side of a Judge pipeline; Mastra uses `OPENAI_KEY`, Jev uses `OPENROUTER_API_KEY`, never crossed.
