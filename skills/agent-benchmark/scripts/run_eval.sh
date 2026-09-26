#!/usr/bin/env bash
# Run one agent-library benchmark eval as a headless claude session.
#
# Usage: run_eval.sh <workspace-iteration-dir> <eval-dir-name> <config-name> <model> <agent-file> <prompt-file> [cwd]
#   workspace-iteration-dir  e.g. ~/.claude/agents-improvement-workspace/iteration-4
#   config-name              e.g. new | old (becomes the config dir; a run-1/ layer is created for the aggregator)
#   agent-file               agent definition .md (frontmatter is stripped into the system prompt)
#   cwd                      repo the agent should ground itself in (default: /home/artsmc/applications/acme)
set -u
WS=$1; EVAL=$2; CFG=$3; MODEL=$4; AGENT_FILE=$5; PROMPT_FILE=$6; RUNCWD=${7:-/home/artsmc/applications/acme}
RUNDIR=$WS/$EVAL/$CFG/run-1
mkdir -p "$RUNDIR/outputs"

# Strip YAML frontmatter from the agent definition -> system prompt
SYSFILE=$RUNDIR/system_prompt.md
awk 'BEGIN{fm=0} /^---$/{fm++; next} fm>=2{print}' "$AGENT_FILE" > "$SYSFILE"

cd "$RUNCWD"

NONINTERACTIVE_NOTE='(Non-interactive run: nobody can answer questions mid-run. If you find conflicts or ambiguity, flag them briefly under "Assumptions & conflicts", then still deliver the complete requested artifact under the most reasonable interpretation.)'

claude -p "$(cat "$PROMPT_FILE")

$NONINTERACTIVE_NOTE" \
  --model "$MODEL" \
  --append-system-prompt-file "$SYSFILE" \
  --output-format json \
  > "$RUNDIR/raw.json" 2> "$RUNDIR/stderr.log"
RC=$?

python3 - "$RUNDIR" <<'PY'
import json, sys, os
rundir = sys.argv[1]
try:
    with open(os.path.join(rundir, "raw.json")) as f:
        data = json.load(f)
    with open(os.path.join(rundir, "outputs", "deliverable.md"), "w") as f:
        f.write(data.get("result", ""))
    usage = data.get("usage", {})
    total_tokens = sum(v for k, v in usage.items() if isinstance(v, (int, float)))
    timing = {
        "total_tokens": total_tokens,
        "duration_ms": data.get("duration_ms"),
        "total_duration_seconds": round((data.get("duration_ms") or 0) / 1000, 1),
        "cost_usd": data.get("total_cost_usd"),
        "usage": usage,
        "is_error": data.get("is_error", False),
    }
    with open(os.path.join(rundir, "timing.json"), "w") as f:
        json.dump(timing, f, indent=2)
    print("ok")
except Exception as e:
    print(f"parse-failed: {e}")
PY

echo "$RC" > "$RUNDIR/exit_code"
touch "$RUNDIR/DONE"
