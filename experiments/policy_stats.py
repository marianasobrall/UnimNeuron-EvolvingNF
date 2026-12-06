"""Point 8: paired statistical comparison of the eviction policies.

Each seed is one block: within a scenario, the three policies see exactly the
same stream. ABA and ABABA are tested separately because they share their first
three phases. The metric is the macro-F1 over the whole stream.

Tests: Friedman per scenario, then paired Wilcoxon tests for each pair of
policies with a Holm correction over the six comparisons, and a bootstrap 95%
interval for each mean difference.

Run after experiments/retention_recurring.py:
    python experiments/policy_stats.py               (limit of 5)
    python experiments/policy_stats.py --budget 10   (limit of 10)
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import friedmanchisquare, wilcoxon

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ("ABA", "ABABA")
POLICIES = ("support", "lru", "fifo")
PAIRS = (("fifo", "support"), ("lru", "support"), ("fifo", "lru"))
BOOTSTRAPS = 20_000
RANDOM_SEED = 2026


def mean_ci(differences, rng):
    """Bootstrap 95% interval of the mean, resampling seeds."""
    values = np.asarray(differences, dtype=float)
    indices = rng.integers(0, len(values), size=(BOOTSTRAPS, len(values)))
    return [float(v) for v in np.quantile(values[indices].mean(axis=1), (0.025, 0.975))]


def holm(pvalues):
    """Holm step-down correction; returns the adjusted p-values in the input order."""
    order = np.argsort(pvalues)
    adjusted = [0.0] * len(pvalues)
    previous = 0.0
    for rank, index in enumerate(order):
        previous = max(previous, min(1.0, (len(pvalues) - rank) * pvalues[index]))
        adjusted[index] = previous
    return adjusted


def main():
    """Run the tests for one limit and save policy_stats.json next to the results."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=5, help="max_rules of the runs to test (default 5)")
    budget = parser.parse_args().budget
    folder = ROOT / "results" / "6_retention"
    if budget != 5:
        folder = folder / f"budget_{budget}"
    data = json.loads((folder / "recurring_summary.json").read_text(encoding="utf-8"))
    assert data["protocol"]["max_rules"] == budget
    assert all(case["support_matches_points_6_7"] for case in data["cases"])
    seeds = list(data["protocol"]["seeds"])
    rng = np.random.default_rng(RANDOM_SEED)

    report = dict(max_rules=budget, seeds=seeds, metric="whole-stream prequential macro-F1",
                  inference="Friedman by scenario; paired Wilcoxon; Holm over six pairwise tests; "
                            "paired bootstrap 95% CI",
                  bootstrap_repetitions=BOOTSTRAPS, bootstrap_seed=RANDOM_SEED, scenarios={})
    tests = []
    for scenario in SCENARIOS:
        cases = sorted((c for c in data["cases"] if c["scenario"] == scenario), key=lambda c: c["seed"])
        assert [c["seed"] for c in cases] == seeds
        scores = {p: np.array([c["runs"][p]["global_macro_f1"] for c in cases]) for p in POLICIES}
        friedman = friedmanchisquare(*scores.values())
        entry = dict(macro_f1={p: dict(mean=float(v.mean()), sd=float(v.std(ddof=1)))
                               for p, v in scores.items()},
                     friedman=dict(statistic=float(friedman.statistic), p=float(friedman.pvalue)),
                     pairwise=[])
        for first, second in PAIRS:
            delta = scores[first] - scores[second]
            test = dict(first=first, second=second, mean_difference=float(delta.mean()),
                        ci95=mean_ci(delta, rng), first_better_seeds=int((delta > 0).sum()),
                        wilcoxon_p=float(wilcoxon(delta).pvalue))
            entry["pairwise"].append(test)
            tests.append(test)
        report["scenarios"][scenario] = entry

    # One correction over the six tests of both scenarios.
    for test, adjusted in zip(tests, holm([t["wilcoxon_p"] for t in tests])):
        test["wilcoxon_p_holm"] = adjusted

    (folder / "policy_stats.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for scenario, entry in report["scenarios"].items():
        print(f"{scenario}: {len(seeds)} seeds, Friedman p = {entry['friedman']['p']:.3g}")
        for t in entry["pairwise"]:
            low, high = t["ci95"]
            print(f"  {t['first']} - {t['second']}: {t['mean_difference']:+.4f} "
                  f"[{low:+.4f}, {high:+.4f}], Holm p = {t['wilcoxon_p_holm']:.3g}")


if __name__ == "__main__":
    main()
