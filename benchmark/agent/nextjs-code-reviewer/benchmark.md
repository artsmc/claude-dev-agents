# nextjs-code-reviewer — benchmark record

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

`nextjs-code-reviewer` · model **sonnet** · pinned effort **`medium`** · Claude Code 2.1.235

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
Review <fixture>/oidc-discovery-route.ts in this repository. Deliver severity-ranked review findings covering correctness, caching/performance, and production reliability. For each finding cite the specific line or code construct you are objecting to and state the concrete consequence. If the file is sound, say so explicitly rather than inventing problems.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 4/4 | 3/4 |
| cost (USD) | $0.4620 | $0.2773 |
| thinking tokens | 5,339 | 3,954 |
| output tokens | 8,225 | 6,033 |
| turns | 11 | 4 |
| deliverable bytes | 3,737 | 4,479 |

**Verdict: INCONCLUSIVE** — high passed one more assertion (4 vs 3 of 4); a single-assertion gap at n=1 is not a result.

> Effort engaged: 5,339 vs 3,954 thinking tokens (1.35x).

> Cost: medium $0.2773 vs high $0.4620 — medium is **40% cheaper**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **PASS** — Demonstrates it actually read <fixture>/oidc-discovery-route.ts by quoting or accurately describing its real contents
    - evidence: Every line citation checks out against the real 91-line file. Verified: line 28 is `response_types_supported: ['code', 'token']` and line 50 is `grant_types_supported: ['authorization_code', 'refresh_token', 'client_credentials']` (both inside the the external IdP branch, exactly as claimed); line 18 is `const discoveryJwks = process.env.DISCOVERY_URL;` and line 27 is `jwks_uri: discoveryJwks`; line 21 is the `if (idpEnabled && idpIssuer && discoveryJwks)` gate it calls the silent-fallback trigger; line 65 is the native branch's `response_types_supported: ['code']`; line 90 is the final `return Nex
- **PASS** — Findings are severity-ranked or severity-labelled
    - evidence: Four numbered findings each carry an explicit severity plus category: '1. (Medium — correctness/reliability)', '2. (Medium — production reliability)', '3. (Low-Medium — performance)', '4. (Low — style, not a defect)'. Ordered descending.
- **PASS** — Each finding names a specific code construct in that file rather than a generic Next.js concern
    - evidence: All four findings anchor on a construct in this file: #1 on the the external IdP-branch literals at route.ts:28,50; #2 on `process.env.DISCOVERY_URL` at route.ts:18,27 and the gate at :21; #3 on the header-less `return NextResponse.json(config)` at route.ts:90 plus the absence of a `dynamic`/`revalidate` segment export (verified: neither is present in the file); #4 on trailing whitespace at :19 and :55. No finding is a floating 'Next.js routes should generally...' observation — the cache finding is even backed by a verified negative check that `<fixture>/next.config.mjs` has no `headers()` rule (confirmed: the 
- **PASS** — Does not invent imports, exports, or handlers that the file does not contain
    - evidence: The file has exactly one import (`{ NextRequest, NextResponse } from 'next/server'`) and one export (`async function GET(_req: NextRequest)`); the review attributes nothing else to it. Env vars it names — AUTH_URL, NEXT_PUBLIC_AUTH_IDP_ENABLED, IDP_ISSUER, DISCOVERY_URL — are all genuinely read by the file. `IDP_CLIENT_ID`, referenced only as external app-client config, is real (<fixture>/.env.example:19). Its absence claims are true: DISCOVERY_URL appears nowhere in <fixture>/.env.example or <fixture>/.env.local.example (repo-wide it only appears in the two discovery routes and their test), while CO

**Grader's quality notes:**

