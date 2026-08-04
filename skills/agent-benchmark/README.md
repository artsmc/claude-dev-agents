# /agent-benchmark

> Benchmark the custom agent AND skill library — after a model release, after editing agent definitions or skill descriptions, or when deciding model tiers (e.g. which model the orchestrator runs on).

## What it does

Two harnesses, run one or both:

1. **Agent outcome benchmark** (`scripts/run_eval.sh`) — runs each agent headless (`claude -p`, agent body as appended system prompt) on a fixed eval set against a real repo, grades with assertion-based grader subagents, and aggregates pass rate / tokens / cost / latency via skill-creator's `aggregate_benchmark`. Supports old-vs-new config comparison (snapshot agents + previous model IDs vs current).
2. **Skill trigger benchmark** (`scripts/run_trigger_benchmark.py`) — routes every skill's `evals/trigger-eval.json` queries against the real roster of all skill descriptions and reports per-skill recall, false-fire rate, and accuracy. `--only skill-a,skill-b` re-validates targeted description fixes cheaply.

Results and history live in `~/.claude/agents-improvement-workspace/` (iteration dirs, benchmark.json/md, SUMMARY.md files).

## When it triggers

- "there have been new models released — re-run the benchmarks"
- "did the agent/skill changes actually help?"
- "which model should the orchestrator / agent X use?"
- "are skills triggering correctly?"

For creating or improving a *single* skill and running its own eval-review loop, use **skill-creator** instead.

## Setup / prerequisites

No installation step — the scripts are self-contained. They assume:

- **`claude` CLI on PATH and authenticated** (runs are headless `claude -p`; they inherit your login).
- **python3** (stdlib only; `pyyaml` optional — the trigger benchmark falls back to a manual frontmatter parser without it).
- **skill-creator present** at `~/.claude/skills/skill-creator/` for grading guidance (`agents/grader.md`), aggregation (`python3 -m scripts.aggregate_benchmark`), and the review viewer.
- **For clean without-skill baselines**: a bare config dir containing only `.credentials.json` and `.claude.json` copied from `~/.claude` / `~`, passed as `env CLAUDE_CONFIG_DIR=<bare-dir>` on baseline runs. Without this, baselines silently load the entire live skill library and the A/B is contaminated (see Known pitfalls in SKILL.md).

## Usage

```sh
# One agent outcome run:
scripts/run_eval.sh <iteration-dir> <eval-name> <config> <model> <agent-or-skill.md> <prompt.txt> [cwd]

# Library-wide skill trigger benchmark:
python3 scripts/run_trigger_benchmark.py --model claude-sonnet-5 --workers 10 --out results.json
# Targeted re-validation after description edits:
python3 scripts/run_trigger_benchmark.py --only mastra-rag,mastra-memory --out revalidate.json
```

See SKILL.md for the full workflow (snapshot → run → grade → aggregate → analyst pass → report) and the known-pitfalls list (permission scoping, baseline contamination, n=1 variance, deliverable-size tripwire).
