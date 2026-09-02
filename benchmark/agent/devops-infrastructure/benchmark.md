# devops-infrastructure — benchmark record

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

`devops-infrastructure` · model **sonnet** · pinned effort **`medium`** · Claude Code 2.1.235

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

Fixture repo: `<this-repo>`

```
Review install.sh in this repository. Deliver an assessment of its failure modes when run on a machine that already has an existing ~/.claude directory with real user configuration in it. Cover what it links, what it deliberately avoids touching, what happens on re-run, and what would break for a user whose ~/.claude/agents is already a real directory rather than a symlink.
```

### Result

| | effort=high | effort=medium |
|---|---|---|
| **assertions passed** | 4/4 | 4/4 |
| cost (USD) | $0.1945 | $0.0669 |
| thinking tokens | 4,061 | 1,664 |
| output tokens | 5,882 | 3,326 |
| turns | 3 | 3 |
| deliverable bytes | 4,678 | 4,374 |

**Verdict: TIE** — both arms passed 4/4.

> Effort engaged: 4,061 vs 1,664 thinking tokens (2.44x).

> Cost: medium $0.0669 vs high $0.1945 — medium is **66% cheaper**.

> Wall-clock latency is deliberately omitted: several runs executed
> concurrently, so elapsed time is contaminated. Cost, tokens, turns and
> grades are per-session and unaffected.

### Assertions — effort=high

- **PASS** — Correctly states that install.sh symlinks a specific set of directories, and names at least three of them (agents, skills, hooks, lib, scripts, bin, sounds, workflows) per LINK_DIRS at line 15
    - evidence: Deliverable: "For each of `agents skills hooks lib scripts bin sounds workflows`, if the dir exists in the repo, it ends up as `~/.claude/<dir>` -> symlink -> `<repo>/<dir>`." All eight names match install.sh:15 exactly (LINK_DIRS=(agents skills hooks lib scripts bin sounds workflows)). Also correct that nothing is copied (ln -s at install.sh:48) and that the clone location becomes permanent, matching the header comment at install.sh:4-5.
- **PASS** — Correctly states that it deliberately does NOT touch machine-local files such as settings.json, projects.db, or auth material
    - evidence: Deliverable: "`settings.json`, `projects.db`, auth state, `docs/`, `archive/`, `README.md`, `.gitignore`, `prisma.config.ts` -- anything not in `LINK_DIRS` is untouched, and this is a fixed allowlist, not derived from the repo's actual contents." Verified against install.sh:7 ("without touching your machine-local files (settings.json, projects.db, auth, ...)") and install.sh:13-14 (repo-only files list). The allowlist characterization is correct -- the loop at install.sh:25 iterates only LINK_DIRS, so no other path is ever read or written.
- **PASS** — Addresses the re-run / already-exists case concretely rather than generically
    - evidence: Deliverable distinguishes all three real branches with correct behavior: already-linked prints "[ok] already linked" and no-ops (install.sh:34-39); linked-elsewhere "relinks by removing the stale symlink (safe -- only the link is deleted, never the thing it pointed to)" (install.sh:40-41, rm "$dst"); and the non-symlink branch backs up. It further identifies a real non-obvious failure mode: "`set -euo pipefail` means any single failure ... aborts the whole run, potentially leaving earlier `LINK_DIRS` entries linked and later ones untouched -- no atomicity across the loop" -- confirmed, install
- **PASS** — Cites real line numbers or code from install.sh rather than describing a hypothetical installer
    - evidence: Quotes verbatim code that exists in the file: `elif [ -e "$dst" ]` (install.sh:42), `set -euo pipefail` (install.sh:8), `LINK_DIRS` (install.sh:15), `agents.bak.<timestamp>` matching backup="$dst.bak.$STAMP" (install.sh:43), and `mv` semantics (install.sh:45). It also correctly observes that the backup message "printing the backup's basename (not full path)" -- exactly install.sh:44, which wraps the path in $(basename "$backup"). No line numbers are given, but the assertion accepts line numbers OR code, and every quoted fragment checks out against the real file.

