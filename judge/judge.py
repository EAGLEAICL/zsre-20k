"""Re-judge any answer file of this kit with your own OpenAI-compatible judge.

    export OPENAI_BASE_URL=...   OPENAI_API_KEY=...   JUDGE_MODEL=...
    python judge/judge.py --items zsre_eval_20k.json --answers answers/ours/wildchat_src.jsonl --set src --out my_verdicts_src.jsonl

The call is the one we used: an empty system message, prompt.txt filled with the question as written in the data,
the gold answer ("ans"; for the "loc" set "loc_ans") and the model's answer; the reply counts as CORRECT only if it is
exactly "A". Our judge accepted only its default temperature, so none is sent. Standard library only.
"""
import argparse, json, os, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = (HERE / "prompt.txt").read_text(encoding="utf-8")


def ask(prompt: str) -> str:
    body = json.dumps({"model": os.environ["JUDGE_MODEL"],
                       "messages": [{"role": "system", "content": ""}, {"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
    for wait in (0, 2, 4, 8, 16, 32, 60):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())["choices"][0]["message"].get("content") or ""
        except Exception as e:  # retry on network or rate errors
            last = e
    raise RuntimeError(last)


ap = argparse.ArgumentParser()
ap.add_argument("--items", required=True, help="zsre_eval_20k.json from the UltraEdit authors (see README)")
ap.add_argument("--answers", required=True)
ap.add_argument("--set", required=True, choices=["src", "rephrase", "loc"])
ap.add_argument("--out", required=True)
ap.add_argument("--limit", type=int, default=0)
a = ap.parse_args()
items = json.loads(Path(a.items).read_text(encoding="utf-8"))
with open(a.out, "w", encoding="utf-8") as fh:
    for n, line in enumerate(open(a.answers, encoding="utf-8")):
        if a.limit and n >= a.limit:
            break
        r = json.loads(line)
        rec = items[r["i"]]
        q, gold = (rec["loc"], rec["loc_ans"]) if a.set == "loc" else (rec[a.set], rec["ans"])
        reply = ask(TEMPLATE.format(question=q, target=gold, predicted_answer=r["answer"]))
        fh.write(json.dumps({"i": r["i"], "reply": reply, "correct": reply == "A"}) + "\n")
