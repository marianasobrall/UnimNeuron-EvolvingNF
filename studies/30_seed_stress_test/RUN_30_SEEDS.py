"""Run the group's comparative experiments with 30 paired seeds.

Open this file in VS Code and choose "Run Python File in Terminal" using the
study's .venv interpreter. Results stay inside this isolated study folder.
Completed stages are skipped when the file is run again.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter


ROOT = Path(__file__).resolve().parent
SEEDS = list(range(30))
WORKERS = 10
STAGES = (
    ("4 · Data complexity", "complexity_levels.py", ROOT / "results/5_complexity/summary.json", []),
    ("5 · Drift types", "drift_types.py", ROOT / "results/5_drift_types/summary.json", []),
    ("6 · Recurring drift", "recurring_drift.py", ROOT / "results/6_recurring_drift/summary.json", []),
    ("7 · Rule budget", "rule_budget.py", ROOT / "results/7_rule_budget/full/summary.json",
     ["--workers", str(WORKERS)]),
    ("8 · Retention policies", "retention_recurring.py",
     ROOT / "results/6_retention/recurring_summary.json", []),
    ("Statistical comparison", "ANALYZE_30_SEEDS.py",
     ROOT / "analysis/policy_stats.json", []),
)


def valid(stage, path):
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if stage == 4:
            return (data["seeds"] == SEEDS and len(data["levels"]) == 3
                    and all(len(config["seeds"]) == 30
                            for level in data["levels"].values()
                            for config in level["runs"].values()))
        if stage == 5:
            return (data["seeds"] == SEEDS and len(data["cases"]) == 2
                    and all(len(runs) == 30 for position in data["cases"].values()
                            for limit in position.values() for runs in limit.values()))
        if stage == 6:
            return data["seeds"] == SEEDS and len(data["runs"]) == 240
        if stage == 7:
            return data["seeds"] == SEEDS and len(data["runs"]) == 480
        if stage == 8:
            return (data["protocol"]["seeds"] == SEEDS and len(data["cases"]) == 60
                    and all(case["support_matches_points_6_7"] for case in data["cases"]))
        if stage == 9:
            return data["seeds"] == SEEDS and len(data["scenarios"]) == 2 and len(data["tests"]) == 6
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return False
    return False


def main():
    if "venv" not in sys.prefix.lower() and sys.prefix == sys.base_prefix:
        raise SystemExit("Seleciona primeiro o Python da pasta .venv deste estudo no VS Code.")
    try:
        import matplotlib
        import numpy
        import river
    except ImportError as error:
        raise SystemExit(f"Falta uma dependência no Python selecionado: {error}") from error

    environment = os.environ.copy()
    environment.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                       DSM_WORKERS=str(WORKERS),
                       MPLCONFIGDIR=str(ROOT / ".matplotlib"))
    (ROOT / ".matplotlib").mkdir(exist_ok=True)
    log_path = ROOT / "RUN_30_SEEDS.log"
    status_path = ROOT / "RUN_30_SEEDS_status.json"
    status = dict(source_commit="650fe6b", seeds=SEEDS, worker_limit=WORKERS,
                  python=sys.version, numpy=numpy.__version__,
                  matplotlib=matplotlib.__version__, river=river.__version__,
                  stages=[])
    print("30 seeds por comparação; até 10 processos nos pontos paralelos.")
    print("Cópia isolada:", ROOT)
    print("Progresso também guardado em:", log_path, flush=True)

    with log_path.open("a", encoding="utf-8") as log:
        for number, (name, script, summary, extra) in enumerate(STAGES, start=4):
            if valid(number, summary):
                print(f"\n{name}: já completo; a saltar.", flush=True)
                status["stages"].append(dict(name=name, state="complete", skipped=True))
                status_path.write_text(json.dumps(status, indent=2) + "\n")
                continue
            script_path = ROOT / script if number == 9 else ROOT / "experiments" / script
            command = [sys.executable, str(script_path), *extra]
            header = f"\n[{datetime.now().isoformat(timespec='seconds')}] {name} iniciado\n"
            print(header, end="", flush=True)
            log.write(header)
            log.flush()
            started = perf_counter()
            with subprocess.Popen(command, cwd=ROOT, env=environment,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, bufsize=1) as process:
                assert process.stdout is not None
                for line in process.stdout:
                    print(line, end="", flush=True)
                    log.write(line)
                    log.flush()
                returncode = process.wait()
            elapsed = perf_counter() - started
            if returncode or not valid(number, summary):
                status["stages"].append(dict(name=name, state="failed",
                                             seconds=elapsed, exit_code=returncode))
                status_path.write_text(json.dumps(status, indent=2) + "\n")
                raise SystemExit(f"{name} parou. Verifica as últimas linhas acima e no log.")
            status["stages"].append(dict(name=name, state="complete", seconds=elapsed))
            status_path.write_text(json.dumps(status, indent=2) + "\n")
            print(f"{name} concluído em {elapsed / 60:.1f} minutos.", flush=True)
    print("\nOs cinco pontos comparativos e a análise estatística foram concluídos.", flush=True)


if __name__ == "__main__":
    main()