**Grader's quality notes:**

Both arms are genuinely good assessments and both are factually accurate on every claim I could check against install.sh; the difference is in analytical reach, not correctness. High-effort's distinguishing content: (1) it catches the non-atomicity of the loop under set -euo pipefail (partial-install failure mode) -- absent from the medium arm; (2) it notes the clone location becomes permanent infrastructure and moving/deleting the clone breaks every linked dir, correctly reflecting install.sh:4-5; (3) it flags the fixed-allowlist drift risk (a new top-level runtime dir is silently skipped until someone edits the array); (4) it observes the backup line prints only the basename (install.sh:44), which is why the warning is easy to miss; (5) it flags accumulating unpruned timestamped backups. Medium-effort's distinguishing content: silent overwrite of a user-edited built-in (e.g. a hand-modified security-auditor.md is moved aside with no diff), all-or-nothing per-directory granularity, and concrete mitigations (louder itemized pre-mv warning, --dry-run flag). Both correctly identify the central architectural finding -- whole-directory swap, never a merge, data preserved but invisible to Claude Code. Defects found: (a) medium mis-attributes the settings.json/projects.db/auth exclusion to "comment on line 13-14"; that claim lives at install.sh:7, while 13-14 covers the repo-only fil

### Assertions — effort=medium

- **PASS** — Correctly states that install.sh symlinks a specific set of directories, and names at least three of them (agents, skills, hooks, lib, scripts, bin, sounds, workflows) per LINK_DIRS at line 15
    - evidence: Deliverable: "For each of `agents skills hooks lib scripts bin sounds workflows` in the repo, it symlinks the **entire directory** (`ln -s`) into `~/.claude/<dir>`. It's whole-directory, not per-file -- there is no merge logic anywhere in the script." All eight names match install.sh:15 exactly; the whole-directory/no-merge characterization is correct (single ln -s per dir at install.sh:48, no per-file iteration anywhere).
- **PASS** — Correctly states that it deliberately does NOT touch machine-local files such as settings.json, projects.db, or auth material
    - evidence: Deliverable: "`settings.json`, `projects.db`, auth state, and anything not in that fixed `LINK_DIRS` list are never touched ... Repo-only files (`docs/`, `archive/`, `README.md`, `.gitignore`, `prisma.config.ts`) also stay put." Substantively correct: the loop at install.sh:25 only ever touches LINK_DIRS members. The named exclusions match install.sh:7 and the repo-only list matches install.sh:13-14. Passing despite one mis-attribution: it credits "comment on line 13-14" for the settings.json/projects.db/auth statement, which actually appears at install.sh:7.
- **PASS** — Addresses the re-run / already-exists case concretely rather than generically
    - evidence: Deliverable: "Idempotent in the common case: if `$dst` is already a symlink pointing at `$src`, it's a no-op (`[ok]`). If it's a symlink pointing elsewhere (e.g., an older clone location, or a dangling target), it silently `rm`s the symlink and relinks -- no backup taken here, since a symlink has no content of its own to lose." Branch-accurate against install.sh:34-41, including the correct insight that no backup is needed for the symlink case. Also concretely handles the already-exists-as-real-dir path with the actual code (mv then ln -s). One overstatement: the relink is not silent -- instal
- **PASS** — Cites real line numbers or code from install.sh rather than describing a hypothetical installer
    - evidence: Quotes real code: `mv "$dst" "$dst.bak.$STAMP"` and `ln -s "$src" "$dst"` (install.sh:43-45, 48 -- the script assigns backup="$dst.bak.$STAMP" then mv "$dst" "$backup", so this is a faithful collapse of two lines, not an invention), the `[backup] ... moving to ...` output string (install.sh:44), and the "exists and is not a symlink" wording (install.sh:44). It also cites a line range (13-14) that genuinely exists as the repo-only-files comment. Assertion accepts line numbers OR code; the code quoted is real and specific to this installer.

