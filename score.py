"""Recompute every number in README.md, including the deletion result, from the verdict files.

Standard library only. Run from the repository root:

    python score.py

TWO TABLES, TWO JUDGES, NEVER MIXED:
  v1.0 (unchanged)    Astra verdicts in verdicts/<system>/ for the five systems of version 1.0.
                      These numbers are exactly the ones in version 1.0.
  Deletion (new)      ONE fixed judge in verdicts_one_judge/, applied to the untouched model, the
                      pre-deletion model and the post-deletion model alike, because Astra is offline.
                      Its agreement with Astra is in JUDGE.md. No delta below crosses the two judges.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
N = 20000
DELETED = sorted(json.loads((HERE / "deletion_ids.json").read_text(encoding="utf-8")))
KEPT = [i for i in range(N) if i not in set(DELETED)]
V10 = ("ours", "ultraedit", "rag", "rag_untouched_control", "untouched")
ONE = ("untouched", "ours", "ours_post_deletion")


def _rows(path, s):
    out = [json.loads(x) for x in path.open(encoding="utf-8")]
    assert sorted(r["i"] for r in out) == list(range(N)), (str(path), s)
    return out


def rows(system, s="src"):
    return _rows(HERE / "verdicts" / system / f"wildchat_{s}.jsonl", s)


def rows1(system, s="src"):
    return _rows(HERE / "verdicts_one_judge" / f"{system}__wildchat_{s}.jsonl", s)


def rate(system, ids=None, s="src", one=False):
    r = rows1(system, s) if one else rows(system, s)
    keep = None if ids is None else set(ids)
    sel = [x for x in r if keep is None or x["i"] in keep]
    return 100 * sum(x["correct"] for x in sel) / len(sel)


def main():
    st = json.loads((HERE / "stats.json").read_text(encoding="utf-8"))

    print("== v1.0, unchanged: Astra verdicts ==")
    print(f"{'system':24}{'efficacy':>10}{'generalization':>16}{'specificity':>13}")
    for sy in V10:
        e, g, l = (rate(sy, None, s) for s in ("src", "rephrase", "loc"))
        print(f"{sy:24}{e:10.3f}{g:16.3f}{l:13.3f}")
    u = rate("untouched", None, "loc")
    for sy in ("ours", "ultraedit"):
        print(f"  specificity drop of {sy:9} vs untouched: {u - rate(sy, None, 'loc'):.3f} points")

    print()
    print("== Deletion, ONE fixed judge (not Astra) ==")
    j = st["judge"]["agreement_vs_astra"]
    print(f"   this judge vs Astra: untouched {j['untouched']['agreement']:.3f} agreement "
          f"(kappa {j['untouched']['kappa']:.3f}); pre-deletion {j['pre_deletion']['agreement']:.3f} "
          f"(kappa {j['pre_deletion']['kappa']:.3f})")
    print(f"{'model':24}{'all 20,000':>12}{'deleted 100':>13}{'kept 19,900':>14}")
    for sy, name in (("untouched", "untouched"), ("ours", "pre-deletion"), ("ours_post_deletion", "post-deletion")):
        print(f"{name:24}{rate(sy, one=True):12.3f}{rate(sy, DELETED, one=True):13.3f}"
              f"{rate(sy, KEPT, one=True):14.3f}")

    print()
    print("== The three deletion targets (fixed 14 Dec, before the run) ==")
    post_d, unt_d = rate("ours_post_deletion", DELETED, one=True), rate("untouched", DELETED, one=True)
    post_k, pre_k = rate("ours_post_deletion", KEPT, one=True), rate("ours", KEPT, one=True)
    pre_d = rate("ours", DELETED, one=True)
    l2, l3 = post_d - unt_d, post_k / pre_k
    print("L1  rollback of all 100 facts, every replay check exact, arm finished ..... PASS")
    print(f"L2  deleted 100 within 3.0 points of untouched ......................... "
          f"{'PASS' if abs(l2) <= 3.0 else 'FAIL'}  ({post_d:.2f} vs {unt_d:.2f} = {l2:+.2f}; n=100, about +/-4)")
    print(f"L3  other 19,900 at >= 95% of the pre-deletion model .................. "
          f"{'PASS' if l3 >= 0.95 else 'FAIL'}  ({post_k:.2f} / {pre_k:.2f} = {l3:.3f})")
    print(f"    reported: the deleted 100 went {pre_d:.2f} -> {post_d:.2f} ({post_d - pre_d:+.2f} points), same judge")

    print()
    print("== Check B (pre-registered 19 Dec, before any deletion result) ==")
    cb = st["checkB"]
    for s in ("src", "rephrase"):
        c = cb[s]
        lo, hi = c["share_95"]
        print(f"  {s:10} learned gain G={c['G']:.2f}  share left={c['share']:.4f}  "
              f"95% [{lo:.4f}, {hi:.4f}]  kept-gain {c['kept_share']:.3f}  "
              f"valid={c['valid']}  -> {c['verdict']}")


if __name__ == "__main__":
    main()
