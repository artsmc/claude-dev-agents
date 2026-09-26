#!/usr/bin/env python3
"""
Calibrate a Jev threshold from a labeled set.

Input JSONL, one object per line:
  {"state": {...}, "expected": true|false}                       for noul
  {"state": {...}, "expected": "option"}                          for choice
  {"state": {...}, "expected": <index>}                           for score

Usage:
  jev_calibrate.py --file labels.jsonl --question '<question json>' --name is_bug
  jev_calibrate.py --file labels.jsonl --question-file q.json --name tier [--model …] [--out thresholds.json]

For noul: prints accuracy / precision / recall / F1 at thresholds 0.50…0.95 and
the threshold maximising F1. For choice/score: accuracy and the fraction of
items above each confidence cut that are correct (so you can pick a bypass
threshold for a cascade). Warns when the set has fewer than 200 items.

Calls jev_decide.py per item (stdlib only). Fails open per item; skipped items
are counted and excluded.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECIDE = os.path.join(HERE, "jev_decide.py")
CUTS = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]


def ask(state, question, name, model):
    body = json.dumps({"state": state, "questions": {name: question}})
    r = subprocess.run([sys.executable, DECIDE, "--model", model], input=body, capture_output=True, text=True)
    try:
        out = json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        return None
    if "skipped" in out:
        return None
    return out.get("answers", {}).get(name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--file", required=True)
    p.add_argument("--question")
    p.add_argument("--question-file")
    p.add_argument("--name", required=True)
    p.add_argument("--model", default="typesafe/jev-1.13")
    p.add_argument("--out")
    a = p.parse_args()

    question = json.loads(open(a.question_file).read()) if a.question_file else json.loads(a.question)
    qtype = question["type"]
    items = [json.loads(l) for l in open(a.file) if l.strip()]
    if len(items) < 200:
        print(f"WARNING: {len(items)} labeled items; recommend >=200 per question", file=sys.stderr)

    rows, skipped = [], 0
    for it in items:
        ans = ask(it["state"], question, a.name, a.model)
        if ans is None:
            skipped += 1
            continue
        rows.append((it["expected"], ans))

    result = {"question": a.name, "type": qtype, "model": a.model, "n": len(rows), "skipped": skipped}
    if not rows:
        print(json.dumps(result, indent=2))
        return 0

    if qtype == "noul":
        table = []
        for t in CUTS:
            tp = sum(1 for e, x in rows if e and x["noul"] >= t)
            fp = sum(1 for e, x in rows if not e and x["noul"] >= t)
            fn = sum(1 for e, x in rows if e and x["noul"] < t)
            tn = len(rows) - tp - fp - fn
            prec = tp / (tp + fp) if tp + fp else 0.0
            rec = tp / (tp + fn) if tp + fn else 0.0
            f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
            table.append({"threshold": t, "accuracy": (tp + tn) / len(rows), "precision": prec, "recall": rec, "f1": f1})
        best = max(table, key=lambda r: r["f1"])
        result.update({"table": table, "recommended_threshold": best["threshold"]})
    else:
        key = "choice" if qtype == "choice" else "score"
        def correct(e, x):
            return (x[key] == e) if qtype == "choice" else (round(x[key]) == int(e))
        acc = sum(1 for e, x in rows if correct(e, x)) / len(rows)
        cascade = []
        for t in CUTS:
            above = [(e, x) for e, x in rows if x.get("confidence", 0) >= t]
            cascade.append({
                "confidence_cut": t,
                "bypass_rate": len(above) / len(rows),
                "accuracy_above_cut": (sum(1 for e, x in above if correct(e, x)) / len(above)) if above else None,
            })
        result.update({"accuracy": acc, "cascade": cascade})

    text = json.dumps(result, indent=2)
    print(text)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
