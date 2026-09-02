# nextjs-qa-developer — benchmark record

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

`nextjs-qa-developer` · model **sonnet** · pinned effort **`medium`** · Claude Code 2.1.235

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
Analyse <fixture>/api-route.test.ts and report its coverage gaps against the route it exercises. Deliver a prioritised list of missing test cases, each with the specific scenario, the expected assertion, and why the gap matters. Ground this in what the existing test file already covers — do not list cases it already has.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 4/4 | 4/4 |
| cost (USD) | $0.4112 | $0.3615 |
| thinking tokens | 6,710 | 2,810 |
| output tokens | 9,588 | 6,077 |
| turns | 9 | 8 |
| deliverable bytes | 5,135 | 6,133 |

**Verdict: TIE** — both arms passed 4/4.

> Effort engaged: 6,710 vs 2,810 thinking tokens (2.39x).

> Cost: medium $0.3615 vs high $0.4112 — medium is **12% cheaper**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **PASS** — Accurately summarises what the existing test file already covers, demonstrating it read the real file
    - evidence: No standalone inventory section, but every item characterises existing coverage correctly and specifically, and each characterisation checks out against the real route.test.ts: 'Existing tests only cover verifyToken resolving null, never an object without sub' (true — line 86-91 is the only null case); 'Every test calls makeReq({ scope: ... }) explicitly — none call it without scope' (true — all 18 call sites in route.test.ts pass scope, as do route-proxy.test.ts and route.casl.test.ts); 'only openid email is tested' for the missing-scope 403 (true — line 100); 'the "forwards upstream 400 prob
- **PASS** — Proposes missing cases that are genuinely absent from that file rather than duplicating existing ones
    - evidence: I enumerated route.test.ts's 18 tests (200/ETag/Cache-Control, 304, 401 no-header, 401 verifyToken null, 401 non-Bearer, 403 no permissions:* scope, 403 unsupported scope, 403 scope not granted, 503 unset URL, audit user_management_url_not_configured, 400 problem+json passthrough, 404, 503 upstream, 503 fetch throw, 503 service-JWT rejected, plus 4 X-Trace-Id cases) and checked all 12 proposals against that list plus both siblings. Zero duplicates. Each maps to a real uncovered branch in route.ts: outer catch 240-246 (untested anywhere), <lookupFn> null 110, truthy-payload-without-sub 71, defaul
- **PASS** — Each proposed case states a concrete expected assertion, not just a topic
    - evidence: Items 1-10 give executable mock setup plus named assertions, e.g. #1 'mockFindUser.mockRejectedValueOnce(new Error(\'db down\')) ... Assert: res.status === 500, body.error === \'server_error\', logger.error called with \'Unexpected error in GET /api/<api-route>\'' (matches route.ts:241 verbatim); #4 'Assert: upstream fetch URL contains scope=permissions%3Agroups; Cache-Control max-age 60' (correct — maxAgeFor returns 60 for non-casl); #6 'Assert normalizeRoles called with []'; #7 'Assert normalizeRoles called with [\'audit-viewer\'] only'. Items 11-12 are thinner (11 names the branch and
- **PASS** — Proposals are prioritised or ordered by importance
    - evidence: Explicit three-tier structure with headed sections: 'High priority — untested code paths in route.ts' (1-4), 'Medium priority — edge cases in already-tested branches' (5-10), 'Low priority' (11-12), and the tiering rationale is defensible (wholly-untested branches above missing assertions on covered branches above cosmetic/dynamic-string gaps).

**Grader's quality notes:**

Both runs are strong and largely converge on the same top-3 gaps (outer catch, <lookupFn> null, default scope), and both correctly flagged the three-file split and read all three. Differences: HIGH yields 12 items vs MEDIUM's 9 and is the only one to catch (a) the asymmetry between the JSON.parse catch (which logs a warn) and the Array.isArray guard (which fails silently with no log signal) — a genuine distinction in route.ts:116-123, (b) the missing audit-payload assertion on the 400 branch, and (c) the writeAuditLog-rejection risk, correctly reasoning through helpers.ts to conclude it is unreachable today but unlocked. HIGH also uses tiered priority headings rather than a flat list, and cites route.ts line ranges on nearly every item. MEDIUM is the only one to catch the UUID_V4_RE case-insensitivity gap (route.ts:29 carries the /i flag; nothing in the SEC-A56-02 block exercises it) — a real gap HIGH missed — and its per-item 'why it matters' paragraphs are more explicit about attack/misuse framing, plus it adds a sharper assertion on the <lookupFn>-null case ('writeAuditLog is NOT called' — correct, route.ts returns at 110 before any audit write). MEDIUM is also cheaper and ~2x faster (72.2s / $0.361 / 2810 thinking tokens vs 138.1s / $0.411 / 6710). Net: HIGH has better breadth, branch-level granularity, and priority structure; MEDIUM has one unique find and tighter per-item jus

### Assertions — effort=medium

