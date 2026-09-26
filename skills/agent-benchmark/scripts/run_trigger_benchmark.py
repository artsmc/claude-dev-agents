#!/usr/bin/env python3
"""Library-wide skill-trigger benchmark.

For every skill that ships evals/trigger-eval.json, ask a judge model
(via headless `claude -p`) to route each query against the REAL roster of all
skill descriptions in the library. Scores per-skill recall (should-trigger
queries routed to the skill) and false-fire rate (should-NOT-trigger queries
routed to the skill anyway).

Usage: run_trigger_benchmark.py [--model claude-sonnet-5] [--workers 8] [--limit-skills N]
"""
import argparse, json, os, subprocess, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SKILLS_DIR = Path("/home/artsmc/applications/claude-dev-agents/claude-dev-agents/skills")
OUT_DIR = Path(__file__).resolve().parent

def frontmatter_description(skill_md: Path) -> str:
    try:
        text = skill_md.read_text()
        fm = text.split("---", 2)[1]
    except Exception:
        return ""
    try:
        import yaml
        data = yaml.safe_load(fm)
        return (data or {}).get("description", "") or ""
    except Exception:
        # fallback: crude block-scalar join
        lines, capturing, buf = fm.splitlines(), False, []
        for ln in lines:
            if ln.startswith("description:"):
                capturing = True
                rest = ln.split(":", 1)[1].strip()
                if rest and rest not in (">-", ">", "|", "|-"):
                    buf.append(rest)
                continue
            if capturing:
                if ln and not ln.startswith(" "):
                    break
                buf.append(ln.strip())
        return " ".join(b for b in buf if b)

def build_roster() -> list[tuple[str, str]]:
    roster = []
    for d in sorted(SKILLS_DIR.iterdir()):
        md = d / "SKILL.md"
        if md.exists():
            desc = frontmatter_description(md).strip().replace("\n", " ")
            if desc:
                roster.append((d.name, desc))
    return roster

def build_prompt(roster, query: str) -> str:
    listing = "\n".join(f"- {n}: {d}" for n, d in roster)
    return (
        "You are the skill router inside a coding assistant. Below is the list "
        "of available skills with their descriptions. A user has sent a request. "
        "Decide which SINGLE skill (if any) should be consulted first to best "
        "handle it. If none fit, answer NONE.\n\n"
        f"AVAILABLE SKILLS:\n{listing}\n\n"
        f"USER REQUEST:\n\"{query}\"\n\n"
        "Reply with ONLY the exact skill name from the list, or NONE. "
        "No explanation, no punctuation."
    )

def ask_judge(roster, query: str, model: str, timeout: int = 180) -> str:
    cmd = ["claude", "-p", build_prompt(roster, query), "--output-format", "json",
           "--model", model]
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        data = json.loads(out.stdout)
        text = (data.get("result") or "").strip()
    except Exception as e:
        return f"__ERROR__:{e}"
    low = text.lower()
    # exact name match preferred, then substring
    names = [n for n, _ in roster]
    for n in names:
        if low == n.lower():
            return n
    hits = [n for n in names if n.lower() in low]
    if len(hits) == 1:
        return hits[0]
    if hits:
        return max(hits, key=len)
    return "NONE" if "none" in low else (text[:60] or "NONE")

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit-skills", type=int, default=0)
    ap.add_argument("--only", default="", help="comma-separated owner skill names")
    ap.add_argument("--out", default="trigger-benchmark-results.json")
    args = ap.parse_args()

    roster = build_roster()
    print(f"roster: {len(roster)} skills", flush=True)

    jobs = []  # (owner, idx, query, should_trigger)
    for d in sorted(SKILLS_DIR.iterdir()):
        te = d / "evals" / "trigger-eval.json"
        if not te.exists():
            continue
        items = json.loads(te.read_text())
        for i, item in enumerate(items):
            jobs.append((d.name, i, item["query"], bool(item["should_trigger"])))
    if args.only:
        keep = set(args.only.split(","))
        jobs = [j for j in jobs if j[0] in keep]
    if args.limit_skills:
        owners = sorted({j[0] for j in jobs})[: args.limit_skills]
        jobs = [j for j in jobs if j[0] in owners]
    print(f"jobs: {len(jobs)} queries across {len({j[0] for j in jobs})} skills", flush=True)

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(ask_judge, roster, q, args.model): (owner, i, q, st)
                for (owner, i, q, st) in jobs}
        done = 0
        for f in as_completed(futs):
            owner, i, q, st = futs[f]
            pick = f.result()
            results.append({"owner": owner, "idx": i, "query": q,
                            "should_trigger": st, "pick": pick,
                            "triggered": pick == owner,
                            "correct": (pick == owner) == st})
            done += 1
            if done % 25 == 0:
                print(f"  {done}/{len(jobs)}", flush=True)

    per = defaultdict(lambda: {"tp": 0, "fn": 0, "fp": 0, "tn": 0, "errors": 0})
    for r in results:
        s = per[r["owner"]]
        if r["pick"].startswith("__ERROR__"):
            s["errors"] += 1
            continue
        if r["should_trigger"]:
            s["tp" if r["triggered"] else "fn"] += 1
        else:
            s["fp" if r["triggered"] else "tn"] += 1

    summary = {}
    for owner, s in sorted(per.items()):
        pos = s["tp"] + s["fn"]
        neg = s["fp"] + s["tn"]
        summary[owner] = {
            **s,
            "recall": round(s["tp"] / pos, 3) if pos else None,
            "false_fire_rate": round(s["fp"] / neg, 3) if neg else None,
            "accuracy": round((s["tp"] + s["tn"]) / (pos + neg), 3) if (pos + neg) else None,
        }
    total_correct = sum(1 for r in results if r["correct"] and not r["pick"].startswith("__ERROR__"))
    graded = sum(1 for r in results if not r["pick"].startswith("__ERROR__"))
    out = {"model": args.model, "roster_size": len(roster),
           "overall_accuracy": round(total_correct / graded, 3) if graded else None,
           "graded": graded, "errors": len(results) - graded,
           "per_skill": summary, "results": results}
    (OUT_DIR / args.out).write_text(json.dumps(out, indent=2))

    print(f"\nOVERALL: {total_correct}/{graded} = {out['overall_accuracy']}")
    print(f"{'skill':42s} {'recall':>7s} {'false-fire':>10s} {'acc':>6s}")
    for owner, s in sorted(summary.items(), key=lambda kv: kv[1]["accuracy"] or 0):
        print(f"{owner:42s} {str(s['recall']):>7s} {str(s['false_fire_rate']):>10s} {str(s['accuracy']):>6s}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
