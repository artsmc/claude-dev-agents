---
name: typesafe-system-one
description: Use TypeSafe System One models (Jev, via OpenRouter's Decisions API) for any typed yes/no, pick-one, or ordered-scale decision that should be fast, cheap and calibrated instead of asking an LLM to write prose — triage, routing, gating, classification, verification of another model's output, scoring risk/complexity, judging generated content. Trigger whenever Mark mentions jev, typesafe, system one, decisions api, "noul"/"choice"/"score", calibrated confidence, verified cascade, LLM-as-judge, gating tool calls, or when a skill/hook needs a machine decision (triage tier, agent routing, quality-gate verdict, spec critique). Also load it before designing any AI "engine" that mixes a generator model with a judge. Encodes the hard-won limits: confidence is a ranking signal not a probability, no arithmetic/counting/dates, per-question state projection, ≥200-item calibration, pin the model version.
args:
  mode:
    type: string
    description: "decide | design | calibrate — run a decision now, design an engine that uses Jev, or set thresholds"
    required: false
---

# TypeSafe System One (Jev)

**System One models** answer typed questions about a blob of state in one parallel
pass — no autoregressive text. Output is a set of typed decisions with
probabilities, 70–500 ms, input-token billing only. **Jev** (`typesafe/jev-1.13`)
is the current public model, served by OpenRouter.

Use it where an LLM would be asked to "decide", not to "write". Never use it
where the answer requires arithmetic, counting, date math, or reading a lot of
irrelevant state.

## The three question types

| Type | Asks | Returns |
|---|---|---|
| `noul` | Does this condition hold? | `{ noul: 0..1 }` — P(yes) |
| `choice` | Which one of these options? | `{ choice, confidence, probabilities{option: p} }` |
| `score` | Where on this ordered scale? | `{ score, confidence, probabilities{idx: p}, legend }` |

Batch every independent question about the same state into **one request**;
questions cannot see each other's answers.

## Call it

Endpoint `POST https://openrouter.ai/api/alpha/decisions`, bearer
`OPENROUTER_API_KEY`. (System One API `POST /api/v1/systemone` is the same
model behind a state+questions surface; use Decisions unless told otherwise.)

```bash
python3 ~/.claude/skills/typesafe-system-one/scripts/jev_decide.py \
  --state '{"ticket":"checkout blank after Pay"}' \
  --questions '{"is_bug":{"type":"noul","instructions":"Is this a defect?",
     "criteria":{"true":"Broken behaviour","false":"Question or request"}}}'
```

Prints `answers` JSON; exits 0 with `{"skipped": "..."}` when the key is
missing or the call fails (fails **open** — callers must treat absence as "no
opinion", never as "yes").

Full request/response shapes, TS `fetch` and `@openrouter/sdk` snippets:
`references/decisions-api.md`.

## Rules that survive contact with reality

1. **Confidence is a ranking signal, not a calibrated probability.** It shifts
   when question wording or model version changes. Never feed it raw into a
   random draw or a threshold you picked by feel. Map through an authored
   curve, or set thresholds from labeled data.
2. **Thresholds come from ≥200 labeled items per question**, chosen from the
   cost of each kind of mistake. Re-derive when wording or model changes.
3. **No arithmetic, counting, date ordering, or large irrelevant state.**
   Compute those in code and put the *result* in `state` as a fact. Give each
   question a per-question projection of state, not the whole object.
4. **Pin `typesafe/jev-1.13` in anything that runs unattended.**
   `~typesafe/jev-latest` only in recording/exploration runs.
5. **Decider before Judge.** Prefer asking Jev the typed question directly from
   state; use it as a judge of LLM output only when prose must exist first.
   Judge pattern: generator → code admission checks → Jev → moderation.
6. **Verified cascade is real but modest**: at a 0.90 confidence threshold about
   76 % of items skip the frontier model for ~0.4-point accuracy loss and ~3.5×
   lower cost (OpenRouter Banking77 measurement). Do not quote "zero errors".
7. **Fail open, log everything.** A missing key or 5xx must degrade to the
   authored/default path with the mode visible.

Patterns, calibration workflow, engine contract: `references/engine-patterns.md`.

## Where this framework uses it (hooks)

| Hook | Skill | Question(s) |
|---|---|---|
| `hooks/system-one/triage-gate.md` | spec-plan Phase 2 | `choice` tier quick/standard/full; `noul` security-sensitive; `score` research depth |
| `hooks/system-one/delegation-gate.md` | start-phase-plan Step 3, start-phase-execute Phase 2 | `choice` agent category per task; `noul` needs-opus; `noul` team-worth-it; `score` complexity |
| `hooks/system-one/completion-gate.md` | start-phase-execute Phase 4 | `noul` evidence shows task complete; `noul` diff stays in declared files; `score` review severity |

Each hook is **advisory**: it prints Jev's answer beside the model's own
judgment; disagreement is surfaced to Mark, never auto-resolved.

## Modes

- **decide** (default): build `state` + `questions`, run `scripts/jev_decide.py`, interpret.
- **design**: you are specifying an engine/pipeline — read `references/engine-patterns.md`, produce the Decider/Judge split, the fact projection, the fallback, and the calibration plan.
- **calibrate**: build a labeled JSONL, run `scripts/jev_calibrate.py`, commit thresholds next to the consumer.