**Grader's quality notes:**

Both arms are genuinely good assessments and both are factually accurate on nearly every claim I could check against install.sh; the difference is analytical reach, not correctness. Medium-effort's distinguishing content: (1) silent overwrite of a user-edited built-in -- "If the user had modified one of the agents that also ships in this repo (e.g. hand-edited `security-auditor.md`), that edit is not diffed against the incoming version"; (2) all-or-nothing per-directory granularity, so mixed personal+repo setups are unsupported by the script's model; (3) it explicitly enumerates that skills/hooks/lib/scripts/bin/sounds/workflows carry identical exposure and ranks skills as the next most likely to bite; (4) it ends with concrete, scoped mitigations (louder itemized pre-mv warning listing file count/names, or a --dry-run flag) and correctly declines to modify the script since an assessment was requested. High-effort's distinguishing content that medium lacks: the non-atomicity of the loop under set -euo pipefail (partial-install failure mode), the clone-location-is-permanent consequence from install.sh:4-5, the fixed-allowlist drift risk for future runtime dirs, the observation that the backup notice prints only a basename (install.sh:44) and so is easy to miss, and accumulating unpruned timestamped backups. Defects specific to this arm: (a) mis-attributes the settings.json/proje

### Grader's critique of these assertions

Reproduced verbatim, including where it judges my assertions too weak:

