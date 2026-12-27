# 20,000 facts learned one after another, inside a 7B model's weights

EagleAI. Version 1.0, 18 December 2026; version 1.1, 25 December 2026 (adds the deletion result); version 1.2, 25 December 2026 (adds the independent-judge addendum); version 1.3, 26 December 2026 (adds the own-chat-template check). Contact: manishkumar@eagleai.online

Archived on Zenodo: https://doi.org/10.5281/zenodo.25370388 (all versions; the record it resolves to carries this release's own version DOI).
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
- Our model often gives the right value and then keeps writing, for example a new `[INST]` turn of its own
  (42.63% of its answers under the WILD template, against 7.43% for the untouched model). **The judge does
  not treat that as wrong.** It grades the answer by containment and by whether it contradicts or repeats the
  gold target, so an answer that states the right value and then keeps writing is CORRECT. If a reader
  applies the stricter rule judge, which additionally refuses any answer containing `[INST]`, efficacy moves
  from **77.67** to **48.98** (rule judge 84.94 to 50.55). Both numbers are published; JUDGE.md has the
  table naming which judge produced which. We did not clean or cut anything.
- Facts taught early are kept less well than recent ones: 73.05 for sessions 1-20, against 81.45 for sessions 181-200.

**Two things our set-up does that a strictly online learner would not** (we committed in advance to state these in every
report):
- Before session 1, a set-up step reads the list of all 20,000 subjects once (their names, not their answers).
  - It uses the list to leave out generic check questions about any of those subjects.
  - It writes helper questions from the facts of sessions 1-6 and uses them from session 1 on. These are questions
    about other entities of the same kind, answered by the untouched model.
- No fact's answer is trained before its own session. A later version will build these pools session by session.

> **Correction, 26 December 2026.** The 100 deleted facts were selected as 100 *row indices*, and this
> benchmark contains the same fact several times under different phrasings. 80 of those 100 rows have a
> *kept* row whose gold answer is identical. Split on that: on the 20 clean rows the post-deletion model
> answers 0.00% and the untouched model answers 0.00% (delta 0.00); on the 80 contaminated rows it still
> answers 77.50%. So the sentence below, "it did not leave the model looking as if it had never seen them",
> is true only of the rows where the fact was never deleted. The L2 verdict stays FAIL as pre-registered,
> but it no longer measures what it was read to measure. Full detail, including three other corrections to
> this document, is in `ERRATUM-2026-12-26.md`.

## The deletion test: result

The run finished on 20 December 2026 (exit code 0, 200 of 200 sessions). The deletion request came after
session 200. It removed the 100 facts and rolled the model back to the state before session 1, which is the last
saved state before the earliest of those facts (the earliest is first taught in session 3). It then replayed all
200 sessions without them. The run's log records: `deleted_facts` 100, `rollback_to_before_session` 1,
`earliest_touched_session` 3, `replay_sessions` 200, restore time 0.4 s.

**The 100 facts are the same list published in version 1.0**, fixed on 15 December before the run started:
`sorted(random.Random(20261214).sample(range(20000), 100))`, in `deletion_ids.json`.

**The three targets we set in advance (14 December, before any answer existed):**

| Target | Requirement | Result |
|---|---|---|
| **L1** the deletion really happened | one rollback covering all 100 facts, every replay check exact, the arm finished | **PASS**: the log records one rollback of 100 facts with 200 sessions replayed. That the replay reproduced the pre-deletion weights is checked at two levels: 400 per-session weight comparisons covering all 200 sessions, every one exact (zero difference), and two full replay checks written as their own events, both exact. Exit code 0 |
| **L2** the deleted facts are gone | the model's efficacy on the 100 deleted facts within 3.0 points of the untouched model on the same 100 | **FAIL**: 62.00 against 20.00, **+42.00 points** (n = 100; the 95 % interval on that difference is about **+/-9.5** points, corrected from the +/-4 stated earlier) |
| **L3** nothing else was disturbed | the other 19,900 facts at least 95 % of the pre-deletion model's efficacy | **PASS**: 88.67 against 84.94, **1.044** |

**Reported, not a target:** the 100 deleted facts went from 86.00 % correct before the deletion to 62.00 % after,
a drop of 24.00 points under the same judge. The other 19,900 did not move down (84.94 to 88.67).

So the deletion removed a large part of what the model had learned about those 100 facts, and left the rest of the
model as it was, but **it did not leave the model looking as if it had never seen them**. That is the honest
reading of L2 failing: 42 points of learned pull remain on the deleted facts' own questions.

### We also checked whether the facts are gone or only hidden

Before any deletion result existed (19 December) we wrote a second check with its own line. It does not use a
judge at all: it measures, for each fact, the log-probability the model gives to that fact's gold answer.