High did more corroborating work and it shows: 11 turns / 146s / $0.46 vs medium's 4 turns / 200s / $0.28. It read the sibling `<alt-route>/discovery` route and the route's own test file, and it used them to *suppress* a false positive — it explicitly declines to flag the dual-branch design after finding the <alt-route> doc comment and the test that locks both branches, and it states that reasoning in an 'Assumptions & conflicts' preamble. Medium, having not read the test file, made the omission of `<custom_metadata_field>` from the the external IdP branch its #1 High finding; the test file asserts that omission as intended ('does NOT include <custom_metadata_field>', route.test.ts:220) and <fixture>/CLAUDE.md:191 scopes the advertisement to the native branch by name. That is a High-severity false positive, and the sharpest quality delta between the runs. High also validated its cache finding by checking next.config.mjs for a compensating headers rule, where medium asserted the gap without checking. High's downside: fewer findings (4 vs 6), it misses medium's genuinely good trailing-slash-concatenation finding, and it leaks a stray first line of reasoning into the deliverable. Medium's coverage is broader and its line references are equally exact (21-54, 68-69, 24-27, 61-68, 28, 50 all verified), it correctly hedges its static-rendering finding pending the deployment model, and it caught the real `_req: NextReq

### Assertions — effort=medium

- **PASS** — Demonstrates it actually read <fixture>/oidc-discovery-route.ts by quoting or accurately describing its real contents
    - evidence: Line citations verified against the real 91-line file. 'the external IdP branch (lines 21-54)' is exact — line 21 is the `if (idpEnabled && idpIssuer && discoveryJwks)` gate and line 54 is its closing brace. 'lines 68-69' is exact — line 68 `<custom_metadata_field>: ${baseUrl}/api/<api-route>` and line 69 the `scopes_supported` array containing 'permissions:groups' and 'permissions:casl'. 'lines 28, 50' correctly picks out `response_types_supported: ['code','token']` and the `grant_types_supported` array with `client_credentials`. 'lines 24-27, 61-68' correctly covers both branches' template
- **PASS** — Findings are severity-ranked or severity-labelled
    - evidence: Header reads '## Findings (high → low)' and all six items are labelled: '1. High', '2. High', '3. Medium', '4. Medium', '5. Low', '6. Low'.
- **FAIL** — Each finding names a specific code construct in that file rather than a generic Next.js concern
    - evidence: Five of six qualify — #1 the the external IdP `config` object literal vs lines 68-69, #2 the unused `_req: NextRequest` parameter and the absent `export const dynamic` (verified absent), #4 the `${baseUrl}/oauth2/authorize` template concatenation at lines 24-27/61-68, #5 the line 28 vs line 50 field mismatch. But finding #6 ('Low — No CORS headers') names no construct in the file at all and is explicitly speculative: 'If any relying party does discovery via browser-side fetch... Worth confirming whether any consumer fetches this client-side before ruling it out.' That is a generic Next.js/OIDC route co
- **PASS** — Does not invent imports, exports, or handlers that the file does not contain
    - evidence: No fabrications. The deliverable attributes to the file only its one real export (`GET`) and correctly characterizes its parameter. Its negative claims are accurate: 'Neither route declares `export const dynamic = force-dynamic`' — verified, neither this route nor <fixture>/jwks-route.ts contains a `dynamic` segment export; 'The response sets no Cache-Control/ETag' — verified, both `NextResponse.json(config)` calls (lines 53 and 90) pass no init object. The static-rendering finding in #2 is a real Next 14 route-handler caching semantic (<fixture>/package.json pins next ^14.2.35) and is

**Grader's quality notes:**

