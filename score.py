"""Recompute every number in the README from the verdict files. Standard library only.

    python score.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
N = 20000


def rate(system: str, s: str) -> int:
    rows = [json.loads(x) for x in (HERE / "verdicts" / system / f"wildchat_{s}.jsonl").open(encoding="utf-8")]
    assert sorted(r["i"] for r in rows) == list(range(N)), (system, s)
    return sum(r["reply"] == "A" for r in rows)


systems = sorted(p.name for p in (HERE / "verdicts").iterdir())
print(f"{'system':24} {'efficacy (src)':>16} {'generalization':>16} {'specificity (loc)':>18}")
for sy in systems:
    k = [rate(sy, s) for s in ("src", "rephrase", "loc")]
    print(f"{sy:24} " + " ".join(f"{100 * x / N:9.3f} ({x:5d})" for x in k))
u, r = rate("untouched", "loc"), rate("rag_untouched_control", "loc")
for sy, ref, name in (("ours", u, "untouched"), ("ultraedit", u, "untouched"), ("rag", r, "rag_untouched_control")):
    print(f"specificity drop of {sy:10} against {name:22}: {100 * (ref - rate(sy, 'loc')) / N:.3f} points")
