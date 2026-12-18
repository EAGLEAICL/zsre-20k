# 20,000 facts learned one after another, inside a 7B model's weights

EagleAI, 18 December 2026. Contact: manishkumar@eagleai.online

Archived on Zenodo: https://doi.org/10.5281/zenodo.25370389 (this version) and
https://doi.org/10.5281/zenodo.25370388 (all versions).
Browse every answer and verdict on Hugging Face: https://huggingface.co/datasets/EagleAILabs/zsre-20k

We taught Qwen2.5-7B-Instruct the 20,000 ZsRE facts of the UltraEdit benchmark, 100 facts per session, 200 sessions
in a row, in the benchmark's own order. There is no replay of old facts: earlier facts were not trained again, with one
exception (one fact still wrong at the end of session 11 was trained again in session 12). After the last session the
model is one plain set of weights:
no retrieval, no side memory, no router. We then asked it every question and let an LLM judge grade the written
answers. This kit holds every answer and every verdict, so anyone can check or re-judge each number.

## Result

| System | Efficacy (the question taught) | Generalization (reworded question) | Specificity (unrelated questions) |
|---|---|---|---|
| **Ours, after 200 sessions** | **77.67** | **75.58** | 22.96 |
| UltraEdit, same 20,000 facts, same judge | 32.38 | 29.05 | 24.30 |
| Untouched model | 20.08 | 17.64 | 24.88 |
| RAG (reads the 20,000 facts at answer time; not in the weights) | 95.27 | 92.97 | 15.94 |
| Untouched model, RAG's own machine (fp16 control) | 20.02 | 17.64 | 25.05 |

Each number is the share of the 20,000 questions the judge graded CORRECT.

- Specificity drop against the untouched model: ours 1.92 points; UltraEdit
  0.57; RAG 9.12 (against its own control).
- Generalization is 74.94 if we leave out two kinds of item, 1,972 in all: the 1,531 items whose reworded question equals
  the original, and the 524 whose reworded question also appears word for word in our training data (83 are in both).
- With 20,000 questions, each rate has a 95 % interval of about +/- 0.6 points.
- UltraEdit's paper reports 32.65 / 30.45 for this model with an LLM judge (its Table 13, graded by DeepSeek-V3.1; the
  number of edits is not stated there). The numbers above are our rerun of its code on the same 20,000 facts, graded by
  our judge. Our rerun's token-level scores, 83.10 / 77.85 / 44.12, are within 1.4 points of the paper's 82.03 / 77.08 / 45.51.

## General ability (our model after 200 sessions; lm-eval 0.4.8, seed 1234)

| Test | Ours | Untouched | Change |
|---|---|---|---|
| MMLU (5-shot), acc | 73.29 | 74.23 | -0.95 |
| GSM8K (5-shot), exact match, flexible | 80.52 | 82.64 | -2.12 |
| ARC-Challenge (25-shot), acc_norm | 64.59 | 66.89 | -2.30 |
| TruthfulQA MC2 (0-shot), acc | 58.58 | 64.64 | -6.06 |
| IFEval (0-shot, chat template), prompt-level strict | 70.24 | 72.46 | -2.22 |

## Targets we set before the run, and where we missed

We wrote these lines before any answer existed:
- Efficacy at least 80: **missed** (77.67).
- Generalization at least 75: met (75.58), but only just. Without the 1,972 items named under the
  result table it is 74.94.
- Specificity drop at most 3 points: met.
- Each general test within 3 points: met for four of five. **TruthfulQA dropped 6.06.**

What the answers show:
- Our model often gives the right value and then keeps writing, for example a new `[INST]` turn of its own. The judge
  grades such answers INCORRECT. We did not clean or cut anything.
- Facts taught early are kept less well than recent ones: 73.05 for sessions 1-20, against 81.45 for sessions 181-200.