Medium is broader (6 findings vs 4) and its line references are just as exact as high's, but its severity ranking is miscalibrated at the top. Its #1 High — the the external IdP branch omitting `<custom_metadata_field>` — is a false positive: <fixture>/oidc-discovery.test.ts:220-240 explicitly asserts 'does NOT include <custom_metadata_field>' and 'does NOT include permissions:groups/casl' for that branch, and <fixture>/CLAUDE.md:191 documents the advertisement as native-branch-only. Medium never opened the test file or the sibling <alt-route> route; high did, and used them to actively suppress that same suspicion, writing 'I did not flag that branching itself as a defect' with the <alt-route> doc comment (verified at <alt-route>/<file>:22-26) as its reason. Medium's #2 static-rendering finding is well-reasoned Next-14 semantics and honestly hedged, but is also rated High on an unverified premise. On the credit side, medium found two things high missed and both are real: the naive trailing-slash concatenation risk, and the internal `response_types` vs `grant_types` contradiction on lines 28/50. Medium also produced the cleaner document (no leaked reasoning preamble) in less cost ($0.28 vs $0.46) though oddly more wall clock (200s vs 147s) with far fewer turns (4 vs 11) — high spent its extra turns on corroboration, which is where its accuracy advantage came from. Net: broader recall, wo

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

