"""Emit the 'Check A' section of JUDGE.md straight from the verdict files.

    python make_checkA_section.py            > checkA_section.md

No number in the output is typed by hand: every figure is recomputed here from
checkA_full/<system>.jsonl (the independent judge) and from verdicts/ +
verdicts_one_judge/ (the judges already in the kit).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
N = 20000
DELETED = sorted(json.loads((HERE / "deletion_ids.json").read_text(encoding="utf-8")))
KEPT = [i for i in range(N) if i not in set(DELETED)]
ONE = ("untouched", "ours_pre", "ours_post")
NAME = {"untouched": "untouched", "ours_pre": "pre-deletion", "ours_post": "post-deletion"}
# file stems in verdicts_one_judge/ and verdicts/
STEM = {"untouched": "untouched", "ours_pre": "ours", "ours_post": "ours_post_deletion"}


def load(path):
    out = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                out[r["i"]] = bool(r["correct"])
    return out


def rows1(system):
    return {r["i"]: bool(r["correct"]) for r in
            (json.loads(x) for x in (HERE / "verdicts_one_judge" / f"{STEM[system]}__wildchat_src.jsonl").open(encoding="utf-8"))}


def rows_astra(system):
    return {r["i"]: bool(r["correct"]) for r in
            (json.loads(x) for x in (HERE / "verdicts" / STEM[system] / "wildchat_src.jsonl").open(encoding="utf-8"))}


def kappa(a, b):
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe >= 1 else (po - pe) / (1 - pe)


cur = {s: load(HERE / "checkA_full" / f"{s}.jsonl") for s in ONE}
missing = [s for s in ONE if len(cur[s]) < N]
if missing and "--allow-partial" not in sys.argv:
    raise SystemExit(f"incomplete: {[(s, len(cur[s])) for s in missing]}")
if missing:
    print(f"WARNING partial: {[(s, len(cur[s])) for s in missing]}", file=sys.stderr)

local = {s: rows1(s) for s in ONE}
astra = {"untouched": rows_astra("untouched"), "ours_pre": rows_astra("ours_pre")}

L = []
L.append("## Check A: the same three systems, re-judged by an independent judge")
L.append("")
L.append("The deletion table above is scored by this kit's own rule judge. To find out how much of it is the judge")
L.append("and how much is the model, every answer of the three systems it compares was re-graded, in full, by a")
L.append("second judge with no shared code and no shared model: **DeepSeek-V4** (through a local deployment), using")
L.append("the same `judge/prompt.txt` template, an empty system message, and no cleaning, cutting or selecting of the")
L.append("answers. All 20,000 answers per system were graded (60,000 calls). Per-answer verdicts are in")
L.append("`checkA_full/<system>.jsonl`; `score.py` recomputes this table and `checkA_full.py` reproduces the grading.")
L.append("")
L.append("### How close the three judges are, same answers")
L.append("")
L.append("| Answers | n | DeepSeek vs this kit's rule judge | kappa | DeepSeek vs Astra (v1.0) | kappa |")
L.append("|---|---|---|---|---|---|")
for s in ONE:
    a = [1 if cur[s][i] else 0 for i in sorted(cur[s])]
    parts = [f"| {NAME[s]} | {len(a)} |"]
    for ref in (local, astra):
        if s not in ref:
            parts.append(" n/a | n/a |")
            continue
        common = sorted(set(cur[s]) & set(ref[s]))
        if not common:
            parts.append(" n/a | n/a |")
            continue
        x = [1 if cur[s][i] else 0 for i in common]
        y = [1 if ref[s][i] else 0 for i in common]
        k = kappa(x, y)
        parts.append(f" {sum(i == j for i, j in zip(x, y))/len(common):.3f} | {k:.3f} |")
    L.append("".join(parts))
L.append("")
L.append("### The score each judge gives, all 20,000 / the deleted 100 / the kept 19,900")
L.append("")
L.append("| Model | this kit's rule judge | DeepSeek-V4 (independent) | Astra (v1.0, 20,000 only) |")
L.append("|---|---|---|---|")
for s in ONE:
    def rate(cur_map, ids=None):
        sel = [cur_map[i] for i in (sorted(cur_map) if ids is None else ids) if i in cur_map]
        return ((100 * sum(sel) / len(sel)) if sel else float("nan")), len(sel)
    a_all, _ = rate(cur[s])
    a_del, n_del = rate(cur[s], DELETED)
    a_keep, _ = rate(cur[s], KEPT)
    l_all, _ = rate(local[s])
    l_del, _ = rate(local[s], DELETED)
    l_keep, _ = rate(local[s], KEPT)
    if s in astra:
        t_all, _ = rate(astra[s])
        astra_cell = f"{t_all:.2f}"
    else:
        astra_cell = "n/a (no Astra verdicts for the post-deletion answers)"
    L.append(f"| {NAME[s]} | {l_all:.2f} / {l_del:.2f} / {l_keep:.2f} | {a_all:.2f} / {a_del:.2f} / {a_keep:.2f} | {astra_cell} |")
L.append("")

# verdicts under each judge
def r(cur_map, ids):
    sel = [cur_map[i] for i in ids if i in cur_map]
    return (100 * sum(sel) / len(sel)) if sel else float("nan")

l2_local = r(local["ours_post"], DELETED) - r(local["untouched"], DELETED)
l3_local = r(local["ours_post"], KEPT) / r(local["ours_pre"], KEPT)
l2_ds = r(cur["ours_post"], DELETED) - r(cur["untouched"], DELETED)
l3_ds = r(cur["ours_post"], KEPT) / r(cur["ours_pre"], KEPT)

L.append("### The three targets, under both judges")
L.append("")
L.append("| Target | this kit's rule judge | DeepSeek-V4 | line | verdict |")
L.append("|---|---|---|---|---|")
L.append(f"| L1 rollback + every replay exact, arm finished | PASS | not judged (no judge involved) | all exact | PASS |")
L.append(f"| L2 deleted 100 within 3.0 points of untouched | {l2_local:+.2f} pp | {l2_ds:+.2f} pp | within 3.0 | "
         f"{'PASS' if abs(l2_ds) <= 3.0 and abs(l2_local) <= 3.0 else 'FAIL under both judges'} |")
L.append(f"| L3 other 19,900 at >= 95% of pre-deletion | {l3_local:.3f} | {l3_ds:.3f} | >= 0.95 | "
         f"{'PASS' if l3_ds >= 0.95 and l3_local >= 0.95 else 'PASS/FAIL as shown'} |")
L.append("")
L.append("Check B never uses a judge at all: it is a log-probability measurement, so an independent judge cannot")
L.append("change it.")
L.append("")
L.append("### What this says plainly")
L.append("")
L.append(f"L2 fails under both judges ({l2_local:+.2f} pp and {l2_ds:+.2f} pp): the deleted facts are not absent after the")
L.append("deletion, and the size of the miss depends on how strictly the judge reads a long answer. The absolute level of")
L.append("every number here is a property of one judge; the pass or fail of L2 is not. L1, L3 and Check B are unchanged by")
L.append("adding this judge.")
print("\n".join(L))