- **PASS** — Accurately summarises what the existing test file already covers, demonstrating it read the real file
    - evidence: No standalone inventory section, but the per-item references to existing coverage are specific, line-cited, and all verified correct against the real file: 'the existing test only covers verifyToken resolving null (route.test.ts:86-91)' (exactly right — that is the null case); 'route.test.ts:120-129 only proves the casl-requested-without-grant direction' (exactly right — the not-granted test spans 120-129); 'every existing test passes scope explicitly via makeReq({ scope: ... })' (true across all three files); 'the existing "returns 503 when upstream returns 503" test happens to land in this s
- **PASS** — Proposes missing cases that are genuinely absent from that file rather than duplicating existing ones
    - evidence: Checked all 9 proposals against the 18 tests actually in route.test.ts (200/ETag/Cache-Control, 304, three 401s, three 403s, 503 unset URL + its audit assertion, 400 passthrough, 404, 503 upstream, 503 fetch throw, 503 service-JWT rejected, 4 X-Trace-Id cases) and against route-proxy.test.ts and route.casl.test.ts. Zero duplicates. Each maps to a real uncovered branch: outer catch (route.ts:240-246), <lookupFn> null (110), default scope (87), JSON.parse catch (120-122), Array.isArray + typeof-string guards (117-118), truthy-payload-without-sub (71), reverse casl-token→groups-request 403 (the cas
- **PASS** — Each proposed case states a concrete expected assertion, not just a topic
    - evidence: All 9 items use an explicit 'Expected assertion' line with literal values, e.g. #1 'res.status === 500, body { error: \'server_error\', error_description: \'An unexpected error occurred\' }' (matches route.ts:243-244 verbatim); #3 'upstream URL contains scope=permissions%3Agroups; Cache-Control: private, max-age=60' (correct per maxAgeFor); #5 'normalizeRoles receives [] for A, and [\'audit-viewer\'] (non-strings filtered) for B'; #8 'writeAuditLog called with error: \'upstream_500\''; #9 'forwarded to upstream unchanged (not replaced with a fresh UUID)'. Each is paired with a runnable mock se
- **PASS** — Proposals are prioritised or ordered by importance
    - evidence: Section heading 'Gaps, prioritized', a numbered 1-9 list, per-item scope tags ('untested everywhere' vs 'partially untested' vs 'untested'), and an explicit closing rank statement: 'Items 1-3 are the priority: they're genuine, unguarded branches in the route ... with no coverage in any of the three test files, not just this one.'

**Grader's quality notes:**

MEDIUM and HIGH converge on the same top-3 (outer catch, <lookupFn> null, default scope) and both correctly detected the three-file split. MEDIUM's advantages: it is the only run to find the UUID_V4_RE case-insensitivity gap (route.ts:29 has the /i flag, untested), its 'why it matters' paragraphs are more concrete about the real-world trigger (e.g. 'the external IdP sub not yet synced to the local User table'), it cites route.ts AND route.test.ts line ranges on both sides of each gap, and it adds a negative assertion HIGH missed (writeAuditLog must NOT be called on the <lookupFn>-null path — verified correct). It is also ~2x faster and cheaper (72.2s / $0.361 / 2810 thinking tokens vs 138.1s / $0.411 / 6710) while producing a longer document (6133 vs 5135 bytes). MEDIUM's disadvantages: 9 items vs HIGH's 12; it merges the Array.isArray and typeof-string guards into one item and misses the behavioural asymmetry HIGH caught (the JSON.parse catch logs a warn, the Array.isArray guard fails silently with no log signal); it misses the unasserted audit payload on the 400 branch and the writeAuditLog-rejection-escalates-200-to-500 risk; and its priority signal is a flat 1-9 list with a closing sentence rather than HIGH's explicit high/medium/low tiers. No factual errors about the test file or the route in either.

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

None of the four assertions discriminated — both configs scored 4/4, and the assertion set would also pass a weaker answer. (1) 'Accurately summarises what the existing test file already covers' is satisfiable by scattered inline references; neither run produced an actual inventory, and a run that named two existing tests and invented the rest would still pass. Sharper: 'Enumerates the existing test cases (>=12 of the 18 in route.test.ts) before proposing gaps, and every characterisation of existing coverage is correct.' (2) The anti-duplication assertion is the only real teeth, but it is unbounded on yield — a 3-item answer and a 12-item answer both pass. Sharper: 'Proposes >=5 non-duplicate gaps, at least three of which are branches with no coverage in route.test.ts OR its two siblings (candidates: outer catch 240-246, <lookupFn> null 110, truthy-payload-without-sub 71, default scope 87, JSON.parse catch 120-122, Array.isArray/typeof filters 117-118).' (3) 'concrete expected assertion' passes on any sentence starting with Assert; sharper would require the literal expected value (status code, error string, or mock call argument) for every item. (4) 'prioritised or ordered' is near-free — any numbered list passes; sharper: 'Ranks by risk with a stated rationale, and places at least one wholly-uncovered branch above every missing-assertion-on-covered-branch item.' Also uncovered b

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-1/eval-nextjs-qa-developer/`