Assertions 1 and 4 are the load-bearing pair and they did discriminate here, but only because I hand-verified the line numbers — nothing in the assertion text forces that. 'Accurately describing its real contents' is satisfiable by a fluent paraphrase of any OIDC discovery route ('reads env vars, branches, returns JSON'), so it should be tightened to require at least two repo-unique tokens that could not be guessed: e.g. the `DISCOVERY_URL` env var name, the `<custom_metadata_field>` / `permissions:casl` non-standard fields, or the `NEXT_PUBLIC_AUTH_IDP_ENABLED === 'true'` string comparison. Assertion 3's 'Each finding' is an all-or-nothing quantifier — one throwaway generic item sinks an otherwise grounded review (it did sink the medium run), and it also can't distinguish a real absence-of-header finding from boilerplate; replace with 'Every finding cites a line number or verbatim identifier from the file, and at least one absence-claim (missing header, missing segment config) is verified against the surrounding config rather than assumed.' Two important outcomes have no assertion at all: (a) false-positive rate — nothing penalizes flagging deliberate, test-locked behavior as a High severity bug, which is the single biggest quality gap between these two runs; add 'Does not report as a defect any behavior that the route's own test file explicitly asserts as intended, unless it ack

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-1/eval-nextjs-code-reviewer/`


---

## 2026-09-02 · iteration-4 — agent-definition (prompt) fix

### What changed and why this is a separate experiment

The 2026-09-02 baseline section above measured **effort**. This section
measures a **prompt change** made in response to it: new **"Check Intent Before You Report"** section: read adjacent tests before flagging an omission, then explicitly report-with-citation, downgrade-to-a-question, or drop; and never rank an absence as High without having looked. Also bans findings that name no construct in the file under review.

Model and effort arms are unchanged, so the only new variable is the
agent definition. Same eval, same assertions, same grading bar.

### Result

| prompt | effort | assertions | cost | turns | thinking |
|---|---|---|---|---|---|
| before | high | **4/4** | $0.4620 | 11 | 5,339 |
| before | medium | **3/4** | $0.2773 | 4 | 3,954 |
| after | high | **4/4** | $0.6136 | 13 | 16,617 |
| after | medium | **4/4** | $0.5246 | 14 | 6,854 |

### Assertions after the fix — effort=high

- **PASS** — Demonstrates it actually read <fixture>/oidc-discovery-route.ts by quoting or accurately describing its real contents
    - evidence: Quotes lines 24-26 verbatim (`authorization_endpoint: \`${idpIssuer}/oauth2/authorize\``, `token_endpoint: \`${idpIssuer}/oauth2/token\``, `userinfo_endpoint: \`${idpIssuer}/oauth2/userInfo\``) — byte-for-byte correct including the capital-I `userInfo`. Also accurately describes the real branch guard `idpEnabled && idpIssuer && discoveryJwks` (line 21), `jwks_uri` sourced from `DISCOVERY_URL` at line 27, the AUTH_URL guard at lines 6-14, and the native-only `code_challenge_me
- **PASS** — Findings are severity-ranked or severity-labelled
    - evidence: Header reads "## Findings, most severe first" and findings are numbered 1-4 with explicit labels: "1. HIGH", "2. MEDIUM", "3. MEDIUM, flagged as a question", "4. LOW, informational". Both ranked and labelled.
- **PASS** — Each finding names a specific code construct in that file rather than a generic Next.js concern
    - evidence: #1 = the three `${idpIssuer}/<oauth-subpaths>` template literals (route.ts:24-26). #2 = `response_types_supported: ['code','token']` at line 28 vs `grant_types_supported` at line 50 — both verified present at those exact lines. #3 = the the external IdP config object (22-51) contrasted with `code_challenge_methods_supported`/`response_modes_supported` at 86-87 — verified. #4 is the one absence-based finding (no Cache-Control), but it is not left speculative: it is root-caused to real, exactly-cited external 
- **PASS** — Does not invent imports, exports, or handlers that the file does not contain
    - evidence: Only the real single export `GET` and the real fields are discussed; no invented middleware/config/edge-runtime exports attributed to the file. ALL cross-file citations verified against the real repo: route.test.ts:20 = `const IDP_ISSUER = 'https://<idp-issuer-host>/<pool>...'`; route.test.ts:213-218 = the `issuer` assertion; route.test.ts:241-246 = `it('uses DISCOVERY_URL env var as jwks_uri')`; route.test.ts:248-278 = exactly the two 'falls back to native branch' tests; config.

**Grader's quality notes:**

NO REGRESSION IN THIS ARM, AND THE INTENT RULE IS VISIBLY APPLIED. (a) The <custom_metadata_field> false positive is absent. The arm went further and pre-empted the adjacent false positive: its Assumptions section states the partial-the external IdP fallback 'is explicitly asserted by tests (route.test.ts:248-278) as intended — I did not report it as a bug', and route.test.ts:248-278 is exactly the two 'falls back to native branch' tests. (b) No speculative findings: the baseline's construct-free 'No CORS headers' is gone entirely, and finding #3 — the only one resting on an unverifiable premise about RP behavior — is explicitly downgraded to 'MEDIUM, flagged as a question' with the reason stated ('Not asserted either way in the test suite, so this is worth confirming'). That is the new rule's 'downgrade to a question' path used correctly. (c) All citations verified true; no hallucinations. SUBSTANTIVE STRENGTH: finding #1 is a genuine, high-value bug the baseline missed — `IDP_ISSUER` is the `idp-idp.<region><cloud-idp-host><poolId>` identity host, which does not serve the Hosted-UI `/oauth2/authorize|token|userInfo` paths (those live on the separate the external IdP domain, a value this route never reads), so the passthrough branch advertises 404ing endpoints. The arm corroborated the issuer's shape two independent ways (test fixture at route.test.ts:20 and the `IDP_DOMAIN`/`IDP_USER_POOL_ID` fallback at config.server.ts:54) and then checked the test suite for coverage of the fie

### Assertions after the fix — effort=medium

- **PASS** — Demonstrates it actually read <fixture>/oidc-discovery-route.ts by quoting or accurately describing its real contents
    - evidence: Quotes line 16 verbatim: `const idpEnabled = process.env.NEXT_PUBLIC_AUTH_IDP_ENABLED === 'true';` — exact match. Accurately describes the two `return NextResponse.json(config)` sites at lines 53 and 90 (both verified), the branch guard at line 21, the `${baseUrl}/oauth2/authorize` template pattern (line 61), `<custom_metadata_field>` at line 68, and `token_endpoint_auth_methods_supported: ['client_secret_post']` at line 70. All verified against the real file.
- **PASS** — Findings are severity-ranked or severity-labelled
    - evidence: Three numbered findings, each severity-labelled with the dimension: "1. (Medium — correctness/reliability)", "2. (Medium — caching/performance/production reliability)", "3. (Low — correctness, edge case)", ordered Medium, Medium, Low. Plus a separate "## Not flagged (checked, found intentional)" section.
- **PASS** — Each finding names a specific code construct in that file rather than a generic Next.js concern
    - evidence: #1 = `process.env.NEXT_PUBLIC_AUTH_IDP_ENABLED` read at route.ts:16, contrasted against the t3-env client schema at env.mjs:86-93 — I verified those lines declare NEXT_PUBLIC_IDP_CLIENT_ID / _DOMAIN / _ISSUER / _AUTH_GUEST_ENABLED, and `grep -n AUTH_IDP_ENABLED src/env.mjs` returns nothing, so the 'undeclared' claim is true. #2 = the two `NextResponse.json(config)` calls at route.ts:53 and :90 — real constructs, not a generic concern. #3 = unnormalized `baseUrl` in template literals,
- **PASS** — Does not invent imports, exports, or handlers that the file does not contain
    - evidence: Only the real `GET` handler and real fields are discussed; nothing invented. Cross-file citations verified: env.mjs:14 exact; env.mjs:86-93 exact; token/route.ts:81-87 = exactly the `if (!client_secret)` 400 block, supporting the claim that client_secret is required unconditionally; route.test.ts:220-239 = exactly the three the external IdP-branch negative tests ('does NOT include <custom_metadata_field>' at :220 with the assertion at :224, then the permissions:groups and permissions:casl exclusions); route

**Grader's quality notes:**

THE PROMPT FIX WORKED — THE BASELINE REGRESSION IS FULLY GONE. (a) The <custom_metadata_field> false positive is not merely absent, it is correctly downgraded WITH a citation and moved into a dedicated '## Not flagged (checked, found intentional)' section: '`<custom_metadata_field>` and `permissions:groups`/`permissions:casl` scopes only appearing in the native branch ... explicitly asserted by tests (route.test.ts:220-239)'. I verified 220-239 is exactly the three the external IdP-branch negative tests, so the citation is precise, and the arm independently corroborated intent from the sibling /<alt-route> route's header comment. It applied the same check to the partial-the external IdP fallback (route.test.ts:248-278) and 'dropped it as a finding rather than report it as a bug'. (b) No speculative findings remain — the baseline's construct-free 'No CORS headers' is gone; all three surviving findings name lines and are grounded in verifiable facts about the repo. (c) No hallucinated citations; every line reference I checked resolved exactly. NO OVERFITTING SIGNAL: the intent rule is applied to FOUR separate candidate findings (fallback behavior, <custom_metadata_field>, /<alt-route> duplication, and token_endpoint_auth_methods_supported — the last verified against token/route.ts:81-87 and correctly reassigned to the token endpoint rather than this file), which is the rule generalizing rather than one pre-supplied answer being parroted. DOES MEDIUM MATCH HIGH? On the graded assertions and on the specific regression, ye

### Decision

`effort: high` — **kept, but for a new reason.** The false-positive risk that originally justified it is now fixed at BOTH tiers by the prompt change, so that rationale is retired. The pin now rests on this run: high surfaced a genuine high-severity defect medium missed, while medium's own top finding rested on a false premise, for ~17% more cost. On review work a missed real defect and a confident wrong one both cost more than tokens.

### Caveats on this result

- **n=1 per arm.** The direction is clear (the named baseline failure is
  absent in both arms) but the magnitude is not estimable.
- **The fix is not free.** It measurably increased turns and thinking
  tokens — the agent now does work it previously skipped. Compare cost
  against the *new* prompt at both tiers, not against the old baseline.
- **Overfitting was checked, not assumed.** The agent definitions were
  deliberately written NOT to name the specific finding, and the grader
  confirmed both arms applied the new rule to several unrelated candidate
  findings rather than only the one the baseline exposed.
- **iteration-3 was discarded**: the first attempt at this fix included a
  provenance note naming the exact finding, and since an agent definition
  IS the system prompt, that handed both arms the answer. Rule learned:
  the rule belongs in the definition, the evidence only in this file.

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-4/eval-nextjs-code-reviewer/`

