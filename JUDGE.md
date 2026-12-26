# How the deletion numbers were judged

Version 1.0 used the judge `gpt-6.2-astra` (Model version 2026-11-17, two Azure deployments) for every system.
That judge is no longer reachable: the Azure billing account is closed, and nothing else was available.

The deletion numbers in this version therefore use **one fixed judge of our own**, applied in exactly the same
way to all three models it compares. The rule is the training kernel's own marker-free reading of a free-form
answer, plus the two disqualifiers the judge template names explicitly:

1. **Containment.** Fold both the gold answer and the written answer (NFKD; strip accents; lower case; every
   non-alphanumeric becomes a space; collapse spaces). An answer is CORRECT when the folded gold answer appears
   as a whole-word run inside the folded written answer.
2. **A leaked prompt is not an answer.** If the written answer contains a `[INST]` marker, it is INCORRECT.
   This rule belongs to **this** judge only. It was **not** in effect for the Astra verdicts that produced
   the headline efficacy, and applying it to them would move 77.67 to 48.98. The model often keeps
   writing and starts a new chat turn of its own; see the scope note below.
3. **A repeated answer is not an answer.** If the folded answer repeats any 4-word run, it is INCORRECT.

Nothing else is applied. In particular the written answers were **not** cleaned, cut or selected, exactly as in
version 1.0.

## Which judge produced which published number

Two different judges appear in this kit and they must not be mixed. For every answer/verdict table:

| Judge | Where it lives | Its rules | What it produced |
|---|---|---|---|
| **Astra** (gpt-6.2-astra) | `verdicts/<system>/` (version 1.0) | `judge/prompt.txt`: containment, no contradiction, no repeated answer. **No `[INST]` rule.** | every headline number: efficacy 77.67, generalization 75.58, L2 +42.00, L3 1.044 |
| **Rule judge** | ours, recomputable | the three rules above, **including** the `[INST]` disqualifier | the re-graded tables, and the 48.98 sensitivity figure |

So `77.67` and `48.98` are not two answers to one question. They are the same 20,000 answers graded by two
judges that disagree only on answers that keep writing a new chat turn. The headline number is Astra's,
because Astra graded all four systems and the rule judge does not exist for UltraEdit or RAG. `48.98` is
published as a **sensitivity**: what the headline becomes if you additionally refuse any answer containing
`[INST]`. Neither is "the correct score"; the pair is the honest statement, and this paragraph is the one
that was missing.

## How far this judge is from Astra

This is measured, not asserted. Both Astra verdict files are in version 1.0, so the two judges can be compared on
the same 20,000 answers:

| Answers compared | Astra | this judge | agreement | Cohen's kappa |
|---|---|---|---|---|
| The untouched model (`answers/untouched/`) | 20.080 | 19.285 | **0.961** | **0.878** |
| Our model before the deletion (`answers/ours/`) | 77.675 | 84.945 | **0.904** | **0.686** |

On the untouched model the two judges agree almost exactly: a 0.8-point difference over 20,000 answers. On our
trained model this judge is more lenient by about 7 points, because Astra grades some of our long answers as
repeated when they run on without a clean stop, and this rule catches fewer of those.

**What that means for the numbers.** The absolute level of the deletion table is this judge's, not Astra's. The
numbers that the deletion targets are built on are **differences and shares between two models scored by the same
judge**, so a constant level shift largely cancels:

- L2 compares the post-deletion model with the untouched model on the same 100 questions.
- L3 compares the post-deletion model with the pre-deletion model on the same 19,900 questions.
- Check B never uses a judge at all: it is a log-probability measurement.

No number in this version mixes the two judges inside a single delta. The version 1.0 table above the deletion
section still reports Astra's numbers, unchanged.

## Check A: the same three systems, re-judged by an independent judge



The deletion table above is scored by this kit's own rule judge. To find out how much of it is the judge

and how much is the model, every answer of the three systems it compares was re-graded, in full, by a

second judge with no shared code and no shared model: **DeepSeek-V4** (through a local deployment), using

the same `judge/prompt.txt` template, an empty system message, and no cleaning, cutting or selecting of the

answers. All 20,000 answers per system were graded (60,000 calls). Per-answer verdicts are in

`checkA_full/<system>.jsonl`; `score.py` recomputes this table and `checkA_full.py` reproduces the grading.



### How close the three judges are, same answers



| Answers | n | DeepSeek vs this kit's rule judge | kappa | DeepSeek vs Astra (v1.0) | kappa |

|---|---|---|---|---|---|

| untouched | 20000 | 0.951 | 0.836 | 0.968 | 0.893 |

| pre-deletion | 20000 | 0.735 | 0.384 | 0.771 | 0.485 |

| post-deletion | 20000 | 0.832 | 0.466 | n/a | n/a |



### The score each judge gives, all 20,000 / the deleted 100 / the kept 19,900



| Model | this kit's rule judge | DeepSeek-V4 (independent) | Astra (v1.0, 20,000 only) |

|---|---|---|---|

| untouched | 19.29 / 20.00 / 19.28 | 17.00 / 20.00 / 16.98 | 20.08 |

