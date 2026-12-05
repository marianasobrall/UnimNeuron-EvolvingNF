# Estudo separado: 30 seeds

Este diretório regista a execução alargada feita em 4 de dezembro de 2026.
O código e os resultados habituais do grupo, com **5 seeds**, continuam na
raiz do repositório, sem alterações. A execução alargada usa **30 seeds
emparelhadas (0–29) por configuração**. O código de base foi copiado da
`main` no commit `650fe6babb1a4631e4d9bddf44d0651f180bbe10`.

## Onde estão as duas versões

| Experiência | Execução habitual (5 seeds) | Estudo alargado (30 seeds) |
| --- | --- | --- |
| Complexidade | [resultado original](../../results/5_complexity/summary.json) | [resultado alargado](results/5_complexity/summary.json) |
| Tipos de drift | [resultado original](../../results/5_drift_types/summary.json) | [resultado alargado](results/5_drift_types/summary.json) |
| Drift recorrente | [resultado original](../../results/6_recurring_drift/summary.json) | [resultado alargado](results/6_recurring_drift/summary.json) |
| Limite de regras | [resultado original](../../results/7_rule_budget/full/summary.json) | [resultado alargado](results/7_rule_budget/full/summary.json) |
| Retenção | [resultado original](../../results/6_retention/recurring_summary.json) | [resultado alargado](results/6_retention/recurring_summary.json) |

Os notebooks originais ainda mostram a execução habitual. As figuras deste
diretório correspondem ao estudo de 30 seeds e não devem ser misturadas com
as figuras dos notebooks sem atualizar as respetivas legendas e números.

## O que foi executado

| Ponto | Configurações por seed | Execuções principais |
| --- | --- | ---: |
| 4: complexidade | 3 níveis × 2 limites | 180 |
| 5: tipos de drift | 2 posições × 3 tipos × 2 limites | 360 |
| 6: drift recorrente | 4 cenários × 2 limites | 240 |
| 7: limite de regras | 4 cenários × 4 limites | 480 |
| 8: retenção | 2 cenários × 3 políticas | 180 |
| **Total** | | **1 440** |

O ficheiro [RUN_30_SEEDS.py](RUN_30_SEEDS.py) coordenou as cinco etapas e
[ANALYZE_30_SEEDS.py](ANALYZE_30_SEEDS.py) calculou a análise estatística.
[RUN_30_SEEDS_status.json](RUN_30_SEEDS_status.json) regista as etapas
concluídas, versões e tempos. Os ficheiros em `experiments/` são cópias dos
scripts usados na execução. Em relação ao código de base, as únicas mudanças
nos scripts experimentais foram passar de 5 para 30 seeds nos pontos 4, 5 e
6, e limitar a 10 os processos simultâneos nos pontos 4, 5 e 7. Os restantes
scripts e a implementação do modelo foram copiados sem alterações funcionais.

Os cinco blocos foram avaliados com o mesmo stream dentro de cada cenário e
seed. Os cenários ABA e ABABA partilham as três primeiras fases para a mesma
seed; por isso, a análise estatística trata-os separadamente. A comparação
das políticas usa macro-F1 prequencial global, Friedman por cenário, testes
Wilcoxon emparelhados com correção de Holm nas seis comparações e intervalos
bootstrap emparelhados de 95% (20 000 repetições, seed 2026).

Verificação cruzada: os **240 valores individuais de macro-F1** das cinco
seeds originais coincidem exatamente com os correspondentes valores das
primeiras cinco seeds deste estudo, nos cinco pontos acima.

## Resultados de referência

Média do macro-F1 global, arredondada a quatro casas. Os valores da execução
habitual foram calculados a partir dos JSON já existentes na raiz; os da
execução alargada, a partir dos JSON deste diretório.

| Cenário e política de retenção | 5 seeds | 30 seeds |
| --- | ---: | ---: |
| ABA, suporte | 0,5742 | 0,5653 |
| ABA, LRU | 0,6559 | 0,6617 |
| ABA, FIFO | 0,6609 | 0,6650 |
| ABABA, suporte | 0,5796 | 0,5702 |
| ABABA, LRU | 0,6517 | 0,6559 |
| ABABA, FIFO | 0,6568 | 0,6594 |

No cenário ABABA, o macro-F1 médio por limite foi: 5 regras, 0,5796 (5
seeds) e 0,5702 (30); 10 regras, 0,6668 e 0,6511; 20 regras, 0,7000 e
0,6970; sem limite, 0,7881 e 0,7826. Estes números mostram que as médias
mudam com mais seeds, embora a ordenação principal se mantenha nestas
comparações. O relatório estatístico completo está em
[analysis/policy_stats.json](analysis/policy_stats.json).

O ensaio em [pilot/](pilot/) é **outra experiência**: uma configuração de
drift incremental, 20 000 observações por seed, 30 seeds e 10 processos.
Serviu para medir tempo e memória antes da execução completa. O respetivo
[código](pilot/benchmark_30_seeds.py) e
[JSON](pilot/results_30seeds_10workers.json) estão separados dos cinco pontos
comparativos. Não se devem somar as suas 30 execuções às 1 440 acima nem
substituir métricas do estudo completo pelos números do piloto.

## Reprodução

Usar Python 3.13 numa pasta virtual criada **aqui**, instalar
[requirements.txt](requirements.txt) e executar a partir deste diretório:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python RUN_30_SEEDS.py
```

O programa verifica os resumos antes de executar cada etapa. Como os cinco
resumos entregues já estão completos, uma nova chamada salta essas etapas.
Para repetir tudo, trabalhar numa **cópia** deste diretório e retirar nela os
JSON de resumo antes de executar. Os dados brutos CSV, ambientes virtuais,
ficheiros de cache e logs locais não foram incluídos, para manter o estudo
legível e evitar publicar caminhos pessoais. A reprodução integral gera-os
novamente. Para repetir apenas a análise estatística, executar
`.venv/bin/python ANALYZE_30_SEEDS.py`.
