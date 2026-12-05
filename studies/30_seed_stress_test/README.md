# Estudo separado: 30 seeds

Este diretório regista a execução alargada feita em 4 de dezembro de 2026.
O código e os resultados habituais do grupo, com **5 seeds**, continuam na
raiz do repositório, sem alterações. A execução alargada usa **30 seeds
emparelhadas (0–29) por configuração**. O código de base foi copiado da
`main` no commit `650fe6babb1a4631e4d9bddf44d0651f180bbe10`.

## Onde estão as duas versões

| Experiência | Cópia dos resumos habituais (5 seeds) | Estudo alargado (30 seeds) |
| --- | --- | --- |
| Complexidade | [5 seeds](reference_5_seed/results/5_complexity/summary.json) | [30 seeds](results/5_complexity/summary.json) |
| Tipos de drift | [5 seeds](reference_5_seed/results/5_drift_types/summary.json) | [30 seeds](results/5_drift_types/summary.json) |
| Drift recorrente | [5 seeds](reference_5_seed/results/6_recurring_drift/summary.json) | [30 seeds](results/6_recurring_drift/summary.json) |
| Limite de regras | [5 seeds](reference_5_seed/results/7_rule_budget/full/summary.json) | [30 seeds](results/7_rule_budget/full/summary.json) |
| Retenção | [5 seeds](reference_5_seed/results/6_retention/recurring_summary.json) | [30 seeds](results/6_retention/recurring_summary.json) |

As cópias em `reference_5_seed/` são idênticas aos resumos correspondentes
em `../../results/` no commit de base. Assim, este diretório também pode ser
enviado isoladamente como ZIP sem perder a comparação.

Os notebooks da raiz ainda mostram 5 seeds; as figuras desta pasta mostram 30.

## O que foi executado

| Ponto | Configurações por seed | Execuções principais |
| --- | --- | ---: |
| 4: complexidade | 3 níveis × 2 limites | 180 |
| 5: tipos de drift | 2 posições × 3 tipos × 2 limites | 360 |
| 6: drift recorrente | 4 cenários × 2 limites | 240 |
| 7: limite de regras | 4 cenários × 4 limites | 480 |
| 8: retenção | 2 cenários × 3 políticas | 180 |
| **Total** | | **1 440** |

O [orquestrador](RUN_30_SEEDS.py) correu as cinco etapas, e o
[estado](RUN_30_SEEDS_status.json) guarda versões e tempos. `experiments/`,
`src/` e o modelo são uma cópia do código executado, incluída para que o ZIP
continue reproduzível se a `main` mudar. As mudanças funcionais nos scripts
experimentais foram aumentar as seeds de 5 para 30 e limitar os pontos
paralelos a 10 processos.

O [guia de resultados](RESULTS_INTERPRETATION.md) explica as diferenças face
às 5 seeds e a relação com `results_exp/` e `results_exp2/`. Os testes
estatísticos do ponto 8 estão em [policy_stats.json](analysis/policy_stats.json).
O [verificador](VERIFY_STUDY.py) confirma que as primeiras cinco seeds
reproduzem os 240 valores individuais da execução habitual.

O [piloto](pilot/) mediu tempo e memória numa única configuração de drift
incremental; não faz parte das 1 440 execuções comparativas.

O [registo do Terminal](evidence/terminal_output_redacted.txt) mantém as 785
linhas da sessão, incluindo o fecho `[Process completed]`. Só foram ocultados
o utilizador e os caminhos locais; os resultados e horários ficaram iguais.
SHA-256 do ficheiro recebido (`Teste 30 Seeds output.txt`):
`a505669c31fb5cf173dcb0ba17ec6418448497d9de7532e003d11a80f3dc96a3`.

## Reprodução

Usar Python 3.13 numa pasta virtual criada **aqui**, instalar
[requirements.txt](requirements.txt) e executar a partir deste diretório:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python VERIFY_STUDY.py
.venv/bin/python RUN_30_SEEDS.py
```

O programa verifica os resumos antes de executar cada etapa. Como os cinco
resumos entregues já estão completos, uma nova chamada salta essas etapas.
Para repetir tudo, trabalhar numa **cópia** deste diretório e retirar nela os
JSON de resumo antes de executar. Os dados brutos CSV, ambientes virtuais,
ficheiros de cache e logs completos com caminhos pessoais não foram incluídos,
para manter o estudo legível. A reprodução integral gera novamente os dados
brutos. Para repetir apenas a análise estatística, executar
`.venv/bin/python ANALYZE_30_SEEDS.py`.
