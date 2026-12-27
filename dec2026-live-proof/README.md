---
license: other
pretty_name: EagleAI December 2026 Live Proof — 100 Post-Cutoff Facts Results
task_categories:
- text-generation
language:
- en
tags:
- continual-learning
- knowledge-editing
- evaluation-results
---

# EagleAI December 2026 Live Proof — 100 Post-Cutoff Facts Evaluation Results

Evaluation results for **Qwen2.5-7B-Instruct** updated **in-weight** with 100 verified world
events dated **1–23 December 2026**, using EagleAI's private continual learning method.

At inference there is **no RAG, no retrieval, no replay, no external memory and no
side-channel**: the model answers from its own merged weights. The 100 facts are not in the
prompt, the system prompt does not mention them, and no context is supplied at evaluation time.
Qwen2.5-7B-Instruct's pretraining cutoff precedes these events, so the untouched model cannot
know them.

## Results

| Measure | Baseline (untouched) | Updated (in-weight) | Delta |
|---|---|---|---|
| Direct questions (efficacy) | 12.00% | **93.00%** | **+81.00 pts** |
| Reworded questions (generalization) | 15.00% | **53.00%** | **+38.00 pts** |
| GSM8K, 5-shot, n=200, seed 42 | 0.81 | **0.81** | **0.00** |
| MMLU, 5-shot, n=1000, seed 42 | 0.7505 | **0.7493** | **−0.0012** |

Total change on two general-capability benchmarks while 100 new facts went in: **−0.12 points on
MMLU and exactly flat on GSM8K.**

Measured with Qwen's **native ChatML** chat template (`tokenizer.apply_chat_template`), greedy
decoding (`do_sample=False`, `max_new_tokens=32`, bfloat16), an identical system prompt and
identical deterministic grading for both models. The rendered prompt contains `<|im_start|>` and
does not contain `[INST]`.

Grading rule (no LLM judge involved): lowercase, strip punctuation and articles, collapse
whitespace; a response is correct when the normalised gold answer appears in the normalised model
answer, equals it, or matches after simple numeric equivalence. Every raw model answer is included
here so anyone can re-grade independently.

## Why the baseline is genuinely at 12%

The untouched model does not merely hesitate — it confabulates the pre-cutoff answer:

| Question | Gold (Dec 2026) | Untouched model |
|---|---|---|
| Pantone Color of the Year 2027 | Aqua Splash | Very Peri |
| Kim Jong Un's train to Beijing | Taeyangho | D16次列车 |
| Estonia's closed border crossings | Five | 14 |
| Paraguay's arrested former first lady | Leticia Ocampos | Ana Maria Stroessner |

The updated model answers Aqua Splash, Taeyangho, Five and Leticia Ocampos. The facts could only
have entered through the weights.

## What is deliberately not here

**The updated model weights and the training method are kept private and are not uploaded
anywhere.** No weights, no checkpoints, no training code, no optimizer state, no hyperparameters
and no method description are in this repository — only evaluation results and the fact list.

Private verification is available: **blind evaluation on facts you hold out**, under NDA. Send 100
post-cutoff facts that have never been published, and the updated weights will be evaluated against
your own questions and your own grading rule, with the raw answers returned.

## Files

| File | Contents |
|---|---|
| `dec2026_100facts.jsonl` | the 100 facts: id, date, category, fact, question, reworded_question, answer, source_url |
| `baseline_answers.jsonl` | 200 rows: untouched model answers (100 direct + 100 reworded), raw output kept |
| `updated_answers.jsonl` | 200 rows: updated model answers on the same items, raw output kept |
| `summary_metrics.json` | every number above, machine-readable |

## Environment

| Item | Value |
|---|---|
| Base model | Qwen/Qwen2.5-7B-Instruct, revision `a09a35458c702b33eeacc393d103063234e8bc28` |
| GPU | NVIDIA L40S, 46 GB, driver 580.196.07 |
| torch / transformers / datasets / lm-eval | 2.6.0+cu124 / 4.47.1 / 3.2.0 / 0.4.8 |
| CUDA | 12.4 |

## Earlier published benchmark

The same method was published earlier on the public ZsRE benchmark (20,000 facts, 200 sequential
sessions, no replay): **77.67% efficacy / 75.58% generalization** against **32.38% / 29.05%** for
UltraEdit on the same facts with the same judge.

- DOI: https://doi.org/10.5281/zenodo.25370389
- Code, answers and judge verdicts: https://github.com/EAGLEAICL/zsre-20k

## Contact

Manish Kumar, Founder, EagleAI — manishkumar@eagleai.online
