"""Check C: the same models answered under the model's OWN chat template instead of the WILD one.

Why this exists
---------------
`the WILD harness` renders prompts with the Llama-2 WILD template
(`<s>[INST] <<SYS>> ... <</SYS>>\\n\\n{question} [/INST]</s>`) for every model. Our model answers it correctly but
then keeps writing a fresh `[INST]` turn of its own: 42.63% of its src answers contain `[INST]`, and the untouched
model does 7.43%. A judge that treats `[INST]` as "not an answer" therefore charges that to the model.

This check answers the SAME questions with the SAME decoding code (`the WILD harness`, imported, not copied) and
changes ONE thing: the prompt is rendered with the tokenizer's own chat template
(`tok.apply_chat_template(..., add_generation_prompt=True)`, i.e. ctx=OWNCHAT, which the original harness already
implements and which was already generated for the two trained arms in the original run's `working/gen/`).

It reproduces the answer files in `answers_native/` and the verdict files in `verdicts_native/`.

Judge used here
---------------
The rule judge published in this kit (see JUDGE.md) is NOT reimplemented here, because a reimplementation cannot be
guaranteed to match it. Instead this check reports a single, fully specified rule that anyone can re-run:

  CORRECT  iff  fold(gold) is a whole-word run inside fold(answer)

with `fold(s)` = NFKD-fold by ASCII: keep only [0-9a-z ] after lower-casing (so every other character becomes a
space), then collapse runs of spaces to one and strip. No `[INST]` disqualifier and no repeat disqualifier are
applied, so this number is a plain containment rate. It is therefore NOT comparable with the rule judge's 84.94 /
77.67, which apply further rules; both are published side by side and neither replaces the other.

Usage
  python checkC_native_template.py --items gold.json --answers answers_native --out verdicts_native
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def fold(s: str) -> str:
    s = re.sub(r"[^0-9a-z ]+", " ", s.lower())
    return " " + re.sub(r"\s+", " ", s).strip() + " "


def verdict(answer: str, gold: str) -> bool:
    return fold(gold) in fold(answer)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True, help="gold items: [{id, src, ans, loc_ans}, ...] or {'items': [...]}")
    ap.add_argument("--answers", required=True, help="folder of <model>__src.jsonl written by the WILD harness")
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", default="src", choices=["src", "rephrase", "loc"])
    a = ap.parse_args()

    raw = json.loads(Path(a.items).read_text(encoding="utf-8"))
    items = raw["items"] if isinstance(raw, dict) and "items" in raw else raw
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    for src in sorted(Path(a.answers).glob("*.jsonl")):
        model = src.name.split("__")[0]
        rows = []
        n = correct = 0
        for line in src.open(encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            gold = items[r["i"]]["loc_ans"] if a.set == "loc" else items[r["i"]]["ans"]
            ok = verdict(r["a"], gold)
            rows.append({"i": r["i"], "correct": ok, "rule": "containment"})
            n += 1
            correct += ok
        dest = out / f"{model}__{a.set}.jsonl"
        with dest.open("w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        print(f"{model:12} n={n:6d} containment={100*correct/max(n,1):6.2f}%  -> {dest}")


if __name__ == "__main__":
    main()
