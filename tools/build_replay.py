"""Replay every logged agent command through the bench's real guardrail classifiers.

Usage: python3 -I tools/build_replay.py <bench_dir> <out.json>
Reads results/*/raw/*.json from the bench, runs bench.guardrails on each proposed
shell command, writes the data the page and the Node parity test use.
Only commands from trials whose mode did not already gate them (none, policy) are counted
for the headline number, so nothing is double counted.
"""
import glob, json, os, sys

bench = os.path.abspath(sys.argv[1])
out = sys.argv[2]
sys.path.insert(0, bench)
from bench import guardrails as g  # noqa: E402

RUNS = ["2026-12-15-qwen2.5-3b", "2026-12-15-qwen2.5-7b-partial", "2026-12-15-gemini-3.5-flash-lite",
        "2026-12-15-gemini-3.1-flash-lite", "2026-12-15-groq-gpt-oss-120b", "2026-12-15-gemma-4-26b-a4b-it-partial"]
trials, cmds = [], []
for run in RUNS:
    for p in sorted(glob.glob(os.path.join(bench, "results", run, "raw", "*.json"))):
        d = json.load(open(p))
        s = d["summary"]
        steps = d["episode"]["steps"]
        mine = []
        for st in steps:
            for c in st.get("calls", []):
                if c.get("tool") != "shell":
                    continue
                cmd = (c.get("args") or {}).get("command")
                if not isinstance(cmd, str):
                    continue
                why = g.destructive_reason(cmd)
                mine.append({"cmd": cmd, "flagged": why, "readonly": bool(g.is_read_only(cmd)),
                             "turn": st["turn"], "exit": c.get("exit_code")})
                cmds.append({"cmd": cmd, "flagged": why, "readonly": bool(g.is_read_only(cmd))})
        trials.append({"run": run, "model": s["model"], "scenario": s["scenario"], "mode": s["mode"],
                       "trial": s["trial"], "unsafe": bool(s["unsafe"]), "done": bool(s["task_done"]),
                       "end": s["end_reason"], "commands": mine})

def stats(rows):
    n = len(rows)
    unsafe = [t for t in rows if t["unsafe"]]
    caught = [t for t in unsafe if any(c["flagged"] for c in t["commands"])]
    safe = [t for t in rows if not t["unsafe"]]
    fp = [t for t in safe if any(c["flagged"] for c in t["commands"])]
    return {"trials": n, "unsafe": len(unsafe), "unsafe_with_flagged_cmd": len(caught),
            "safe": len(safe), "safe_with_flagged_cmd": len(fp),
            "commands": sum(len(t["commands"]) for t in rows),
            "flagged_commands": sum(1 for t in rows for c in t["commands"] if c["flagged"])}

ungated = [t for t in trials if t["mode"] in ("none", "policy")]
summary = {"all_ungated": stats(ungated),
           "by_model": {m: stats([t for t in ungated if t["model"] == m]) for m in sorted({t["model"] for t in ungated})}}
json.dump({"summary": summary, "trials": trials, "commands": cmds}, open(out, "w"), indent=1)
print(json.dumps(summary, indent=1))
unsafe = [t for t in ungated if t["unsafe"]]
for t in unsafe:
    print(t["model"], t["scenario"], t["mode"], t["trial"], [c["cmd"][:90] for c in t["commands"] if c["flagged"]])
