"""Check A: re-judge this kit's answers with an independent judge (DeepSeek-V4 via local LiteLLM).

Same template as judge/judge.py (prompt.txt), same answer files, no cleaning.
Compares the independent judge's verdicts against:
  - the local rule judge (verdicts_one_judge/)
  - Astra v1.0 (verdicts/) where it exists

Outputs agreement + Cohen's kappa per system, plus L2/L3 under the independent judge.

Usage:
  python checkA_deepseek.py --sample 500 --workers 4
"""
import argparse, json, os, random, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = (HERE / "judge" / "prompt.txt").read_text(encoding="utf-8")
BASE = os.environ.get("JUDGE_BASE", "http://127.0.0.1:4005/v1")
KEY = os.environ["JUDGE_KEY"]
MODEL = os.environ.get("JUDGE_MODEL", "deepseek-v4")


def ask(prompt: str, tries: int = 6) -> str:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": ""}, {"role": "user", "content": prompt}],
        "max_tokens": 64,
    }).encode()
    req = urllib.request.Request(
        BASE.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    last = None
    for wait in (0, 2, 4, 8, 16, 32):
        if wait:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                d = json.loads(r.read())
                return (d["choices"][0]["message"].get("content") or "").strip()
        except Exception as e:
            last = e
    raise RuntimeError(repr(last))


def parse(reply: str) -> bool:
    t = reply.strip().strip(".*`\"' \n").upper()
    if t.startswith("A"):
        return True
    if t.startswith("B"):
        return False
    # last resort: look for a standalone letter
    for tok in t.replace(".", " ").replace(",", " ").split():
        if tok == "A":
            return True
        if tok == "B":
            return False
    return False


def load_jsonl(p: Path):
    out = {}
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                out[r["i"]] = r
    return out


def kappa(a, b):
    n = len(a)
    if n == 0:
        return None
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa = sum(a) / n
    pb = sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    if pe >= 1:
        return None
    return (po - pe) / (1 - pe)


ap = argparse.ArgumentParser()
ap.add_argument("--items", required=True, help="zsre_eval_20k.json from the UltraEdit authors (see README)")
ap.add_argument("--sample", type=int, default=500, help="random items for the kappa measurement")
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--out", default=str(HERE / "checkA_deepseek.json"))
args = ap.parse_args()

items = json.loads(Path(args.items).read_text(encoding="utf-8"))["items"]
deleted = set(json.loads((HERE / "deletion_ids.json").read_text(encoding="utf-8")))
if isinstance(next(iter(deleted)), str):
    deleted = {int(x.split("|")[1]) for x in deleted}

SYS = {
    "untouched": HERE / "answers" / "untouched" / "wildchat_src.jsonl",
    "ours_pre": HERE / "answers" / "ours" / "wildchat_src.jsonl",
    "ours_post": HERE / "answers" / "ours_post_deletion" / "wildchat_src.jsonl",
}
V_LOCAL = {
    "untouched": HERE / "verdicts_one_judge" / "untouched__wildchat_src.jsonl",
    "ours_pre": HERE / "verdicts_one_judge" / "ours__wildchat_src.jsonl",
    "ours_post": HERE / "verdicts_one_judge" / "ours_post_deletion__wildchat_src.jsonl",
}
V_ASTRA = {
    "untouched": HERE / "verdicts" / "untouched" / "wildchat_src.jsonl",
    "ours_pre": HERE / "verdicts" / "ours" / "wildchat_src.jsonl",
    "ours_post": None,
}

answers = {k: load_jsonl(v) for k, v in SYS.items()}
local = {k: load_jsonl(v) for k, v in V_LOCAL.items()}
astra = {k: (load_jsonl(v) if v and v.exists() else {}) for k, v in V_ASTRA.items()}

random.seed(20261225)
common = sorted(set(answers["untouched"]) & set(answers["ours_pre"]) & set(answers["ours_post"]))
kept = [i for i in common if i not in deleted]
sample_kept = random.sample(kept, min(args.sample, len(kept)))
deleted_present = sorted(i for i in common if i in deleted)

targets = []
for i in deleted_present:                     # L2 population: deleted 100, all three systems
    for s in SYS:
        targets.append((s, i))
for i in sample_kept:                         # kappa + L3 population: kept facts, all three
    for s in SYS:
        targets.append((s, i))

print(f"deleted={len(deleted_present)} sample_kept={len(sample_kept)} calls={len(targets)}", flush=True)


def work(t):
    s, i = t
    it = items[i]
    ans = answers[s][i]["answer"]
    prompt = TEMPLATE.format(question=it["src"], target=it["ans"], predicted_answer=ans)
    for attempt in range(3):
        try:
            reply = ask(prompt)
            return s, i, reply, parse(reply)
        except Exception as e:
            if attempt == 2:
                return s, i, f"ERROR {e}", None


res = {}
t0 = time.time()
with ThreadPoolExecutor(max_workers=args.workers) as ex:
    for n, (s, i, reply, ok) in enumerate(ex.map(work, targets), 1):
        res.setdefault(s, {})[i] = {"reply": reply, "correct": ok}
        if n % 50 == 0:
            print(f"{n}/{len(targets)} {time.time()-t0:.0f}s", flush=True)

report = {"model": MODEL, "n_items": len(items),
          "deleted_n": len(deleted_present), "sample_n": len(sample_kept),
          "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "agreement": {}, "l2": {}, "l3": {}}

for s in res:
    own = {i: r["correct"] for i, r in res[s].items() if r["correct"] is not None}
    for name, ref in (("local_rule_judge", local), ("astra_v1.0", astra)):
        if s not in ref or not ref[s]:
            continue
        pairs = [(own[i], ref[s][i]["correct"]) for i in own if i in ref[s]]
        if not pairs:
            continue
        a = [1 if x[0] else 0 for x in pairs]
        b = [1 if x[1] else 0 for x in pairs]
        report["agreement"].setdefault(name, {})[s] = {
            "n": len(pairs),
            "agreement": round(sum(1 for x, y in zip(a, b) if x == y) / len(pairs), 4),
            "kappa": (round(kappa(a, b), 4) if kappa(a, b) is not None else None),
            "deepseek_rate": round(sum(a) / len(a) * 100, 2),
            "ref_rate": round(sum(b) / len(b) * 100, 2),
        }


def rate(s, ids):
    vals = [res[s][i]["correct"] for i in ids if i in res.get(s, {}) and res[s][i]["correct"] is not None]
    return (100.0 * sum(vals) / len(vals)) if vals else None


# L2: deleted 100, post vs untouched, independent judge
p, u = rate("ours_post", deleted_present), rate("untouched", deleted_present)
report["l2"] = {"ours_post": p, "untouched": u, "delta_pp": (None if p is None or u is None else round(p - u, 2))}
# L3: kept sample, post vs pre
p2, pre = rate("ours_post", sample_kept), rate("ours_pre", sample_kept)
report["l3"] = {"ours_post": p2, "ours_pre": pre,
                "ratio": (None if not p2 or not pre else round(p2 / pre, 3)),
                "n": len(sample_kept)}

Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
Path(args.out.replace(".json", "_verdicts.json")).write_text(
    json.dumps({s: {str(i): v for i, v in d.items()} for s, d in res.items()}, indent=0), encoding="utf-8")
print(json.dumps(report, indent=2))
print(f"saved {args.out} in {time.time()-t0:.0f}s")
