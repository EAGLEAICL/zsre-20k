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
   (The model often keeps writing and starts a new chat turn of its own; the Astra template calls this
   "a repeated answer" and grades it INCORRECT.)
3. **A repeated answer is not an answer.** If the folded answer repeats any 4-word run, it is INCORRECT.

Nothing else is applied. In particular the written answers were **not** cleaned, cut or selected, exactly as in
version 1.0.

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
