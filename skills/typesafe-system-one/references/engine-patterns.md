# Engine patterns with System One

## Decider (default)

```
typed state ──▶ code computes facts ──▶ Jev questions ──▶ typed decision
                                                            │
                                            render text FROM the decision (template / optional LLM paraphrase)
```

No prose exists before the decision, so text cannot contradict the numbers.
Use for: gating, routing, triage, "does X qualify", satisfaction/risk buckets.

## Judge (exception — when prose must exist first)

```
state ──▶ generator LLM ──▶ code admission (schema, banned tokens, numbers ⊂ facts)
      ──▶ Jev: plausible? on-topic? in character? severity?
      ──▶ moderation ──▶ accept | regenerate | escalate to frontier model
```

Escalate only on repeated failure. Measured cascade: 0.90 threshold → ~76 %
bypass, ~0.4-pt accuracy loss, ~3.5× cheaper than frontier-only.

## Verifier of another agent's claim

`state = { claim, evidence (diff, test output, logs) }`,
`noul: "Does the evidence demonstrate the claim?"`. Pair with
`prove-it-live-before-done`: Jev is a second opinion, never the proof.

## Turning Jev output into a game/system outcome

Never `if (rand() < answer.noul)`. Instead:

```ts
const p = authoredCurve[question](answer);   // committed table, e.g. noul 0.9 → 0.35
outcome = seededDraw(seedPath) < p;
```

The curve is content, versioned with the consumer, tuned from calibration data.

## Calibration workflow

1. Collect ≥200 labeled examples per question (`calibration/<consumer>/<question>.jsonl`:
   `{ state, expected }`).
2. `scripts/jev_calibrate.py --file … --question …` → accuracy/precision/recall
   vs threshold table; pick threshold from the cost of each mistake.
3. Commit thresholds beside the consumer; record `modelId`, `promptVersion`.
4. Re-run on any wording/model change; nightly drift on a 5 % sample, alert on >2 % decision flips.

## Engine contract (for code that wraps Jev)

```ts
interface EngineCtx {
  seed: string;
  pins: { modelId: "typesafe/jev-1.13"; promptVersion: string; schemaVersion: string; libraryVersion?: string };
  facts: Record<string, unknown>;        // computed in code; the only numbers Jev sees
  mode: "stub" | "authored" | "recorded" | "scripted" | "live";
  budget: { maxUsd: number; spentUsd: number };
  cache: { get(key): Out | undefined; put(key, Out): void; revoke(key): void };
}
```

Rules: typed out never text out · cached by (seed, pins) · authored fallback
always exists and is visible as `mode` · never awaited inside a simulation tick
(enqueue, apply as a command later) · every prose field moderated before caching.

## Anti-patterns

- Asking Jev "how many …", "what date is later", "sum of …".
- One giant `state` for ten unrelated questions.
- Treating `confidence` as P(correct).
- `~jev-latest` in production.
- Silent fallback when the key is missing (must be visible).
- Letting a Judge verdict mutate state directly instead of emitting a typed command.
