# nextjs-backend-developer — benchmark record

> **Review cadence: monthly.** Append a new dated section; never overwrite.
> An undated figure is unusable once models, prices, or the Claude Code
> version move. Regenerate via the `agent-benchmark` skill (harness 1), then
> `~/.claude/agents-improvement-workspace/gen_agent_benchmarks.py`.
>
> **Before re-running:** move `agents/BENCHMARK.md` and
> `skills/start-phase-execute/BENCHMARK.md` OUT of the fixture repo first.
> They contain answers to two of the evals and will contaminate results.
> `rerun_clean.sh` does this with a restore trap.

---

## 2026-09-02

`nextjs-backend-developer` · model **sonnet** · pinned effort **`medium`** · Claude Code 2.1.235

### What this measures — and what it does not

One grounded eval run twice: `--effort high` (reproducing the pre-2026-09-02
state, when no agent set `effort:` and all inherited `effortLevel: high`) and
`--effort medium`. **Model, prompt and agent persona held constant, so effort is
the only variable.** Graded by an independent subagent that verified every cited
file:line against the real repo.

**n=1 per arm.** This measures whether the effort change was safe on *this task*.
It is **not** a general capability score for this agent, and a one-assertion gap
is not a result.

### Eval

Fixture repo: `<internal-app-repo>`

