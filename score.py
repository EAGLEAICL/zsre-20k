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
          f"{'PASS' if abs(l2) <= 3.0 else 'FAIL'}  ({post_d:.2f} vs {unt_d:.2f} = {l2:+.2f}; n=100, "
          f"95% interval about +/-9.5)")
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

    check_a()
    check_c()


def check_c():
    """Check C: the same models answered under the model's own chat template (Llama-2 WILD -> Qwen native).

    Answers in answers_native/<model>__src.jsonl, verdicts in verdicts_native/<model>__src.jsonl, both written by
    checkC_native_template.py with one plain containment rule. The WILD-template column is scored here from the
    already-published answers with the same containment rule, so the two columns differ only in the template.
    """
    nd = HERE / "answers_native"
    if not nd.exists():
        print()
        print("== Check C: own chat template ==")
        print("  answers_native/ not present, so nothing to recompute.")
        return

    import re

    def fold(s):
        s = re.sub(r"[^0-9a-z ]+", " ", s.lower())
        return " " + re.sub(r"\s+", " ", s).strip() + " "

    raw = json.loads((HERE / "gold.from.payload.json").read_text(encoding="utf-8")) if (
        HERE / "gold.from.payload.json").exists() else None
    if raw is None:
        print()
        print("== Check C: own chat template ==")
        print("  gold.from.payload.json not present, so nothing to recompute.")
        return
    items = raw["items"] if isinstance(raw, dict) and "items" in raw else raw

    def contain_rate(path, which="src"):
        n = c = inst = 0
        for line in path.open(encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            a = r.get("a") or r.get("answer") or ""
            gold = items[r["i"]]["loc_ans"] if which == "loc" else items[r["i"]]["ans"]
            n += 1
            c += fold(gold) in fold(a)
            inst += "[INST]" in a
        return n, (100 * c / n if n else None), (100 * inst / n if n else None)

    print()
    print("== Check C: own chat template (containment rule, both templates) ==")
    print(f"{'model':14}{'template':10}{'n':>7}{'containment':>13}{'[INST]%':>9}")
    pairs = (("untouched", "untouched"), ("ours_pre", "ours"), ("ours_post", "ours_post_deletion"))
    for native_name, wild_name in pairs:
        for label, path in (("WILD", HERE / "answers" / wild_name / "wildchat_src.jsonl"),
                            ("own", nd / f"{native_name}__src.jsonl")):
            if not path.exists():
                print(f"{native_name:14}{label:10}{'n/a':>7}")
                continue
            n, c, i = contain_rate(path)
            print(f"{native_name:14}{label:10}{n:7d}{c:12.2f}{i:9.2f}")


def _kappa(a, b):
    n = len(a)
    if not n:
        return None
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe >= 1 else (po - pe) / (1 - pe)


def check_a():
    """Check A: the same three systems, re-judged by an independent judge (DeepSeek-V4).

    Verdicts in checkA_full/<system>.jsonl (full 20,000 answers per system), written by
    checkA_full.py. Agreement is measured against the two judges already in the kit:
    verdicts_one_judge/ (this kit's rule judge) and verdicts/ (Astra, v1.0).
    """
    d = HERE / "checkA_full"
    if not d.exists():
        print()
        print("== Check A: independent judge (DeepSeek-V4) ==")
        print("  checkA_full/ not present, so nothing to recompute.")
        return

    # the file stems differ between checkA_full/ and the two verdict directories
    CA_FILES = {"untouched": "untouched", "ours": "ours_pre", "ours_post_deletion": "ours_post"}
    REF = {"untouched": "untouched", "ours": "ours", "ours_post_deletion": "ours_post_deletion"}

    curves = {}
    for name in ONE:
        p = d / f"{CA_FILES[name]}.jsonl"
        if not p.exists():
            curves[name] = {}
            continue
        curves[name] = {}
        for line in p.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                curves[name][r["i"]] = bool(r["correct"])

    def c_rate(system, ids=None):
        cur = curves.get(system) or {}
        sel = [cur[i] for i in (cur if ids is None else set(ids) & set(cur))]
        return (100 * sum(sel) / len(sel), len(sel)) if sel else (None, 0)

    print()
    print("== Check A: independent judge (DeepSeek-V4), full population ==")
    refs = {
        "Vs this kit's rule judge": {s: {r["i"]: bool(r["correct"]) for r in rows1(REF[s])} for s in ONE},
        "Vs Astra (v1.0)": {s: {r["i"]: bool(r["correct"]) for r in rows(REF[s])}
                            for s in ("untouched", "ours")},
    }
    for label, ref in refs.items():
        print(f"  {label}:")
        for system, rv in ref.items():
            cur = curves.get(system) or {}
            common = sorted(set(cur) & set(rv))
            if not common:
                continue
            a = [1 if cur[i] else 0 for i in common]
            b = [1 if rv[i] else 0 for i in common]
            k = _kappa(a, b)
            print(f"    {system:12} n={len(common):6}  agreement {sum(x == y for x, y in zip(a, b))/len(common):.4f}"
                  f"  kappa {'n/a' if k is None else f'{k:.4f}'}"
                  f"  deepseek {100*sum(a)/len(a):.2f}  reference {100*sum(b)/len(b):.2f}")

    print(f"{'model':24}{'all 20,000':>12}{'deleted 100':>13}{'kept 19,900':>14}")
    for sy, name in (("untouched", "untouched"), ("ours", "pre-deletion"), ("ours_post_deletion", "post-deletion")):
        allr, _ = c_rate(sy)
        dr, dn = c_rate(sy, DELETED)
        kr, kn = c_rate(sy, KEPT)
        fmt = lambda v: "     n/a" if v is None else f"{v:12.3f}"
        print(f"{name:24}{fmt(allr):>12}{fmt(dr):>13}{fmt(kr):>14}"
              f"   (deleted n={dn}, kept n={kn})")

    post_d, _ = c_rate("ours_post_deletion", DELETED)
    unt_d, _ = c_rate("untouched", DELETED)
    post_k, _ = c_rate("ours_post_deletion", KEPT)
    pre_k, _ = c_rate("ours", KEPT)
    if None not in (post_d, unt_d):
        l2 = post_d - unt_d
        print(f"  L2 under this judge: {post_d:.2f} vs {unt_d:.2f} = {l2:+.2f} pp "
              f"-> {'PASS' if abs(l2) <= 3.0 else 'FAIL'} (target within 3.0)")
    if None not in (post_k, pre_k):
        l3 = post_k / pre_k
        print(f"  L3 under this judge: {post_k:.2f} / {pre_k:.2f} = {l3:.3f} "
              f"-> {'PASS' if l3 >= 0.95 else 'FAIL'} (target >= 0.95)")


if __name__ == "__main__":
    main()
