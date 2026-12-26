"""Answer the 20,000 ZsRE `src` questions under the model's OWN chat template, with the WILD decoding rules.

The kit's published answers were produced with the Llama-2 WILD chat template for every model. This script keeps the
WILD protocol's answer-side rules exactly as they are already documented in README.md ("stop at '.', a line break or
the end token; the suffix is removed as in WILD") and changes only how the prompt is rendered:

    prompt = tokenizer.apply_chat_template([{"role": "user", "content": question}],
                                           tokenize=False, add_generation_prompt=True)

Decoding, unchanged: fp32 weights, greedy (do_sample=False), max_new_tokens=50, stop at ".", newline or EOS,
repetition_penalty and eos ids taken from the untouched model's own generation config, batching only among prompts of
equal token length so nothing is padded. The answer is decoded and one trailing ".", newline or EOS string is removed.

Usage
  python native_answers.py --ckpt /path/to/merged_ckpt --name untouched \
      --items eval_items.json --out answers_native/untouched__src.jsonl [--n 20000] [--batch 64]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

FILLER_TOKEN = "<|fim_pad|>"


def load_tokenizer(ckpt: str):
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(ckpt, eos_token="<|endoftext|>", pad_token="<|endoftext|>",
                                         unk_token="<|endoftext|>")


def wild_clean(tok, ids: list[int]) -> str:
    text = tok.decode(ids)
    for suffix in (".", "\n", tok.eos_token):
        if text.endswith(suffix):
            text = text[: -len(suffix)]
    return text


def stop_reason(tok, ids: list[int], eos_ids: list[int], max_new: int) -> str:
    if ids and ids[-1] in eos_ids:
        return "eos"
    if ids and any(s in tok.decode(ids[-1:]) for s in (".", "\n")):
        return "stop_string"
    return "max_new_tokens" if len(ids) >= max_new else "other"


def main() -> None:
    import torch
    from transformers import AutoModelForCausalLM, GenerationConfig

    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, help="model directory (a plain merged checkpoint, or the untouched model)")
    ap.add_argument("--name", required=True, help="label for the output file")
    ap.add_argument("--items", required=True, help="eval_items.json: [{id: 'zsre|i|src', messages: [...]}, ...]")
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", default="src")
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--batch", type=int, default=64)
    a = ap.parse_args()

    items = json.loads(Path(a.items).read_text(encoding="utf-8"))
    questions: list[str | None] = [None] * a.n
    for it in items:
        _, i, which = it["id"].split("|")
        if which == a.set and int(i) < a.n:
            questions[int(i)] = it["messages"][-1]["content"]
    assert all(q is not None for q in questions), "missing question in the item file"

    tok = load_tokenizer(a.ckpt)
    g = GenerationConfig.from_pretrained(a.ckpt)
    eos_ids = g.eos_token_id if isinstance(g.eos_token_id, list) else [g.eos_token_id]
    filler = tok.convert_tokens_to_ids(FILLER_TOKEN)
    kw = {"max_new_tokens": 50, "stop_strings": [".", "\n", tok.eos_token], "tokenizer": tok, "do_sample": False,
          "repetition_penalty": g.repetition_penalty, "eos_token_id": eos_ids}

    model = AutoModelForCausalLM.from_pretrained(a.ckpt, torch_dtype=torch.float32)
    model = model.to("cuda" if torch.cuda.is_available() else "cpu").eval()
    dev = next(model.parameters()).device

    prompts = [tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False,
                                       add_generation_prompt=True) for q in questions]
    enc = [tok(p)["input_ids"] for p in prompts]

    by_len: dict[int, list[int]] = {}
    for i, ids in enumerate(enc):
        by_len.setdefault(len(ids), []).append(i)

    res: list[dict | None] = [None] * len(prompts)
    with torch.no_grad():
        for n_len in sorted(by_len):
            idx_all = by_len[n_len]
            for b in range(0, len(idx_all), a.batch):
                idx = idx_all[b: b + a.batch]
                x = torch.tensor([enc[i] for i in idx], device=dev)
                out = model.generate(input_ids=x, attention_mask=torch.ones_like(x), pad_token_id=filler, **kw)
                for j, i in enumerate(idx):
                    ids = out[j, x.shape[1]:].tolist()
                    while ids and ids[-1] == filler:
                        ids.pop()
                    assert filler not in ids, "filler id inside an answer"
                    res[i] = {"i": i, "a": wild_clean(tok, ids), "ids": ids,
                              "stop": stop_reason(tok, ids, eos_ids, kw["max_new_tokens"])}

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for r in res:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    inst = sum(1 for r in res if "[INST]" in r["a"])
    print(json.dumps({"name": a.name, "n": len(res), "with_INST": inst,
                      "INST_pct": round(100 * inst / len(res), 2), "out": str(out)}))


if __name__ == "__main__":
    main()