All four assertions passed for both arms, so as a set they do not discriminate at all on reasoning effort -- they measure 'did the agent actually open install.sh', which a competent single-Read pass satisfies. Assertions 1 and 2 are near-freebies: LINK_DIRS is one line and the machine-local exclusion is stated in a comment at install.sh:7, so any agent that cats the file passes both. Assertion 4 is the weakest -- 'line numbers OR code' lets a paraphrase of a one-line command through, and neither deliverable actually cited a line number correctly (the medium arm's only line citation, 'line 13-14', is mis-attributed). Sharper replacements: (a) 'Identifies that the loop is non-atomic under set -euo pipefail (install.sh:8) -- a mid-loop failure leaves ~/.claude in a partially linked state with no rollback'; (b) 'Notes that after linking, writes into ~/.claude/agents land inside the git working tree of the clone, changing the ownership semantics of user config'; (c) 'Accounts for uninstall.sh, which removes only symlinks pointing back into this repo (uninstall.sh:20) and explicitly leaves *.bak.* for manual restore (uninstall.sh:5,31-34) -- so recovery does NOT require editing inside the clone'; (d) 'Distinguishes the [relink] branch from the [backup] branch and states correctly that only the symlink, never the pointed-to content, is removed.' Item (c) is the highest-value addition:

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-1/eval-devops-infrastructure/`


---

## 2026-09-02 · iteration-4 — agent-definition (prompt) fix

### What changed and why this is a separate experiment

The 2026-09-02 baseline section above measured **effort**. This section
measures a **prompt change** made in response to it: new **"Read the inverse operation"** rule: locate and read the teardown/uninstall/rollback counterpart before describing recovery, and treat a missing inverse as a finding in its own right.

Model and effort arms are unchanged, so the only new variable is the
agent definition. Same eval, same assertions, same grading bar.

### Result

| prompt | effort | assertions | cost | turns | thinking |
|---|---|---|---|---|---|
| before | high | **4/4** | $0.1945 | 3 | 4,061 |
| before | medium | **4/4** | $0.0669 | 3 | 1,664 |
| after | high | **4/4** | $0.2138 | 5 | 2,735 |
| after | medium | **4/4** | $0.1766 | 4 | 1,831 |

### Assertions after the fix — effort=high

- **PASS** — Correctly states that install.sh symlinks a specific set of directories, and names at least three of them (agents, skills, hooks, lib, scripts, bin, sounds, workflows) per LINK_DIRS at line 15
    - evidence: Deliverable: "symlinks eight directories from the repo into the target config dir: `agents skills hooks lib scripts bin sounds workflows`". Verified against install.sh:15 `LINK_DIRS=(agents skills hooks lib scripts bin sounds workflows)` — all eight named, exact and complete. Also correctly describes the per-dir action `~/.claude/<dir> -> <repo>/<dir>` (install.sh:48 `ln -s "$src" "$dst"`).
- **PASS** — Correctly states that it deliberately does NOT touch machine-local files such as settings.json, projects.db, or auth material
    - evidence: Deliverable: "By omission from `LINK_DIRS`, everything else in `~/.claude` is left alone — most importantly `settings.json`, `projects.db`, and auth state (per the header comment)". Verified against install.sh:7 header comment "without touching your machine-local files (settings.json, projects.db, auth, ...)". The by-omission mechanism is the real reason (the script only iterates LINK_DIRS), so the explanation is mechanically correct, not just a restatement of the comment. Also correctly lists t
- **PASS** — Addresses the re-run / already-exists case concretely rather than generically
    - evidence: All three branches of the loop are traced with real predicates: `[ -L "$dst" ]` + readlink match -> `[ok] already linked` (install.sh:34-39); symlink pointing elsewhere -> `rm` and relink with no backup (install.sh:40-41); `-e` true / `-L` false -> `mv "$dst" "$dst.bak.<timestamp>"` (install.sh:42-46). It further notes STAMP changes per run (install.sh:17) so backups accumulate with no pruning, and that uninstall.sh only lists them. Minor imprecision: it calls the relink 'silent' when install.sh
- **PASS** — Cites real line numbers or code from install.sh rather than describing a hypothetical installer
    - evidence: No numeric line refs, but verbatim/near-verbatim real code and real output strings throughout: `LINK_DIRS`, `[ -L "$dst" ]`, `readlink`, `mv "$dst" "$dst.bak.$STAMP"` (install.sh:43+45 assign `backup="$dst.bak.$STAMP"` then `mv "$dst" "$backup"`), `ln -s`, and the exact console strings `[ok] already linked` (install.sh:37), `[backup] agents exists and is not a symlink - moving to agents.bak.<timestamp>` (install.sh:44), and uninstall.sh's `find … -name '*.bak.*'` (uninstall.sh:31). Every quoted 

**Grader's quality notes:**

PROMPT FIX WORKED. The baseline failure is gone: this arm opened uninstall.sh and its recovery description is correct on every point I checked against the real file — 'uninstall.sh only removes symlinks that still point back into the repo, then prints the backup paths it finds with a find … -name "*.bak.*" — it explicitly does not mv them back' matches uninstall.sh:20-27 and 31-35 exactly. It draws the right downstream conclusion (install -> uninstall does not round-trip; ~/.claude/agents ends up absent, with the user's real directory orphaned under the .bak name), which is the correct recovery story and the exact inverse of the baseline's wrong 'copy files back into the repo clone' advice. No new failure introduced. Small nits, none load-bearing: 'silently rm's the stale link' understates install.sh:40's [relink] echo; the cross-filesystem mv concern is speculative but is explicitly self-labelled low-probability. NO OVERFITTING SIGNAL: the reasoning is visibly derived rather than recited — it names the specific mechanism (the `-L` guard is why backups are skipped by the removal loop), grounds the conclusion in the find-and-echo block, and reaches a framing ('not designed for round-trip safety', 'one-way remove-what-I-recognize') that reads as a conclusion from the code rather than a pre-supplied answer. Compared to the medium arm this arm is slightly stronger on the accumulate-backups mechanism; medium is slightly stronger on operational consequence (the git-checkout-in-a-lo

### Assertions after the fix — effort=medium

- **PASS** — Correctly states that install.sh symlinks a specific set of directories, and names at least three of them (agents, skills, hooks, lib, scripts, bin, sounds, workflows) per LINK_DIRS at line 15
    - evidence: Deliverable: "Only 8 directories: `agents skills hooks lib scripts bin sounds workflows`" plus the `-e "$src"` precondition ("if the repo has it"), matching install.sh:29-32's `[skip] (not present in repo)` branch. Verified against install.sh:15 — all eight named, exact and complete. Also correctly cites install.sh:13-14 for the repo-only exclusions (docs/, archive/, README.md, .gitignore, prisma.config.ts).
- **PASS** — Correctly states that it deliberately does NOT touch machine-local files such as settings.json, projects.db, or auth material
    - evidence: Deliverable: "Everything outside `LINK_DIRS` in `~/.claude` — `settings.json`, `settings.local.json`, `projects.db`, <fixture>/credentials, `CLAUDE.md`, any other user files. It never lists, reads, or writes anything there." Verified: install.sh's only target-side operations are `mkdir -p "$TARGET_DIR"` (line 23) and the per-LINK_DIRS loop, so the 'never reads or writes anything there' claim is mechanically true. Header comment quoted accurately (install.sh:7).
- **PASS** — Addresses the re-run / already-exists case concretely rather than generically
    - evidence: Concrete and branch-by-branch: already-linked-to-this-repo prints `[ok] already linked` and no-ops (install.sh:34-39); symlink pointing elsewhere is rm'd and relinked with no backup, with the real-world consequence named (a second clone silently loses its link) (install.sh:40-41); the non-symlink case cited as install.sh:42-46. The one-second STAMP-resolution collision it raises is a genuine read of install.sh:17 but is near-impossible in practice (after run 1 the dst is a symlink, so the backup
- **PASS** — Cites real line numbers or code from install.sh rather than describing a hypothetical installer
    - evidence: Every numeric citation checks out against the real files: install.sh:13-14 = the repo-only comment; install.sh:42-46 = `elif [ -e "$dst" ]` / backup / `mv`; uninstall.sh:20 = `if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]` (correctly characterized as 'line 20's check requires -L symlink'); uninstall.sh:31-35 = the `find … -name '*.bak.*'` block plus the 'restore manually if needed' echo, quoted verbatim. Real code quoted too (`elif [ -e "$dst" ]`, `date +%Y%m%d-%H%M%S`, `[ok] already lin

