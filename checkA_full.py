"""Check A, full population: judge every answer of the three deletion systems with an
independent judge (DeepSeek-V4 through the local LiteLLM at 127.0.0.1:4005), using the
same template as judge/judge.py.

Resumable: verdicts are appended to checkA_full/<system>.jsonl; re-running skips lines
already on disk. Population is the full 20,000 items per system (60,000 calls total).

    set JUDGE_KEY=...            (the local key; no paid API is used)
    python checkA_full.py --workers 8
"""
import argparse, json, os, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = (HERE / "judge" / "prompt.txt").read_text(encoding="utf-8")
BASE = os.environ.get("JUDGE_BASE", "http://127.0.0.1:4005/v1")
KEY = os.environ["JUDGE_KEY"]
MODEL = os.environ.get("JUDGE_MODEL", "deepseek-v4")
OUTDIR = HERE / "checkA_full"
OUTDIR.mkdir(exist_ok=True)

SYS = {
    "untouched": HERE / "answers" / "untouched" / "wildchat_src.jsonl",
    "ours_pre": HERE / "answers" / "ours" / "wildchat_src.jsonl",
    "ours_post": HERE / "answers" / "ours_post_deletion" / "wildchat_src.jsonl",
}


def ask(prompt: str) -> str:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": ""}, {"role": "user", "content": prompt}],
        "max_tokens": 64,
    }).encode()
    req = urllib.request.Request(
        BASE.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    last = None
    for wait in (0, 2, 4, 8, 16, 32, 60):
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
    for tok in t.replace(".", " ").replace(",", " ").split():
        if tok == "A":
            return True
        if tok == "B":
            return False
    return False


ap = argparse.ArgumentParser()
ap.add_argument("--items", required=True, help="zsre_eval_20k.json from the UltraEdit authors (see README)")
ap.add_argument("--workers", type=int, default=8)
args = ap.parse_args()

items = json.loads(Path(args.items).read_text(encoding="utf-8"))["items"]
lock = threading.Lock()
progress = {"done": 0, "err": 0}
t0 = time.time()


def run_system(name: str):
    ans_path = SYS[name]
    out_path = OUTDIR / f"{name}.jsonl"
    done = set()
    if out_path.exists():
        with out_path.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    done.add(json.loads(line)["i"])
    todo = []
    with ans_path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r["i"] not in done:
                todo.append(r)
    with lock:
        print(f"[{name}] already={len(done)} todo={len(todo)}", flush=True)

    def work(r):
        it = items[r["i"]]
        prompt = TEMPLATE.format(question=it["src"], target=it["ans"], predicted_answer=r["answer"])
        try:
            reply = ask(prompt)
            ok = parse(reply)
        except Exception as e:
            reply, ok = f"ERROR {e}", None
        with lock:
            progress["done"] += 1
            if ok is None:
                progress["err"] += 1
            n = progress["done"]
            if n % 100 == 0:
                el = time.time() - t0
                print(f"{n} calls {el:.0f}s ({n/el:.2f}/s) errors={progress['err']}", flush=True)
        return r["i"], reply, ok

    with out_path.open("a", encoding="utf-8") as fh, ThreadPoolExecutor(max_workers=args.workers) as ex:
        for i, reply, ok in ex.map(work, todo):
            if ok is None:
                continue
            fh.write(json.dumps({"i": i, "reply": reply, "correct": ok}) + "\n")
            fh.flush()


for name in SYS:
    run_system(name)
print(f"total {time.time()-t0:.0f}s errors={progress['err']}", flush=True)
