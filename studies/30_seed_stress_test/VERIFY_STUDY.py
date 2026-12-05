"""Check the packaged artifacts without re-running the 1,440 model fits.

This verifies file consistency, seed coverage, the original 5-seed overlap,
and the recorded session. It is not a substitute for an independent rerun.
Only Python's standard library is needed.
"""

from __future__ import annotations

import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FILES = (
    "results/5_complexity/summary.json",
    "results/5_drift_types/summary.json",
    "results/6_recurring_drift/summary.json",
    "results/7_rule_budget/full/summary.json",
    "results/6_retention/recurring_summary.json",
)
EXPECTED = (180, 360, 240, 480, 180)


def load(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))

    def finite(value):
        if isinstance(value, float):
            return math.isfinite(value)
        if isinstance(value, dict):
            return all(finite(v) for v in value.values())
        if isinstance(value, list):
            return all(finite(v) for v in value)
        return True

    assert finite(data), f"Non-finite number in {path}"
    return data


def scores(name: str, data: dict) -> dict:
    """Use a complete configuration and seed as the key for every fit."""
    out = {}
    if name.startswith("5_complexity"):
        for level, level_data in data["levels"].items():
            for limit, run in level_data["runs"].items():
                for row in run["seeds"]:
                    key = (level, limit, row["seed"])
                    assert key not in out
                    out[key] = row["macro_f1"]
    elif name.startswith("5_drift_types"):
        for position, limits in data["cases"].items():
            for limit, types in limits.items():
                for kind, rows in types.items():
                    for row in rows:
                        key = (position, limit, kind, row["seed"])
                        assert key not in out
                        out[key] = row["macro_f1"]
    elif name.startswith("6_recurring_drift"):
        for row in data["runs"]:
            key = (row["scenario"], row["budget"], row["seed"])
            assert key not in out
            out[key] = row["global_macro_f1"]
    elif name.startswith("7_rule_budget"):
        for row in data["runs"]:
            key = (row["scenario"], str(row["max_rules"]), row["seed"])
            assert key not in out
            out[key] = row["global_macro_f1"]
    elif name.startswith("6_retention"):
        for case in data["cases"]:
            assert set(case["runs"]) == {"support", "lru", "fifo"}
            assert case["support_matches_points_6_7"] is True
            for policy, run in case["runs"].items():
                key = (case["scenario"], policy, case["seed"])
                assert key not in out
                out[key] = run["global_macro_f1"]
    else:
        raise AssertionError(f"Unknown experiment: {name}")
    return out


def main():
    status = load(ROOT / "RUN_30_SEEDS_status.json")
    assert status["source_commit"] == "650fe6b"
    assert status["seeds"] == list(range(30))
    assert len(status["stages"]) == 6
    assert all(stage["state"] == "complete" and not stage.get("skipped")
               for stage in status["stages"])

    totals = []
    overlap = 0
    for relative, expected in zip(FILES, EXPECTED, strict=True):
        full = load(ROOT / relative)
        original = load(ROOT / "reference_5_seed" / relative)
        if "5_complexity" in relative:
            assert set(full["levels"]) == {"simple", "medium", "overlap"}
            assert all(set(level["runs"]) == {"capped", "uncapped"}
                       for level in full["levels"].values())
        if "5_drift_types" in relative:
            assert set(full["cases"]) == {"early", "late"}
            assert all(set(limits) == {"capped", "uncapped"}
                       for limits in full["cases"].values())
            assert all(set(types) == {"abrupt", "gradual", "incremental"}
                       for limits in full["cases"].values() for types in limits.values())
        full_scores = scores(Path(relative).parts[1], full)
        original_scores = scores(Path(relative).parts[1], original)
        assert len(full_scores) == expected, relative
        assert all(key[-1] in range(30) for key in full_scores), relative
        assert all(key[-1] in range(5) for key in original_scores), relative
        assert {k: v for k, v in full_scores.items() if k[-1] < 5} == original_scores, relative
        totals.append(len(full_scores))
        overlap += len(original_scores)
        print(f"OK {relative}: {len(full_scores)} fits; {len(original_scores)} match 5-seed reference")

    assert sum(totals) == 1440
    assert overlap == 240
    retention = load(ROOT / FILES[-1])
    assert retention["protocol"]["seeds"] == list(range(30))
    assert retention["prefix_checked"] is True
    stats = load(ROOT / "analysis/policy_stats.json")
    assert stats["seeds"] == list(range(30))
    assert set(stats["scenarios"]) == {"ABA", "ABABA"}
    assert len(stats["tests"]) == 6
    pilot = load(ROOT / "pilot/results_30seeds_10workers.json")
    assert pilot["seeds"] == list(range(30))
    assert len(pilot["results"]) == 30

    terminal = (ROOT / "evidence/terminal_output_redacted.txt").read_text(encoding="utf-8")
    markers = (
        "4 · Data complexity iniciado", "4 · Data complexity concluído",
        "5 · Drift types iniciado", "5 · Drift types concluído",
        "6 · Recurring drift iniciado", "6 · Recurring drift concluído",
        "7 · Rule budget iniciado", "7 · Rule budget concluído",
        "8 · Retention policies iniciado", "8 · Retention policies concluído",
        "Statistical comparison iniciado", "Statistical comparison concluído",
        "Os cinco pontos comparativos e a análise estatística foram concluídos.",
        "[Process completed]",
    )
    positions = [terminal.index(marker) for marker in markers]
    assert positions == sorted(positions)
    print("OK statistical output, pilot and ordered terminal markers")
    print(f"PASS: {sum(totals)} full fits; {overlap} exact 5-seed matches")


if __name__ == "__main__":
    main()