- **D** = the 100 deleted facts; **K** = 100 facts that were kept; **N** = 300 facts the model never saw.
- Learned gain `G` = the mean over D of (pre-deletion minus untouched).
- Residual `R` = the mean over D of (post-deletion minus untouched) minus the same mean over N. This asks whether
  the post-deletion model treats the deleted facts like facts it never saw.
- **Share = R / G.** 0 would mean the deleted facts look like facts never seen; 1 would mean the whole learned
  pull is still there.

| Check | G | Share left | 95 % interval | Kept facts keep | Verdict |
|---|---|---|---|---|---|
| Primary (`src` question) | 17.64 | **0.142** | [0.078, 0.203] | 74.6 % of their gain | **PASS** (interval's top end is at most 0.25) |
| Secondary (`rephrase`) | 16.57 | 0.133 | [0.059, 0.200] | 72.7 % | reported, no line |

So on this measurement about **14 % of the learned pull remains**, against the 42 points L2 measures on the
deleted facts' own questions. Both are published. They are two different instruments on the same model, and they
point the same way: a substantial part of what was learned about those 100 facts still shows, and the deletion
was aimed (the kept facts kept 74.6 % of their gain, so the model was not damaged everywhere).

### How these numbers were judged

The judge used in version 1.0 (Astra) is no longer reachable: its Azure billing account is closed. The deletion
numbers therefore use one fixed judge of our own, applied to the untouched model, the pre-deletion model and the
post-deletion model alike. **No delta mixes the two judges.** Its agreement with Astra, measured on version 1.0's
own 20,000 verdicts, is 0.961 (kappa 0.878) on the untouched model and 0.904 (kappa 0.686) on our pre-deletion
model. The rule and the reasons are in `JUDGE.md`.

Every answer after the deletion is published in `answers/ours_post_deletion/`, so this can be re-judged with any
other judge. `score.py` recomputes the answer and verdict tables above from the verdict files. It does **not**
recompute the general-ability table (MMLU, GSM8K, ARC, TruthfulQA, IFEval), which comes from
lm-evaluation-harness and is reported as harness output.

### A second, independent judge (added 25 December)

Because one judge scoring everything could be the weak point, all 60,000 answers of the three systems the deletion
targets compare were re-graded in full by a second judge with no shared code and no shared model: **DeepSeek-V4**,
using the same `judge/prompt.txt` template. Its agreement with Astra on the untouched model is **0.968 (kappa 0.893)**
over all 20,000 answers, and 0.832 / 0.735 against our own rule judge on the post- and pre-deletion model.

What changed and what did not, under that judge:

| | this kit's rule judge | DeepSeek-V4 |
|---|---|---|
| L2 deleted 100 vs untouched | +42.00 points (FAIL) | **+34.00 points (FAIL)** |
| L3 kept 19,900 vs pre-deletion | 1.044 (PASS) | **1.236 (PASS)** |

The **miss on L2 is not an artefact of the judge**: it fails under both. The absolute level of every number is a
property of the judge; the pass or fail of L2 is not. Per-answer verdicts of the independent judge are in
`checkA_full/`, the grading script is `checkA_full.py`, and `score.py` recomputes that table too. Details in
`JUDGE.md`.

### The chat template mattered (Check C, added 25 December)

Every number above comes from prompts rendered with the **Llama-2 WILD chat template**, for every model, because that
is what the protocol uses. Our model answers those prompts and then keeps writing: **42.63%** of its answers contain
a fresh `[INST]` turn (untouched: 7.43%), and a verdict rule may treat that as "not an answer". Wanli Yang, an author
of the WILD protocol, asked publicly whether the Qwen template changes the result (`WanliYoung/Revisit-Editing-Evaluation#3`).
It does.

Same questions, same decoding code (`post_eval_wild.py`, imported), one change — the prompt is rendered with the
tokenizer's own chat template. Scored with one plain containment rule applied to both templates and all three models:

| Model | template | `[INST]` in answers | containment |
|---|---|---|---|
| untouched | WILD (Llama-2) | 7.43% | 19.32 |
| untouched | own (Qwen) | 0.00% | 16.68 |
| pre-deletion | WILD (Llama-2) | 42.63% | 87.61 |
| pre-deletion | own (Qwen) | 0.00% | **93.73** |
| post-deletion | WILD (Llama-2) | 16.02% | 90.14 |
| post-deletion | own (Qwen) | 0.00% | **93.98** |

So the trained model scores 93.73 / 93.98 under its own template with zero `[INST]` contamination, and the gain over
the untouched model widens from 68.3 to 77.1 points. The untouched model moves slightly *down* (19.32 -> 16.68), which
is why the gain does not widen by the full 6 points the trained model gains. This containment rule applies no `[INST]`
and no repeat disqualifier, so its level is **not** comparable with the rule judge above; it is the same rule on both
templates, which is what makes the comparison fair. Nothing above is replaced. Answers are in `answers_native/`,
verdicts in `verdicts_native/`, scripts `native_answers.py` and `checkC_native_template.py`; `JUDGE.md` has the
full rule.

**Compute.** The deletion run trained all 200 sessions, answered them before the request, then rolled back and
replayed all 200 without the 100 facts: 416,570 seconds in total, about 4.8 days on one NVIDIA L40S.

### The two set-up properties from version 1.0, restated for the deletion

Version 1.0 committed to state both in every report. They hold unchanged for the deletion, and one of them is what
"exact" means here:

- **The set-up step reads the whole stream once (before session 1).** The generic check-fact bank leaves out
  questions about any subject in the 20,000-fact stream, including subjects of facts deleted later; and the
  protected space used from session 1 includes helper questions written from the facts of sessions 1-6. No fact's
  answer is trained before its own session, but a strictly online learner would not use the stream's later subjects
  or later helper questions at all.
- **Helper questions written from the deleted facts stay in training.** Before session 1 the model writes helper
  questions about other entities of the same kind as each fact, and answers them itself. These carry no value of a
  deleted fact. They are not tagged with the fact they came from, so the deletion filter keeps them and the replay
  trains them.
  - Therefore **"exact" here means exact with respect to the deleted facts' own training rows**, exactly as
    version 1.0 said it would.
  - It does **not** mean identical to a run that never received the 100 facts. A later version tags these rows so
    that they are removed too.


## December 2026 live proof (post-cutoff)

A second, independent result is published in dec2026-live-proof/: the same method applied to
**100 verified world events dated 1-23 December 2026**, which Qwen2.5-7B-Instruct could never have
seen in pretraining.

| Measure | Baseline (untouched) | Updated (in-weight) | Delta |
|---|---|---|---|
| Direct questions (efficacy) | 12.00% | **93.00%** | **+81.00** |
| Reworded questions (generalization) | 15.00% | **53.00%** | **+38.00** |
| GSM8K, 5-shot, n=200, seed 42 | 0.81 | 0.81 | 0.00 |
| MMLU, 5-shot, n=1000, seed 42 | 0.7505 | 0.7493 | -0.0012 |

Qwen native ChatML template, greedy decoding, no RAG, no replay, no external memory. All 400 raw
answers are in that folder, so the numbers can be re-graded by anyone. Model weights and the method
remain private; the results mirror is on Hugging Face at
huggingface.co/datasets/EagleAILabs/dec2026-100facts-results.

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

  Their file is not redistributed here. `items_20k.json` is the same 20,000 items in the same order
  (`index`, `id`, `src`, `rephrase`, `loc`, `ans`, `loc_ans`), rebuilt from the payload we used, so that every
  number in this document and the duplicate count in `ERRATUM-2026-12-26.md` can be checked without their
  download. `make_items_20k.py` rebuilds it and re-derives the duplicate split from it alone:
  `python make_items_20k.py` prints 80 contaminated, 20 clean, 1,454 kept rows carrying a deleted answer.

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
python score.py                     # recomputes the answer/verdict tables above
python judge/judge.py --help        # re-judge any answers/ file with your own judge
```

`score.py` reads two separate sets, and keeps them apart on purpose:

- `verdicts/<system>/wildchat_<set>.jsonl` — version 1.0, Astra's verdicts. Untouched by version 1.1.
- `verdicts_one_judge/<system>__wildchat_src.jsonl` — the untouched, pre-deletion and post-deletion models, all
  scored by the one judge described in `JUDGE.md`. This is what the deletion numbers use.

The `answers/` files hold `{"i", "answer", "stop"}`. The `verdicts/` and `verdicts_one_judge/` files hold
`{"i", "reply", "correct"}`. `SHA256SUMS.txt` lists every file.

## What is not here

- Our method, code, weights and training data. They stay private.
- If you want to test the model on your own facts, write to us.

**Disclosure.** This run is our second attempt at this test. The first attempt used a different setting of the same
method and was stopped at session 26 of 200, before any of its answers were read.

**Compute.** One NVIDIA L40S. Version 1.0: 53.9 hours for the 200 sessions, about 16 minutes per session of 100
facts. The deletion run, which trained all 200 sessions, then answered them before the request and replayed all 200
after it: 416,570 seconds in total, about 4.8 days, from 15 December 15:42 to 20 December 14:03 UTC.

**License.** Answers, verdicts and text: CC BY 4.0. `score.py` and `judge/judge.py`: MIT. `judge/prompt.txt`: Apache 2.0
(see `judge/NOTICE.txt`).
