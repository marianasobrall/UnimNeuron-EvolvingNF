# UnimNeuron: rule evolution and memory under concept drift

Final research project for Data Stream Mining (Nova IMS, 2026), built on the
[UnimNeuron baseline](https://github.com/pdecampossouza/UnimNeuron-EvolvingNF).

**Research question.** When the data stream changes, does UnimNeuron-Safe adapt
through its structure (creating and removing rules) or through its memory
(moving the centre and width of the rules it already has)? And how does this
depend on the rule limit, the eviction policy, the data complexity and the type
of drift?

**Group:** Alexandre Miguel (20260497), António Gonçalves (20260536),
Inês Calado (20260537), Leonardo Santos (20260517), Mariana Sobral (20260489).

## Main results

Macro-F1 values are means over 30 seeds; details are in the notebooks.

- **With the original limit of 5 rules, the model barely adapts.** A new rule
  starts with support 1, so it is almost always the rule removed when the limit
  is full: more than 99.8% of the new rules are removed in the step in which
  they are created. After a drift, macro-F1 stays between 0.44 and 0.53.
- **Without a limit, the model adapts through its structure, not its memory.**
  After a drift it creates 18 to 29 new rules for the new concept, while the
  existing rules hardly move (median centre shift between 0 and 0.01).
- **Data complexity (point 4).** Without a limit, macro-F1 is 0.96, 0.67 and
  0.52 on the simple, medium and overlap streams (best possible: 0.999, 0.84 and
  0.60). With the limit the result depends on the seed: on the simple stream,
  5 of the 30 seeds stay below 0.6.
- **Recurring drift (point 6).** Without a limit, when a concept comes back the
  model that kept learning starts 0.09 to 0.13 macro-F1 above a model trained
  from scratch on the same samples (22 to 29 of 30 seeds, Wilcoxon p < 0.001).
  With 5 rules the difference is close to zero.
- **Rule limit (point 7).** In A–B–A–B–A, macro-F1 is 0.57, 0.65, 0.70 and 0.78
  for limits of 5, 10, 20 and none; without a limit the model keeps about 72
  rules on average. Without drift, 20 rules give the same result as no limit.
- **Eviction policies (point 8).** With 5 rules, LRU and FIFO reach about 0.66
  against 0.57 for the original policy (Holm-corrected p ≈ 10⁻⁸), because they
  always admit the new rule. FIFO and LRU differ by only about 0.003. With 10
  rules the advantage over the original policy remains (0.75 and 0.73 against
  0.65 in A–B–A–B–A), but LRU is now ahead of FIFO by about 0.013, so the
  better of the two depends on the limit.

## Setup

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows
source .venv/bin/activate           # Linux / macOS
pip install -r requirements.txt
pip install -r requirements-notebooks.txt
```

Run every command from the repository root.

## Repository structure

```
ENF_UnimNeuron_Safe.py, ENF_UnimNeuron_PA.py   original models (unchanged)
exp_sota_comparison.py, exp_ablation.py        original experiments (unchanged)
results_exp/, results_exp2/                    original results
src/            shared code: instrumentation, eviction policies, streams, metrics
experiments/    one script per experiment and one notebook per point
results/        outputs of each experiment (JSON summaries, figures, event logs)
tests/          unit tests
docs/           supplementary material (issues found in the original code)
```

The original model files are never edited. `src/instrumented.py` subclasses
the Safe model to record rule events (create, evict, adapt, class change) and
checks that its predictions match the original model.

## Experiments

| Point | Topic | Script(s) | Notebook | Results |
|---|---|---|---|---|
| 1 | Baseline on Sine | `baseline_sine.py` | `1_baseline_sine.ipynb` | `results/1_baseline_sine` |
| 2 | Rule evolution timeline | `rule_evolution.py` | `2_rule_evolution.ipynb` | `results/2_rule_evolution` |
| 3 | Rules and memory around an AGRAWAL drift | `drift_agrawal.py`, `rule_memory.py`, `rule_activation_trace.py` | `5_drift_agrawal.ipynb`, `3_rule_memory.ipynb` | `results/3_drift_agrawal`, `results/4_rule_memory` |
| 4 | Data complexity | `complexity_levels.py` | `4_complexity_levels.ipynb` | `results/5_complexity` |
| 5 | Drift types (abrupt, gradual, incremental) | `drift_types.py` | `5_drift_types.ipynb` | `results/5_drift_types` |
| 6 | Recurring drift | `recurring_drift.py` | `6_recurring_drift.ipynb` | `results/6_recurring_drift` |
| 7 | Rule limit (5, 10, 20, none) | `rule_budget.py` | `7_rule_budget.ipynb` | `results/7_rule_budget` |
| 8 | Eviction policies (support, LRU, FIFO) | `retention_comparison.py`, `retention_recurring.py` | `8_retention_policies.ipynb` | `results/6_retention` |

`reproduce_baseline.py` reproduces Experiment 1 of the original repository
(results in `experiments/results_repro`).

`rule_videos.py` makes the short animations used in the presentation (rules
drawn as circles while the stream runs, seed 0, results in `results/videos`).
It needs ffmpeg and does not change any result.

Some scripts read the output of others, so run them in this order:

```bash
python experiments/baseline_sine.py
python experiments/rule_evolution.py
python experiments/drift_agrawal.py
python experiments/rule_memory.py
python experiments/rule_activation_trace.py
python experiments/complexity_levels.py
python experiments/drift_types.py
python experiments/recurring_drift.py
python experiments/rule_budget.py
python experiments/retention_comparison.py
python experiments/retention_recurring.py
python experiments/retention_recurring.py --budget 10
python experiments/policy_stats.py
python experiments/known_issues.py
```

Scripts with a `--quick` option run a short version for testing.

With 30 seeds, the longer scripts took the following time on a 10-core Mac
(the seeds run in parallel where the script allows it):

| Script | Time |
|---|---:|
| `complexity_levels.py` | about 7 min |
| `drift_types.py` | about 14 min |
| `recurring_drift.py` | about 33 min |
| `rule_budget.py --workers 10` | about 5 min |
| `retention_recurring.py` | about 5 min |
| `known_issues.py` | under 1 min |

`rule_budget.py` uses 2 processes by default; `--workers` sets how many. On a
machine with fewer cores the times grow roughly in proportion.

## Notebooks

The notebooks only read the saved results in `results/`, so they open and run
in a few seconds without training anything again (the point 7 notebook replays
3,500 samples of one run, which takes a few seconds more).

```bash
jupyter notebook experiments/
```

To see results from a new run, run the script first and then the notebook.

## Presentation demo

The `streamlit-demo` branch has a small Streamlit app (`demo/app.py`) that
animates the rules along the stream for a chosen scenario, rule limit and
eviction policy, using the same model and data as the experiments.

## Protocol

- Prequential evaluation (test-then-train): each sample is predicted before the
  model learns from it.
- Main metric: macro-F1, overall and over a sliding window.
- Features are scaled with an online min–max that only uses samples already
  seen (`src/preprocessing.py`). The A/B streams are generated in [0, 1].
- Fixed seeds; points 4 to 8 use 30 paired seeds (0–29): for each seed, all
  configurations being compared see the same stream. Points 6 and 8 add paired
  tests (Wilcoxon; for the policies, Friedman with a Holm correction, in
  `experiments/policy_stats.py`).
- The saved results were produced on one machine. On another machine the
  predictions and scores are the same, but the stored `data_sha256` values can
  differ, so points 6, 7 and 8 should be run again together on the same machine.

## Tests

```bash
python -m unittest discover -s tests
```

## Known issues in the original model

`experiments/known_issues.py` reproduces each one (results in
`results/9_known_issues/summary.json`); they are also described in the
supplementary material of the paper and in
[`docs/supplementary_known_issues.md`](docs/supplementary_known_issues.md),
with the expected behaviour, how to reproduce it and the observed result.

- Rule merging never happens with the default settings. With `max_rules=5` the
  check is never reached (it needs more than 5 rules). Without a limit it is
  reached, but it always looks at a rule that was just created (support 1),
  while it needs both rules to have support ≥ 10.
- With a limit above 5, the merge check can look at the wrong rule: when the
  new rule is removed at once by the limit, the check runs on the last rule
  left in the list, an older rule that may pass the support guard. This is
  where the merges reported in points 7 and 8 for limits of 10 and 20 come from.
- Parameters passed by `exp_sota_comparison.py` are ignored by the models
  (absorbed by `**kwargs`): `safe_threshold`, `min_firing_for_update` and
  `drift_sensitivity` for Safe, and `use_PA_I`, `margin_threshold` and
  `decay_rate` for PA.
- In the original experiments, `ConceptDrift_Agrawal` uses classification
  function 0 before and after the drift, so the concept never changes.
