# OpenRouter Decisions API — Jev reference (checked 2026-09-25)

- Model ids: `typesafe/jev-1.13` (pin this), `~typesafe/jev-latest` (alias).
- Surfaces: `POST https://openrouter.ai/api/alpha/decisions` (Decisions API);
  `POST https://openrouter.ai/api/v1/systemone` (System One API, same model).
- Auth: `Authorization: Bearer $OPENROUTER_API_KEY`. Key stays server-side.
- Billing: input tokens only; output free. Context: 32k tokens (state + questions).
- Latency: 70–500 ms end-to-end.
- Questions are independent; they cannot see each other's answers.

## Request

```json
{
  "model": "typesafe/jev-1.13",
  "state": { "customer_tier": "enterprise", "ticket": "Checkout blank after Pay." },
  "questions": {
    "is_bug":  { "type": "noul",   "instructions": "Is the customer reporting a defect?",
                 "criteria": { "true": "Broken or unexpected behaviour.", "false": "Question or feature request." } },
    "team":    { "type": "choice", "instructions": "Which team should own this?",
                 "criteria": { "payments": "Checkout/billing.", "frontend": "Rendering/browser.", "account": "Login/permissions." } },
    "urgency": { "type": "score",  "instructions": "How urgent?",
                 "criteria": [ "Can wait for next release", "Should be fixed this week", "Blocking revenue now" ] }
  }
}
```

`state` may be any JSON; keep it to the facts each question needs.

## Response

```json
{
  "id": "gen-dec-…", "model": "typesafe/jev-1.13-20260917", "provider": "TypeSafe",
  "answers": {
    "is_bug":  { "type": "noul", "noul": 0.96 },
    "team":    { "type": "choice", "choice": "payments", "confidence": 0.67,
                 "probabilities": { "payments": 0.78, "frontend": 0.22, "account": 0 } },
    "urgency": { "type": "score", "score": 1.99, "confidence": 0.99,
                 "probabilities": { "0": 0, "1": 0, "2": 1 },
                 "legend": { "0": "Can wait for next release", "1": "Should be fixed this week", "2": "Blocking revenue now" } }
  },
  "usage": { "input_tokens": 476, "output_tokens": 70, "cost": 0.000019992 }
}
```

- `noul` ≈ 0.5 means no lean either way.
- `score` is the probability-weighted index into `criteria` (0-based).
- `confidence` measures how concentrated the distribution is — a ranking
  signal, not a calibrated probability.

## TypeScript

```ts
const res = await fetch("https://openrouter.ai/api/alpha/decisions", {
  method: "POST",
  headers: { Authorization: `Bearer ${process.env.OPENROUTER_API_KEY}`, "Content-Type": "application/json" },
  body: JSON.stringify({ model: "typesafe/jev-1.13", state, questions }),
});
const { answers, usage } = await res.json();
```

```ts
import { OpenRouter } from "@openrouter/sdk";
const or = new OpenRouter({ apiKey: process.env.OPENROUTER_API_KEY ?? "" });
const result = await or.alpha.decisions.create({ decisionsRequest: { model: "typesafe/jev-1.13", state, questions } });
```

## curl

```bash
curl https://openrouter.ai/api/alpha/decisions \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" -H "Content-Type: application/json" \
  -d @request.json
```

## Known limits (TypeSafe "jaggedness" page for jev-1.13)

Fails or degrades on: arithmetic, counting, date/time ordering, long irrelevant
state, questions whose answer depends on another question. Handle in code;
hand Jev the computed fact.

## Sources

- https://openrouter.ai/docs/guides/community/jev
- https://openrouter.ai/docs/guides/community/jev-tutorial
- https://openrouter.ai/docs/client-sdks/typescript/sdks/decisions/README
- https://openrouter.ai/docs/cookbook/evaluate-and-optimize/jev-verified-cascade
- https://openrouter.ai/docs/cookbook/building-agents/gate-tool-calls-with-jev
- https://openrouter.ai/docs/cookbook/coding-agents/auto-approve-permission-prompts-with-jev
- https://openrouter.ai/blog/insights/jev-vs-claude-opus-5-classification/
- https://typesafe.ai/blog/introducing-system-one-models-and-jev
- https://docs.typesafe.ai/model-jaggedness/jev-1.13
