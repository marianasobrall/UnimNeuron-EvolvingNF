"""Benchmark independente: 30 seeds, drift incremental e UnimNeuron-Safe sem limite.

Abre este ficheiro no VS Code e usa "Run Python File". Não altera o projeto.
Para comparar velocidades, muda apenas WORKERS (por exemplo, 6, 10 ou 12)
e corre outra vez. Cada valor escreve um ficheiro de resultados diferente.
"""

from __future__ import annotations

import hashlib
import json
import resource
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np

# Configuração editável antes de carregar em Run.
SEEDS = range(30)
WORKERS = 10
SAMPLES_PER_SEED = 20_000

# Este ficheiro fica na pasta pilot/ deste estudo, dentro do repositório.
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))

from ENF_UnimNeuron_Safe import EvolvingNeuroFuzzyUnimSafe
from src.instrumented import InstrumentedSafe
from src.streams import drift_stream

PARAMETERS = dict(safe_threshold=0.07, min_firing_for_update=0.05,
                  tau_merge=0.62, drift_sensitivity=0.35)


def run_seed(seed: int) -> dict:
    """Uma configuração pesada do ponto 5, com o mesmo stream para cada repetição."""
    x, y = drift_stream("incremental", SAMPLES_PER_SEED,
                        position=2_000, width=2_000, seed=seed)
    events = Counter()
    times = {key: [] for key in ("create", "evict", "adapt", "class_change")}

    def on_event(row):
        kind = row["event"]
        events[kind] += 1
        if kind in times:
            times[kind].append(row["sample"])

    model = InstrumentedSafe(2, 2, max_rules=None, on_event=on_event,
                             **PARAMETERS)
    original = (EvolvingNeuroFuzzyUnimSafe(2, 2, max_rules=None,
                                          **PARAMETERS) if seed == 0 else None)
    predictions = np.empty(len(y), dtype=np.int8)
    started = perf_counter()
    for i in range(len(y)):
        xi, yi = x[i:i + 1], y[i:i + 1]
        predictions[i] = model.predict(xi)[0]
        if original is not None:
            expected = original.predict(xi)[0]
            original.partial_fit(xi, yi)
            if predictions[i] != expected:
                raise AssertionError(f"Diferença para o modelo original na observação {i + 1}")
        model.partial_fit(xi, yi)
    scores = []
    for label in (0, 1):
        tp = np.sum((y == label) & (predictions == label))
        denominator = np.sum(y == label) + np.sum(predictions == label)
        scores.append(2 * tp / denominator if denominator else 0.0)
    return dict(seed=seed, seconds=perf_counter() - started,
                peak_memory_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2,
                macro_f1=float(mean(scores)), final_rules=model.n_rules_,
                events=sum(events.values()),
                predictions_sha256=hashlib.sha256(predictions.tobytes()).hexdigest())


def main() -> None:
    if not REPO.is_dir():
        raise FileNotFoundError(f"Não encontrei o repositório em {REPO}")
    if WORKERS < 1:
        raise ValueError("WORKERS tem de ser pelo menos 1")
    result_file = HERE / f"results_30seeds_{WORKERS}workers.json"
    report = dict(repository=".", workers=WORKERS,
                  seeds=list(SEEDS), samples_per_seed=SAMPLES_PER_SEED,
                  scenario="incremental drift, early, no rule limit",
                  results=[])
    started = perf_counter()
    print(f"A iniciar {len(SEEDS)} seeds com {WORKERS} processos.", flush=True)
    print(f"Resultados: {result_file}\n", flush=True)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(run_seed, seed): seed for seed in SEEDS}
        for future in as_completed(futures):
            row = future.result()
            report["results"].append(row)
            report["results"].sort(key=lambda item: item["seed"])
            report["elapsed_seconds"] = perf_counter() - started
            result_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            print(f"{len(report['results']):2}/{len(SEEDS)} | seed {row['seed']:2} | "
                  f"{row['seconds']:6.1f} s | {row['peak_memory_mib']:5.1f} MiB | "
                  f"F1 {row['macro_f1']:.3f}", flush=True)
    elapsed = perf_counter() - started
    seconds = [row["seconds"] for row in report["results"]]
    memory = [row["peak_memory_mib"] for row in report["results"]]
    print(f"\nConcluído: {elapsed / 60:.1f} minutos de relógio; "
          f"mediana {median(seconds):.1f} s por seed; "
          f"maior memória por processo {max(memory):.1f} MiB.", flush=True)
    print("O ficheiro JSON é atualizado após cada seed; pode acompanhar o progresso nele.")


if __name__ == "__main__":
    main()
