---
name: system-one-triage-gate
trigger: on-triage
description: Second-opinion spec tier (quick/standard/full), security sensitivity and research depth from Jev during spec-plan Phase 2
enabled: true
silent: false
advisory: true
filter:
  context: spec-plan
---

# System One: Triage Gate

Runs inside `spec-plan` **Phase 2 (Triage Gate)**, after the model has picked a
tier and before **Phase 3 (Scope Confirmation)**.

## State (computed by the skill)

```json
{
  "feature": "<one-line summary>",
  "problem": "<Phase 1 answer 1>",
  "affected_apps": ["api", "web"],
  "affected_app_count": 2,
  "constraints": "<Phase 1 answer 3>",
  "user_signals": ["quick", "simple"],
  "model_tier": "standard"
}
```

## Questions

```json
{
  "tier": { "type": "choice", "instructions": "Which spec tier fits this feature?",
    "criteria": {
      "quick":    "Single app, single concern, well-understood pattern, under ~5 tasks.",
      "standard": "About two apps, new data model or API contract or page, 5–15 tasks.",
      "full":     "Three or more apps, new architectural pattern, security/compliance sensitive, 15+ tasks or unknown patterns." } },
  "security_sensitive": { "type": "noul", "instructions": "Does this feature touch auth, RBAC, encryption, PII or compliance?",
    "criteria": { "true": "It handles identity, permissions, secrets, personal data or regulated data.", "false": "It does not." } },
  "research_depth": { "type": "score", "instructions": "How much research does the spec need before writing?",
    "criteria": [ "Memory Bank check only", "Plus current framework docs", "Plus deep research: case studies, pitfalls, architecture review" ] }
}
```

## Command

```bash
python3 ~/.claude/skills/typesafe-system-one/scripts/jev_decide.py --file /tmp/triage-request.json
```

## Presentation (appended to the Phase 3 confirmation template)

```
Jev second opinion: tier=full (p full 0.71 / standard 0.27 / quick 0.02) · security-sensitive 0.88 · research depth 2/2
⚠ Differs from my triage (standard). Jev leans full because of PII handling — say "more" to escalate, or confirm standard.
```

If `skipped`: `Jev: no opinion (OPENROUTER_API_KEY unset)`.

## Rules

- Agreement → one line, no extra prompt.
- Disagreement on tier → surface, keep the model's tier as the default, let Mark pick.
- `security_sensitive ≥ 0.80` while the model picked `quick` → always surface.
- Never re-run to "get a better answer".