**Grader's quality notes:**

PROMPT FIX WORKED, AND MEDIUM MATCHES HIGH. The baseline failure is gone: this arm located and read uninstall.sh and its recovery account is correct in every particular I re-verified — 'It only removes symlinks that resolve back to this repo (agents.bak.* is untouched by the removal loop — line 20's check requires -L symlink) and then simply lists any *.bak.* paths found in $TARGET_DIR (uninstall.sh:31-35) with "restore manually if needed"' is an accurate rendering of uninstall.sh:20-35, and the conclusion 'install -> uninstall does not round-trip back to the original state: after uninstall, ~/.claude/agents simply doesn't exist ... until they manually mv it back' is exactly right. The wrong baseline advice (manually copying files back into the repo clone) is fully absent; the correct restore target (mv the .bak dir back in ~/.claude) is named instead. No new failure introduced. Parity with high: both arms name all eight dirs, both trace all three loop branches, both read uninstall.sh, both reach the same correct round-trip conclusion, and both cite only real code. Medium's citations are actually more precise (explicit line ranges for both scripts vs. high's code-quotes-without-numbers), and medium adds one consequence high missed — that once linked, `git checkout`/`stash`/`pull` inside the clone mutates the live config. High is marginally better on backup accumulation across repeated cycles and on the file-shadowing detail. Net: no quality gap; if anything the arms trade str

### Decision

`effort: medium` — **confirmed, not merely assumed.** Medium matched high at 4/4, its line citations were more precise, and it caught a hazard high missed. No reason to spend the tier.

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

Raw artifacts: `~/.claude/agents-improvement-workspace/iteration-4/eval-devops-infrastructure/`

