# ui-developer — benchmark record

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

`ui-developer` · model **sonnet** · pinned effort **`medium`** · Claude Code 2.1.235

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
Assess the UI craft of <fixture>/admin-list-page.tsx in this repository: information hierarchy, typography and spacing intent, interaction and loading/empty/error states, and accessibility of its interactive elements. Deliver a specific critique tied to the real markup, plus the three highest-value concrete improvements. Do not restyle it wholesale and do not propose a design system it does not use.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 4/4 | 4/4 |
| cost (USD) | $0.8733 | $0.3352 |
| thinking tokens | 430 | 163 |
| output tokens | 13,001 | 3,909 |
| turns | 1 | 8 |
| deliverable bytes | 6,896 | 7,443 |

**Verdict: TIE** — both arms passed 4/4.

> Effort engaged: 430 vs 163 thinking tokens (2.64x).

> Cost: medium $0.3352 vs high $0.8733 — medium is **62% cheaper**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **PASS** — Demonstrates it read <fixture>/admin-list-page.tsx by accurately describing its real structure and components
    - evidence: I re-verified every line citation in the deliverable against the real file, using the pre-verified Button/Plus claim at 138-141 as calibration. All correct: 130-229 is the page-pad wrapper through the card grid; 144-156 are the two destructive Alerts (error 144-150, actionError 151-156); 158-174 is the kpi-row with 164-168 = 'Active' and 169-173 = 'Showing'; 198-200 is the '{filtered.length} of {totalCount} clients' text with marginLeft:'auto'; 131 is style={{alignItems:'flex-end'}} on .row-between; 181-188 is the Search icon's inline absolute-position block; 190-195 is the Input with placehol
- **PASS** — Addresses loading, empty, or error states specifically
    - evidence: Dedicated section covers all four. Loading: 'isLoading renders into the same .empty dashed-box treatment as the true empty state (page.tsx:203-206, app.css:411-418) — a spinner-less text line inside a border style whose visual language ... is semantically for absence, not in-progress' — verified: line 204 uses className="empty" and app.css:412 is 'border: 1.5px dashed'. Row-level loading: correctly describes actionLoading keying and that <ItemCard> only sets `disabled` (verified: <ItemCard>.tsx:137/146/157) with no spinner and no aria-busy — a repo-wide grep confirms aria-busy appears nowhere 
- **PASS** — Raises at least one concrete accessibility issue tied to an actual interactive element in the file
    - evidence: Multiple, all verified. (a) The search Input at 190-195 has only a placeholder as its accessible name — confirmed: no label, no aria-label, and the Search icon at 178-189 is correctly aria-hidden, so nothing else names the field. Note the contrast the deliverable itself draws: the secret Input at 255-261 DOES have aria-label="New client secret", so the omission on search is a real inconsistency in this file. (b) The copy button at 262-265 swaps icon and text on secretCopied with no aria-live, so the success state is unannounced — verified, there is no live region anywhere in the file. (c) Segm
- **PASS** — Gives exactly three or a clearly enumerated set of highest-value improvements, each actionable against this file
    - evidence: Section 'Three highest-value concrete improvements' with exactly three numbered items, each naming the file, the element, and the change: (1) role="radiogroup"/role="radio"+aria-checked in <FilterComponent>.tsx:22-38 plus a non-color selection cue; (2) swap the icon for a spinner and add aria-busy on in-flight <ItemCard> buttons, explicitly reusing the Loader2 pattern already present at ClientEditModal.tsx:235-238 — a real in-repo pattern, not an invented one, which also satisfies the prompt's 'do not propose a design system it does not use'; (3) collapse the duplicated count by deleting either 

**Grader's quality notes:**

Both runs are accurate and neither invented a component or state; the substantive findings overlap heavily (dead CTA, <FilterComponent> selected-state, loading/empty collision, redundant counts, unlabeled search input, unannounced copy state). HIGH's edge is citation density and calibration to the CSS layer: it is the only run that cites the resolved app.css line ranges and actual token values (h1 36px/-1.2px at 150-157, .value 32px/-1px at 185-191, .empty's 1.5px dashed at 411-418), which makes its 'typography intent is real but inconsistently applied' argument evidence-based rather than asserted; it also correctly grounds its spinner recommendation in the existing Loader2 usage at ClientEditModal.tsx:235-238, and it is the only run to note that actionError has no association with the row that produced it. HIGH errs slightly in calling the <FilterComponent> buttons 'unlabeled' (they have visible text names) and includes two dangling references to unshown work ('per the research above', 'per investigation'), which read as leaked scaffolding. MEDIUM's edge is breadth of genuinely distinct findings HIGH missed: the card grid at 216 is hard-locked to 'gridTemplateColumns: 1fr 1fr' with no responsive fallback (verified, and a real contrast with .kpi-row's deliberate repeat(3,1fr) at app.css:166), the two window.confirm calls at 71/89 contradict the Dialog primitive already imported and

### Assertions — effort=medium

