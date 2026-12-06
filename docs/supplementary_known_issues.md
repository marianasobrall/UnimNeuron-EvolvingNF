# Supplementary material: issues found in the original code

While instrumenting UnimNeuron-Safe we found four behaviours that do not match
what the code or the original experiments appear to intend. None of the
original files was changed. All the cases below are reproduced by one script:

```bash
python experiments/known_issues.py
```

It takes under a minute and writes `results/9_known_issues/summary.json`. The
numbers below come from that file.

---

## 1. Rule merging never happens with a limit of 5 or without a limit

**Expected behaviour.** After a rule is created, `_maybe_merge_last_rule`
(`ENF_UnimNeuron_Safe.py`, line 297) compares it with the most similar older
rule and merges the two when they are similar enough (`tau_merge`). This is
how the model is meant to keep the rule base compact.

**Why it does not happen.** The check only runs when there are more than
`min_rules_for_merge = 5` rules, and it only merges when both rules have
support of at least `min_support_for_merge = 10`. The rule being checked is the
one that was just created, and a new rule always starts with support 1.

**How to reproduce.** `merge_issue()` in `experiments/known_issues.py` runs the
original model on the first 5,000 samples of the Sine stream (seed 42) and
records every merge check.

**Observed result.**

| Setting | Merge checks | Merges | Support of the checked rule |
|---|---:|---:|---|
| Limit of 5, defaults | 0 | 0 | — (never more than 5 rules) |
| No limit, defaults | 59 | 0 | always 1 |
| No limit, `min_support_for_merge=1` | 1,932 | 1,927 | always 1 |

With the support guard relaxed, merging works and the model ends with 10 rules
instead of 64, so the merge code itself is fine; it is the guard, applied to a
brand-new rule, that blocks it.

**Effect on our experiments.** With a limit of 5 (the setting of the original
paper) and without a limit, the model never merges rules. All rule-count
results for these two settings should be read with this in mind.

---

## 2. With a limit above 5, the merge check looks at the wrong rule

**Expected behaviour.** The merge check should look at the rule that was just
created.

**What happens.** `_create_rule` (line 282) adds the new rule and, if the limit
is exceeded, removes the rule with the lowest support. Because the new rule has
support 1, it is usually the one removed. `_maybe_merge_last_rule` is then
called anyway and takes the **last rule in the list**, which is now an older
rule. That older rule can have support of 10 or more, so it can pass the guard
and be merged, even though nothing new was added.

**How to reproduce.** `merge_after_eviction()` runs the original model on the
A–B–A stream of point 6 (seed 0, 9,000 samples) with limits of 10 and 20. A new
rule always has support 1, so any checked rule with support above 1 is an older
rule.

**Observed result.**

| Limit | Merge checks | Checks on an older rule | …with support ≥ 10 | Merges |
|---:|---:|---:|---:|---:|
| 10 | 4,889 | 4,646 | 19 | 19 |
| 20 | 2,243 | 2,158 | 1,082 | 22 |

Every merge with these limits comes from a check on an older rule.

**Effect on our experiments.** This is why points 7 and 8 report merges
("absorbed" rules) with limits of 10 and 20 but never with 5 or without a
limit. Those merges are a side effect of this issue, not the intended merge
step.

---

## 3. `ConceptDrift_Agrawal` in the original experiments has no drift

**Expected behaviour.** `exp_sota_comparison.py` (line 288) defines
`ConceptDrift_Agrawal` as a gradual drift between two Agrawal streams at sample
2,500, so the labelling rule should change after the drift.

**What happens.** Both streams use River's default classification function,
function 0. Only the random seed changes, so the inputs are redrawn but the
labelling rule is the same before and after the "drift".

**How to reproduce.** `agrawal_issue()` rebuilds the stream exactly as in
`exp_sota_comparison.py` and recomputes the label of every sample with
function 0.

**Observed result.** The classification function is 0 before and after the
drift, and 100% of the labels match function 0, also after sample 3,000.

**Effect on our experiments.** For point 3 we use function 0 before the drift
and function 2 after it, so that the concept really changes
(`experiments/drift_agrawal.py`). This is the only change we made to the
stream.

---

## 4. Some parameters passed in the original experiments are ignored

**Expected behaviour.** The parameters passed to each model in
`exp_sota_comparison.py` (lines 1213–1236) should change how the model behaves.

**What happens.** Some of them are not parameters of the model's constructor.
They are absorbed by `**kwargs` without any warning:

- UnimNeuron-Safe: `safe_threshold`, `min_firing_for_update`, `drift_sensitivity`
- UnimNeuron-PA: `use_PA_I`, `margin_threshold`, `decay_rate`

**How to reproduce.** `ignored_parameters()` compares the names passed with the
constructor signatures, then runs Safe on 2,000 Sine samples with
`safe_threshold` set to 0, 0.07 and 100.

**Observed result.** The three runs give exactly the same predictions.

**Effect on our experiments.** We pass the same values as the original code to
stay comparable with it, but they have no effect. Of the values we pass to
Safe, only `max_rules` and `tau_merge` change its behaviour (`random_state` is
stored but the model never draws a random number).