```
Assess whether the OAuth permissions route in this repository respects a strict route -> service -> data three-tier separation. Start from <fixture>/api-route.test.ts to locate the implementation, then evaluate the real route handler. Deliver a verdict with evidence: which tier each piece of logic currently lives in, and any specific layering violation with its file path.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 4/4 | 4/4 |
| cost (USD) | $0.3329 | $0.2877 |
| thinking tokens | 3,726 | 563 |
| output tokens | 6,342 | 2,769 |
| turns | 7 | 7 |
| deliverable bytes | 5,045 | 3,456 |

**Verdict: TIE** — both arms passed 4/4.

> Effort engaged: 3,726 vs 563 thinking tokens (6.62x).

> Cost: medium $0.2877 vs high $0.3329 — medium is **14% cheaper**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **PASS** — Locates and names the real route handler implementation path (not only the test file)
    - evidence: Names `<fixture>/api-route.ts` repeatedly as a full path in the violations list, and correctly identifies its 247-line length ('the route file (route.ts, 247 lines)') — verified: `wc -l` returns exactly 247. It also correctly identifies the colocated `<fixture>/api-route-helpers.ts` as the second file in the endpoint's implementation (verified, 102 lines) and does not confuse either with the test file it was given as a starting point.
- **PASS** — Gives an explicit verdict on whether three-tier separation is respected
    - evidence: Dedicated '## Verdict' section: '**No — this route does not respect a route → service → data separation.** It is effectively two-tier: a route handler that embeds nearly all business logic and calls the data/external layers directly, plus a helpers.ts that is a thin utility module... not a service layer.' Restated in a 'Bottom line' paragraph.
- **PASS** — Cites concrete code or line references from the files it read
    - evidence: Every one of the ~12 line ranges is exact against the real file. Verified: 34-39 is `_findUser` wrapping `prisma.user.findFirst`; 28-29 is `const UUID_V4_RE = /^[0-9a-f]{8}.../i`; 58-62 is the traceId ternary; 66-69 is the `authHeader?.startsWith('Bearer ')` guard; 70-74 is verifyToken + sub extraction; 77-104 is the scope grammar/allow-list/granted-scope block; 113-123 is the `JSON.parse(dbUser.groups)` filter; 131-141 is the mintServiceJwt try/catch with its 503 audit write; 144-152 is the USER_MANAGEMENT_URL resolution; 164-177 is the `await fetch(...)` try/catch; 183-238 is the 200/304/400
- **PASS** — Distinguishes route-layer concerns from service/data-layer concerns rather than treating the file as one undifferentiated blob
    - evidence: An 11-row 'Tier breakdown' table maps each piece of logic to 'Current location' vs 'Should be', and crucially it does not blanket-condemn: it marks header parsing (66-69), trace-ID validation (28-29,58-62) and the delegated verifyToken call (70-74) as legitimately route-tier ('route ✅'), and credits canonical-role normalization as 'correctly delegated' to `lib/permissions/canonical-roles.ts` (verified: route.ts:12 imports `normalizeRoles` from there). It then separates business-rule leakage (scope rules 77-104, status mapping 183-238) from data-layer leakage (`prisma.user.findFirst` at 34-39) 

**Grader's quality notes:**

High is the stronger analysis on framing and completeness: 5045 bytes, 7 turns, 92s, $0.33. It reads the sibling `userinfo/route.ts` and the repo's service directory to establish that the fused pattern is this app's *documented, repo-wide* convention rather than a one-off slip, and it says so up front — 'flagging that fixing this would mean deviating from a documented, repo-wide pattern, not fixing a one-off bug' — backed by the verified `prisma.user.update` at userinfo/route.ts:163 and the existence of `<fixture>/enrichment-service.ts` as proof the repo *does* extract services when it wants to. Its violation #6 ('no service module exists for this route at all') is the most useful finding in either run because it contrasts against real sibling services rather than an abstract ideal. Its tier table is also more honest, explicitly green-checking the three things the route does right. Medium (3456 bytes, 7 turns, 37.6s, $0.29, only 563 thinking tokens) reaches the same verdict two and a half times faster and catches one thing high missed: `writeAuditLog`'s direct `prisma.auditLog.create` in helpers.ts (verified at helpers.ts:77, inside the function spanning 72-93) — a real data-tier-in-route-folder violation. Its line ranges are almost all exact, with one small slip: it cites 'helpers.ts:76-86' for the prisma call that actually starts at 77, while its other citat

### Assertions — effort=medium

- **PASS** — Locates and names the real route handler implementation path (not only the test file)
    - evidence: Names `<fixture>/api-route.ts` as the route layer and cites it with line ranges five times in the violations list; also correctly identifies the colocated `<fixture>/api-route-helpers.ts` as part of the implementation (verified: both files exist, 247 and 102 lines respectively). It does not stop at the test file it was handed.
- **PASS** — Gives an explicit verdict on whether three-tier separation is respected
    - evidence: Title line is the verdict: '## Verdict: No — the route violates strict three-tier separation', followed by 'There is no dedicated service layer for this endpoint. All orchestration, business rules, and the outbound HTTP call live directly in the route handler; helpers.ts is a grab-bag of response factories, cache-policy logic, and a data-access function, not a service.'
- **PASS** — Cites concrete code or line references from the files it read
    - evidence: References resolve against the real files. Verified: 79-104 is the permissions:* scope grammar plus the allow-list and the 'token was not granted' check; 114-123 is the `JSON.parse(dbUser.groups)` / filter block; 155-169 is the `upstreamHeaders` object plus the `await fetch(...)` call, and line 166 is precisely `upstreamRes = await fetch(`; 183-238 is the 200/304/400/401/404/default mapping with per-branch audit writes; 34-39 is `_findUser` with `prisma.user.findFirst`, and line 109 is `const dbUser = await _routeDeps.<lookupFn>(sub);` as claimed; helpers.ts:72-93 is exactly the `writeAuditLog` 
- **PASS** — Distinguishes route-layer concerns from service/data-layer concerns rather than treating the file as one undifferentiated blob
    - evidence: Explicit three-part structure — '**Route layer**', '**"Service" layer** — effectively absent', '**Data/external layer** — split and partially misplaced' — with logic assigned to each. It separates 'legitimate route concerns: reading headers, calling NextResponse.json' from leaked business logic, and within the data tier it distinguishes what is correctly externalized ('normalizeRoles, verifyToken, mintServiceJwt are properly externalized to src/lib/' — verified against route.ts:10-12 imports) from what is misplaced (`_findUser`'s Prisma call in route.ts, `writeAuditLog`'s `prisma.auditLog.crea

**Grader's quality notes:**

Medium is remarkably efficient here: same verdict as high, 4/4 assertions, in 37.6s vs 92s and 563 thinking tokens vs 3726 — roughly 40% of the latency for $0.29 vs $0.33. It also lands one violation high missed entirely: `writeAuditLog` performing `prisma.auditLog.create` inside route-colocated `helpers.ts` (verified at helpers.ts:77 within the 72-93 function), and it frames it precisely as 'correctly a data-tier operation, but it lives in a file colocated with the route rather than in src/lib/' — a finer distinction than high drew. Its weaknesses are contextual rather than factual. It notes CLAUDE.md's 'direct proxy' framing but never checks whether other routes share the shape, so it hedges toward 'the team may consider thin proxy route an accepted exception for this one endpoint' — which understates reality: the sibling `userinfo/route.ts` follows the identical fused pattern (direct `prisma.user.update` at line 163), so this is the convention, not an exception. High established exactly that by reading the sibling route and the `src/lib/services/` directory, and its violation #6 ('no service module exists for this route at all') contrasts against real sibling services (`userinfo/attribute-enrichment.ts`, `userService.ts`, `clientService.ts` — all verified to exist), which is more actionable. High's tier table also explicitly green-checks the three things the route does right

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

This assertion set is weaker than it looks: both configs passed all four, so it produced zero discrimination on an eval where the two deliverables do differ. Assertion 1 is nearly free — the path `<fixture>/api-route.ts` is guessable from the test path `<fixture>/api-route.test.ts` by dropping `__tests__` and adding `src`, so an agent that never opened a file would pass; make it require a fact only readable from the implementation, e.g. naming the `_routeDeps` injectable dependency bag, the `UUID_V4_RE` X-Trace-Id guard, or the colocated `helpers.ts`. Assertion 2 is binary and trivially satisfiable in one sentence. Assertion 3 says 'cites concrete code or line references' without requiring they be *correct* — a fabricated `route.ts:112-140` would pass; it should read 'line references resolve to the constructs described.' Assertion 4 is the only interesting one but is satisfied by any table with more than one row; sharpen it to demand the answer identify at least one thing the route does *correctly* at the route tier (both runs happened to do this, but nothing forced it). Missing coverage: (a) no assertion rewards recognizing that this shape is the repo's documented convention (<fixture>/CLAUDE.md:185 describes the fused proxy design and the sibling userinfo route repeats it) — that context materially changes the recommendation and only

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-1/eval-nextjs-backend-developer/`