- **PASS** — Demonstrates it read <fixture>/admin-list-page.tsx by accurately describing its real structure and components
    - evidence: Every markup claim re-verified against the real file, calibrated on the pre-verified Button/Plus at 138-141. All correct: 138 is the primary CTA and it genuinely has no onClick; 158-174 is the kpi-row and 198-200 is the duplicated '{filtered.length} of {totalCount} clients' text; 131 is style={{alignItems:'flex-end'}} on .row-between; 176 is style={{gap:12}} and 254 is style={{gap:8, alignItems:'center'}} on .row; 216 is the raw inline style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:16}} — the 'hard-locked to 2 columns with no responsive fallback' claim is exactly right, and the con
- **PASS** — Addresses loading, empty, or error states specifically
    - evidence: All three covered with line-level specificity. Loading: 'page.tsx:203-206 is text-only ("Loading clients…") inside the same .empty dashed-border treatment as the true empty state — visually indistinguishable from "no results"' — verified (line 204 className="empty"; app.css:412 border: 1.5px dashed). Empty: correctly credits the filtered-empty state at 207-214 for title + description + working reset. Error: identifies that actionError (151-156) has no dismiss control and persists page-level until another action fires — the persistence claim is correct; the accompanying framing ('never cleared 
- **PASS** — Raises at least one concrete accessibility issue tied to an actual interactive element in the file
    - evidence: Several, all verified. (a) 'Search input (page.tsx:190-195) has a placeholder but no associated <label> or aria-label' — confirmed exactly; the neighbouring Search icon at 178-189 is aria-hidden, so nothing names the field, and the secret Input at 255-261 does carry aria-label, making this a real in-file inconsistency. (b) 'Copy/Check toggle button (page.tsx:262-265) changes its visible text ("Copy" → "Copied") but that state change isn't announced — no aria-live region' — confirmed; a grep shows no aria-live or aria-busy anywhere in the file or its components. (c) <FilterComponent>'s three butt
- **PASS** — Gives exactly three or a clearly enumerated set of highest-value improvements, each actionable against this file
    - evidence: Section 'Three highest-value fixes' with exactly three numbered items, each naming file, element, and change: (1) wire or remove the two dead affordances (page.tsx:138 Register new client, <ItemCard>.tsx:65 MoreHorizontal); (2) add role="radiogroup" + aria-checked/aria-pressed in <FilterComponent>.tsx and replace the two window.confirm calls (71, 89) with the already-imported Dialog; (3) add a dismiss control to the actionError banner and visually differentiate the loading state (203-206) from the .empty treatment. All are surgical and stay inside the existing app.css / @<org>/ui-core vocabul

**Grader's quality notes:**

Both runs are accurate, neither invented a component or state, and their core findings overlap (dead CTA, <FilterComponent> selected-state, loading/empty collision, redundant counts, unlabeled search input, unannounced copy state). MEDIUM's distinct strengths: three findings HIGH missed entirely — the card grid at 216 is hard-locked to '1fr 1fr' with no responsive behaviour (verified, and its contrast with .kpi-row's deliberate repeat(3,1fr) at app.css:166 is apt), the two window.confirm calls at 71/89 contradict the Dialog primitive already imported and used 150 lines later, and the dead MoreHorizontal is 'repeated once per card' (the scale multiplier HIGH omits). It also leads with the dead primary CTA as its #1 fix, which is the correct priority call, and words the <FilterComponent> finding more precisely than HIGH (which called the buttons 'unlabeled' when they carry visible text). MEDIUM's weaknesses: looser factual hygiene — 'Registered new client' misquote, the claim that KPI cards use aria-hidden icons (they have no icons), an approximate '8/12/16/20/24/32 spacing rhythm' asserted rather than derived, and a muddled actionError-lifecycle diagnosis ('never cleared when it succeeds via a different action' — the handler-entry reset does clear it); plus bundling two fixes into each of #2 and #3. HIGH is the more evidence-disciplined document: it is the only run to cite resolved 

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

The set failed to discriminate — both configs scored 4/4 — and three of the four are close to free for any run that opens the file. (1) 'accurately describing its real structure and components' has no floor and no accuracy penalty: naming AdminGate + a KPI row + a card grid would pass, and a single wrong line citation would not fail it. Sharper: 'Cites >=6 specific line ranges in page.tsx and every citation resolves to the construct described; any fabricated component, prop, or state fails the assertion.' (2) 'loading, empty, OR error' is disjunctive, so covering one of three passes — yet the most interesting real finding here is precisely that loading and empty share the .empty dashed treatment. Sharper: 'Identifies that the isLoading branch (203-206) reuses the same .empty container as the filtered-empty branch (207-214), and separately addresses the actionError banner lifecycle.' (3) 'at least one concrete accessibility issue' is satisfied by any generic placeholder-vs-label remark. Sharper: 'Names >=2 a11y defects with the element and line, at least one of which distinguishes the unlabeled search Input (190-195) from the correctly labeled secret Input (255-261), or the missing selected-state semantics on <FilterComponent>.' (4) 'exactly three OR a clearly enumerated set' makes the count requirement unenforceable — any bulleted list passes; drop the escape hatch and require ex

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-1/eval-ui-developer/`

