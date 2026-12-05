"""Paired statistical summary of the 30-seed retention-policy experiment.

Each seed is one block within a scenario. ABA and ABABA are reported
separately because they share a prefix and must not be pooled as independent
observations. The pre-specified primary endpoint is whole-stream macro-F1.
"""

import json
from pathlib import Path

import numpy as np
from scipy.stats import friedmanchisquare, wilcoxon

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "results/6_retention/recurring_summary.json"
OUTPUT = ROOT / "analysis/policy_stats.json"
SEEDS = list(range(30))
SCENARIOS = ("ABA", "ABABA")
POLICIES = ("support", "lru", "fifo")
PAIRS = (("fifo", "support"), ("lru", "support"), ("fifo", "lru"))
BOOTSTRAPS = 20_000
RANDOM_SEED = 2026


def mean_ci(differences, rng):
    values = np.asarray(differences, dtype=float)
    indices = rng.integers(0, len(values), size=(BOOTSTRAPS, len(values)))
    boot_means = values[indices].mean(axis=1)
    return [float(v) for v in np.quantile(boot_means, (0.025, 0.975))]


def holm(pvalues):
    """Family-wise correction across both scenarios and all three pairs."""
    order = np.argsort(pvalues)
    adjusted = [0.0] * len(pvalues)
    previous = 0.0
    for rank, index in enumerate(order):
        previous = max(previous, min(1.0, (len(pvalues) - rank) * pvalues[index]))
        adjusted[index] = previous
    return adjusted


def main():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["protocol"]["seeds"] == SEEDS, "Ponto 8 ainda não contém as 30 seeds"
    assert all(case["support_matches_points_6_7"] for case in data["cases"])
    rng = np.random.default_rng(RANDOM_SEED)
    report = dict(source=str(SOURCE.relative_to(ROOT)), seeds=SEEDS,
                  primary_metric="whole-stream prequential macro-F1",
                  block="seed within one scenario; policies share the exact same stream",
                  scenarios_separate="ABA and ABABA share their first three phases",
                  inference="Friedman by scenario; paired Wilcoxon; Holm over six pairwise tests; paired bootstrap 95% CI",
                  bootstrap_repetitions=BOOTSTRAPS, bootstrap_seed=RANDOM_SEED,
                  scenarios={}, tests=[])
    pvalues = []
    for scenario in SCENARIOS:
        cases = sorted((c for c in data["cases"] if c["scenario"] == scenario),
                       key=lambda c: c["seed"])
        assert [c["seed"] for c in cases] == SEEDS
        scores = {policy: np.array([c["runs"][policy]["global_macro_f1"]
                                    for c in cases], dtype=float) for policy in POLICIES}
        assert all(np.isfinite(v).all() for v in scores.values())
        omnibus = friedmanchisquare(*(scores[policy] for policy in POLICIES))
        entry = dict(n_blocks=len(cases),
                     policy_macro_f1={policy: dict(mean=float(values.mean()),
                                                   sd=float(values.std(ddof=1)))
                                      for policy, values in scores.items()},
                     friedman=dict(statistic=float(omnibus.statistic), p=float(omnibus.pvalue)),
                     pairwise=[])
        for first, second in PAIRS:
            delta = scores[first] - scores[second]
            test = wilcoxon(delta, alternative="two-sided", zero_method="wilcox",
                            method="auto")
            comparison = dict(first=first, second=second, mean_difference=float(delta.mean()),
                              sd_difference=float(delta.std(ddof=1)),
                              bootstrap_95pct_ci=mean_ci(delta, rng),
                              positive_seeds=int((delta > 0).sum()),
                              negative_seeds=int((delta < 0).sum()),
                              tied_seeds=int((delta == 0).sum()),
                              wilcoxon_p_unadjusted=float(test.pvalue))
            entry["pairwise"].append(comparison)
            pvalues.append(float(test.pvalue))
            report["tests"].append(dict(scenario=scenario, **comparison))
        report["scenarios"][scenario] = entry
    for test, corrected in zip(report["tests"], holm(pvalues)):
        test["wilcoxon_p_holm"] = corrected
    for scenario in SCENARIOS:
        current = [t for t in report["tests"] if t["scenario"] == scenario]
        report["scenarios"][scenario]["pairwise"] = current
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for scenario, info in report["scenarios"].items():
        print(f"\n{scenario}: {info['n_blocks']} seeds; Friedman p={info['friedman']['p']:.4g}")
        for test in info["pairwise"]:
            low, high = test["bootstrap_95pct_ci"]
            print(f"{test['first']} - {test['second']}: Δ={test['mean_difference']:+.4f}, "
                  f"95% CI [{low:+.4f}, {high:+.4f}], "
                  f"Holm p={test['wilcoxon_p_holm']:.4g}")
    print("\nGuardado em", OUTPUT)


if __name__ == "__main__":
    main()