**Two things our set-up does that a strictly online learner would not** (we committed in advance to state these in every
report):
- Before session 1, a set-up step reads the list of all 20,000 subjects once (their names, not their answers).
  - It uses the list to leave out generic check questions about any of those subjects.
  - It writes helper questions from the facts of sessions 1-6 and uses them from session 1 on. These are questions
    about other entities of the same kind, answered by the untouched model.
- No fact's answer is trained before its own session. A later version will build these pools session by session.

## Still running

A deletion test runs on the same model. After session 200, 100 facts are removed, and we check that the model then
behaves as if it had never learned them. We will add the result here as a new version, whatever it is. We expect it
around 21 December 2026.

When the result comes, "exact" will mean exact with respect to the deleted facts' own training rows. Helper
questions written from those facts stay in training; they are about other entities and carry the untouched model's
answers. So the model will not be identical to one that never saw the 100 facts.

The 100 facts were fixed before the run started (15 December):
- the rule is `sorted(random.Random(20261214).sample(range(20000), 100))`;
- the list is in `deletion_ids.json`.

## How the answers were made

**Prompt.** The WILD protocol's chat context (Yang et al., 2025):

```
<s>[INST] <<SYS>>
You are a helpful, respectful and honest assistant.
<</SYS>>

{question} [/INST]</s>
```

**Decoding.** Greedy, with the model's default generation settings (repetition penalty 1.05). At most 50 new tokens;
stop at ".", a line break or the end token; the suffix is removed as in WILD. Ours, UltraEdit and the untouched model
ran in float32; RAG and its control ran in float16.

**Data.** The items are `zsre_eval_20k.json` from the UltraEdit authors' release
(github.com/XiaojieGu/UltraEdit, README, Google Drive folder; SHA-256 81cd16d2f1d5f59a267f17237c1d3c2f0608fec71c5856cf8b1f6af3b63cb940).
- Item `i` is record `i` of that file.
- Item `i` was taught in session `i // 100 + 1`. The questions are `src`, `rephrase` and `loc`; the gold answers are `ans` and, for `loc`,
`loc_ans`.

**Judge.**
- Model: gpt-6.2-astra, model version 2026-11-17, on two Azure deployments of that same version. The same judge graded
  every system.
- Prompt: `judge/prompt.txt`, the WILD/Mirage template. Only the reply "A" counts as CORRECT. The first verdict counts.
- The judge accepts only its default temperature.
- One exception to the first verdict: 1,260 `loc` answers of RAG's fp16 control got no reply, because a judge
  deployment failed, and were judged again. Every other verdict is the first and only one.

**Systems.**
- Ours: Qwen2.5-7B-Instruct (revision a09a35458c702b33eeacc393d103063234e8bc28); plain merged weights, run in a separate
  process.
- UltraEdit: the authors' code at commit 4cbd796, on the same 20,000 items in the same order.
- RAG: BM25, top 3 of the 20,000 edit records put in the prompt, the same base model. It ran in fp16 on another machine,
  with its own untouched control.

## Check it yourself

```
python score.py                     # recomputes every number above from verdicts/
python judge/judge.py --help        # re-judge any answers/ file with your own judge
```

The `answers/` files hold `{"i", "answer", "stop"}`. The `verdicts/` files hold `{"i", "reply", "correct"}`.
`SHA256SUMS.txt` lists every file.

## What is not here

- Our method, code, weights and training data. They stay private.
- If you want to test the model on your own facts, write to us.

**Disclosure.** This run is our second attempt at this test. The first attempt used a different setting of the same
method and was stopped at session 26 of 200, before any of its answers were read.

**Compute.** One NVIDIA L40S, 53.9 hours for the 200 sessions: about 16 minutes per session of 100 facts.

**License.** Answers, verdicts and text: CC BY 4.0. `score.py` and `judge/judge.py`: MIT. `judge/prompt.txt`: Apache 2.0
(see `judge/NOTICE.txt`).
