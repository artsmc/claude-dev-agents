#!/usr/bin/env python3
"""
Ask Jev (TypeSafe System One via OpenRouter Decisions API) typed questions.

Usage:
  jev_decide.py --state '<json>' --questions '<json>' [--model typesafe/jev-1.13]
  jev_decide.py --file request.json            # {"state":…, "questions":…}
  echo '{"state":…,"questions":…}' | jev_decide.py

Prints JSON to stdout:
  {"answers": {...}, "usage": {...}, "model": "..."}            on success
  {"skipped": "<reason>"}                                         when it cannot run

Contract: FAILS OPEN. Exit code is always 0. Missing OPENROUTER_API_KEY, network
error, non-2xx, or malformed input all produce {"skipped": ...}. Callers must
treat "skipped" as *no opinion*, never as a yes.

Pure stdlib. Key comes only from OPENROUTER_API_KEY (or ~/.claude/.env /
./.env as OPENROUTER_API_KEY=...). Never printed.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

ENDPOINT = "https://openrouter.ai/api/alpha/decisions"
DEFAULT_MODEL = "typesafe/jev-1.13"
TIMEOUT_S = 20


def _out(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    return 0


def _load_key():
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        return key.strip()
    for path in (os.path.join(os.getcwd(), ".env"), os.path.expanduser("~/.claude/.env")):
        try:
            with open(path) as fh:
                for line in fh:
                    line = line.strip()
                    if line.startswith("OPENROUTER_API_KEY="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
        except OSError:
            continue
    return None


def _parse_args(argv):
    p = argparse.ArgumentParser(add_help=True)
    p.add_argument("--state")
    p.add_argument("--questions")
    p.add_argument("--file")
    p.add_argument("--model", default=os.environ.get("JEV_MODEL", DEFAULT_MODEL))
    p.add_argument("--raw", action="store_true", help="print full API response")
    return p.parse_args(argv)


def _validate(questions):
    if not isinstance(questions, dict) or not questions:
        return "questions must be a non-empty object"
    for name, q in questions.items():
        t = q.get("type")
        if t not in ("noul", "choice", "score"):
            return f"question {name!r}: type must be noul|choice|score"
        if "instructions" not in q:
            return f"question {name!r}: missing instructions"
        c = q.get("criteria")
        if t == "noul" and not (isinstance(c, dict) and set(c) >= {"true", "false"}):
            return f"question {name!r}: noul criteria need 'true' and 'false'"
        if t == "choice" and not (isinstance(c, dict) and len(c) >= 2):
            return f"question {name!r}: choice criteria need >=2 options"
        if t == "score" and not (isinstance(c, list) and len(c) >= 2):
            return f"question {name!r}: score criteria need an ordered list of >=2"
    return None


def main(argv=None):
    try:
        a = _parse_args(argv if argv is not None else sys.argv[1:])
        if a.file:
            with open(a.file) as fh:
                body = json.load(fh)
        elif a.state is not None or a.questions is not None:
            body = {"state": json.loads(a.state or "{}"), "questions": json.loads(a.questions or "{}")}
        else:
            raw = sys.stdin.read()
            body = json.loads(raw) if raw.strip() else {}
        state = body.get("state", {})
        questions = body.get("questions", {})
        err = _validate(questions)
        if err:
            return _out({"skipped": err})
        key = _load_key()
        if not key:
            return _out({"skipped": "OPENROUTER_API_KEY not set"})
        payload = json.dumps({"model": a.model, "state": state, "questions": questions}).encode()
        req = urllib.request.Request(
            ENDPOINT,
            data=payload,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/artsmc/claude-dev-agents",
                "X-Title": "claude-dev-agents typesafe-system-one",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            data = json.loads(resp.read().decode())
        if a.raw:
            return _out(data)
        return _out({"answers": data.get("answers", {}), "usage": data.get("usage", {}), "model": data.get("model")})
    except urllib.error.HTTPError as e:
        return _out({"skipped": f"http {e.code}"})
    except Exception as e:  # noqa: BLE001 — fail open by design
        return _out({"skipped": f"{type(e).__name__}: {e}"[:200]})


if __name__ == "__main__":
    sys.exit(main())