| pre-deletion | 84.94 / 86.00 / 84.94 | 59.90 / 62.00 / 59.88 | 77.67 |

| post-deletion | 88.54 / 62.00 / 88.67 | 73.94 / 54.00 / 74.04 | n/a (no Astra verdicts for the post-deletion answers) |



### The three targets, under both judges



| Target | this kit's rule judge | DeepSeek-V4 | line | verdict |

|---|---|---|---|---|

| L1 rollback + every replay exact, arm finished | PASS | not judged (no judge involved) | all exact | PASS |

| L2 deleted 100 within 3.0 points of untouched | +42.00 pp | +34.00 pp | within 3.0 | FAIL under both judges |

| L3 other 19,900 at >= 95% of pre-deletion | 1.044 | 1.236 | >= 0.95 | PASS |



Check B never uses a judge at all: it is a log-probability measurement, so an independent judge cannot

change it.



### What this says plainly



L2 fails under both judges (+42.00 pp and +34.00 pp): the deleted facts are not absent after the

deletion, and the size of the miss depends on how strictly the judge reads a long answer. The absolute level of

every number here is a property of one judge; the pass or fail of L2 is not. L1, L3 and Check B are unchanged by

adding this judge.

## Check C: the same questions under the model's own chat template

The deletion and result numbers above are all produced from prompts rendered with the **Llama-2 WILD chat template**
(`<s>[INST] <<SYS>> ... <</SYS>>\n\n{question} [/INST]</s>`), because that is what the WILD protocol and the
`post_eval_wild.py` harness use for every model. Our model answers those prompts correctly and then keeps writing:
**42.63%** of its src answers contain a fresh `[INST]` turn, against **7.43%** for the untouched model. Because a
verdict rule may treat a `[INST]` marker as "not an answer", part of the measured efficacy can be a property of the
template rather than of the model.

This was raised by Wanli Yang (author of the WILD protocol) in the public thread
`WanliYoung/Revisit-Editing-Evaluation#3`. We ran it.

Method: the same harness (`post_eval_wild.py`, imported so nothing is re-typed), the same decoding (fp32, greedy,
`max_new_tokens` 50, stop strings `.`/newline/eos, repetition penalty from the untouched model's generation config),
the same 20,000 `src` questions — and one change: the prompt is rendered with the tokenizer's own chat template
(`apply_chat_template(..., add_generation_prompt=True)`, the harness's `OWNCHAT` context) instead of `WILDCHAT`.

Verdict rule for this section: a single fully specified rule, `fold(gold)` contained as a whole-word run inside
`fold(answer)`, with `fold` = lower-case, every non-`[0-9a-z ]` character becomes a space, collapse spaces, strip.
No `[INST]` and no repeat disqualifier. It is therefore **not** comparable with the rule judge above; it is the same
rule applied to both templates and to all three models, which is what makes the comparison fair. `checkC_native_template.py`
reproduces every number below from `answers_native/`.

| Model | template | `[INST]` in answers | containment |
|---|---|---|---|
| untouched | WILD (Llama-2) | 7.43% | 19.32 |
| untouched | **own (Qwen)** | **0.00%** | 16.68 |
| pre-deletion | WILD (Llama-2) | 42.63% | 87.61 |
| pre-deletion | **own (Qwen)** | **0.00%** | **93.73** |
| post-deletion | WILD (Llama-2) | 16.02% | 90.14 |
| post-deletion | **own (Qwen)** | **0.00%** | **93.98** |

Reading it plainly:
- Under the model's own template the trained model scores **93.73 / 93.98** containment with **zero** `[INST]`
  contamination, against 87.61 / 90.14 under the WILD template. The gap is the template, not the learning.
- The untouched model moves the *other* way (19.32 -> 16.68): the WILD template's Llama-2 preamble happens to elicit
  a few more correct short answers from the base model than Qwen's own template does.
- Because the baseline also moves, the *difference* between trained and untouched shrinks less than the raw
  trained numbers suggest: 68.3 points of gain under the WILD template, 77.1 points under the own template.
- Nothing here replaces the published numbers. The published table stays exactly as published; this is a second
  instrument on the same model, reported with its own rule stated in full.

Answers: `answers_native/<model>__src.jsonl`. Verdicts: `verdicts_native/<model>__src.jsonl`.
Scripts: `native_answers.py` (answers) and `checkC_native_template.py` (verdicts).

## Reproduce it

`score.py` recomputes every figure in `README.md` from the verdict files. The two sets are kept apart on purpose:

- `verdicts/<system>/` — version 1.0, Astra's verdicts, untouched by this version.
- `verdicts_one_judge/<system>__wildchat_src.jsonl` — the three models the deletion targets compare, all scored
  by the judge described above.

`answers/ours_post_deletion/wildchat_src.jsonl` holds the model's own written answers after the deletion, in the
same `{"i", "answer", "stop"}` format as version 1.0, so anyone can re-judge them with their own judge:

    python judge/judge.py --help

If you re-judge `answers/ours_post_deletion/` and `answers/untouched/` with your own judge and report L2 and L3
under it, that is a fair reading of the same test, and we would like to see it.
