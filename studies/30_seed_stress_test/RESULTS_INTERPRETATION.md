# Como interpretar a execução de 30 seeds

Este guia acompanha os JSON, as figuras e o código deste diretório. As
conclusões abaixo são **sobre estes streams sintéticos e estes parâmetros**;
não substituem a discussão científica do artigo do grupo.

## Antes de comparar números

- Uma *seed* altera a realização aleatória do stream. Dentro de cada cenário
  e seed, as configurações comparadas recebem os mesmos dados. As seeds 0–4
  são as da execução habitual; a execução maior acrescenta 5–29.
- A avaliação é **prequencial**: primeiro prevê-se a classe da observação e
  só depois se atualiza o modelo com a resposta correta.
- **Macro-F1** é a média do F1 de cada classe, entre 0 e 1. Valores mais
  altos indicam melhor equilíbrio entre deteção e falsos alarmes das duas
  classes. É diferente de accuracy e de F1 calculado numa janela curta.
- Os valores em tabelas são médias entre seeds, arredondadas a quatro casas.
  O desvio-padrão descreve a variação entre streams. Os 240 resultados
  individuais das primeiras cinco seeds coincidem exatamente nas duas
  execuções, nos cinco pontos; mudar de 5 para 30 altera a média porque
  acrescenta 25 streams, **não porque o algoritmo tenha mudado**.

## Ponto 4: complexidade dos dados

Cada stream estacionário tem 30 000 observações. `simple`, `medium` e
`overlap` aumentam a dificuldade de separar as classes. `capped` permite no
máximo 5 regras; `uncapped` não impõe esse teto.

| Dados | 5 regras: F1 com 5 → 30 seeds | Sem limite: F1 com 5 → 30 seeds |
| --- | ---: | ---: |
| Simples | 0,8678 → 0,8566 | 0,9649 → 0,9634 |
| Médios | 0,5890 → 0,6261 | 0,6710 → 0,6742 |
| Sobrepostos | 0,5061 → 0,5075 | 0,5164 → 0,5162 |

O modelo sem limite tem melhor média nos três níveis. No caso simples com 5
regras, a média de 0,8566 esconde grande variação: desvio-padrão de 0,1910,
mediana de 0,9398 e cinco seeds abaixo de 0,6. Isso indica sensibilidade à
realização do stream, não uma falha de execução por si só. Com 5 regras,
cerca de 99,95% das regras criadas foram eliminadas na própria observação
(`immediate_eviction_share`), sinal de pressão do limite sobre novas regras.
No caso sobreposto, ambos os modelos ficam perto de 0,5 de macro-F1; mais
regras ajudam pouco nesta configuração.

## Ponto 5: tipos e momentos de drift

Cada stream tem 20 000 observações. A mudança começa na observação 2 000
(`early`) ou 10 000 (`late`), e é abrupta, gradual ou incremental. Para cada
caso há versões com 5 regras e sem limite. `drop` mede a queda do macro-F1
em janela relativamente ao nível anterior; `time_below` conta observações,
nos 5 000 exemplos após o início da mudança, em que o F1 em janela fica
abaixo de 90% do nível anterior. **Menor é melhor** para ambas as medidas,
mas um valor isolado não descreve a recuperação completa.

| Sem limite, 30 seeds | F1 global | Queda média | Observações abaixo do limiar |
| --- | ---: | ---: | ---: |
| Early, abrupto | 0,7860 | 0,0321 | 208 |
| Early, gradual | 0,7961 | 0,0530 | 162 |
| Early, incremental | 0,7977 | 0,0872 | 298 |
| Late, abrupto | 0,7842 | 0,0294 | 44 |
| Late, gradual | 0,7824 | 0,0578 | 126 |
| Late, incremental | 0,7824 | 0,0824 | 216 |

Os casos com 5 regras tiveram macro-F1 global aproximadamente entre 0,526
e 0,545, abaixo das versões sem limite, aproximadamente entre 0,782 e 0,798.
O drift incremental não foi uniformemente mais fácil: nestes dados teve a
maior queda média. A classificação dos tipos pela média é **descritiva**;
este estudo não fez um teste estatístico específico para ordenar os três
tipos de drift.

## Ponto 6: conceitos que regressam

Cada fase tem 3 000 observações. `AAA` mantém o mesmo conceito; `ABB` muda
uma vez; `ABA` e `ABABA` fazem regressar conceitos anteriores. Uma cópia
vazia do modelo aprende apenas a fase de regresso para servir de referência
`fresh` com **os mesmos dados**; a diferença `early_f1_difference` compara o
modelo que continuou a aprender com essa referência nas primeiras 500
observações da fase.

| Cenário | F1 global com 5 regras, 30 seeds | F1 global sem limite, 30 seeds |
| --- | ---: | ---: |
| AAA | 0,5781 | 0,6981 |
| ABB | 0,5347 | 0,7833 |
| ABA | 0,5653 | 0,7723 |
| ABABA | 0,5702 | 0,7826 |

Sem limite, a vantagem média nas primeiras 500 observações do regresso foi
`+0,1320` em B2 (29/30 seeds positivas) e `+0,0901` em A3 (25/30) no
cenário ABABA. Com 5 regras, B2 foi `-0,0279` (11/30 positivas), mostrando
que o benefício de continuar a aprender não é robusto sob esse limite. Os
JSON também registam sobrevivência, ativação, centro e largura das regras.
Uma vantagem sobre o modelo vazio **não prova, sozinha, reutilização causal
de regras antigas**: o modelo contínuo tem mais treino e outra estrutura.
Usar esses registos estruturais para sustentar a interpretação do artigo.

## Ponto 7: orçamento de regras

Aqui os streams, seeds e parâmetros do ponto 6 são mantidos; muda apenas
`max_rules` (5, 10, 20 ou sem limite), mantendo a política original de
retenção por suporte. No cenário ABABA:

| Máximo de regras | F1 com 5 seeds | F1 com 30 seeds | Regras ativas médias, 30 seeds |
| --- | ---: | ---: | ---: |
| 5 | 0,5796 | 0,5702 | 5,0 |
| 10 | 0,6668 | 0,6511 | 10,0 |
| 20 | 0,7000 | 0,6970 | 19,9 |
| Sem limite | 0,7881 | 0,7826 | 72,0 |

O ganho de F1 aumenta com o orçamento neste cenário, mas implica manter
mais regras. Estes resultados mostram o compromisso entre precisão
preditiva e tamanho do modelo **nesta implementação e nestes streams**;
não definem um limite ideal universal. Os tempos por execução estão no JSON,
mas não devem ser comparados diretamente com `results_exp/` nem usados como
benchmark isolado de CPU, pois incluem verificações e registos.

## Ponto 8: política de retenção sob limite de 5 regras

Nos mesmos streams recorrentes, as três políticas são: `support` (original,
baseada no suporte acumulado), `lru` (uso recente) e `fifo` (ordem de
entrada). As três recebem exatamente o mesmo stream dentro de cada seed.

| Cenário e política | F1 global, 5 seeds | F1 global, 30 seeds |
| --- | ---: | ---: |
| ABA, suporte | 0,5742 | 0,5653 |
| ABA, LRU | 0,6559 | 0,6617 |
| ABA, FIFO | 0,6609 | 0,6650 |
| ABABA, suporte | 0,5796 | 0,5702 |
| ABABA, LRU | 0,6517 | 0,6559 |
| ABABA, FIFO | 0,6568 | 0,6594 |

No ABABA com 30 seeds, FIFO supera suporte em `+0,0891` de macro-F1,
IC bootstrap 95% `[+0,0805; +0,0974]`; LRU supera suporte em `+0,0856`,
IC `[+0,0765; +0,0942]`. FIFO supera LRU em apenas `+0,0035`, IC
`[+0,0022; +0,0047]`. Os seis testes Wilcoxon foram corrigidos por Holm;
o *p* corrigido para FIFO versus LRU em ABABA é `0,00003649`. Assim, a
diferença é detetável neste desenho, mas **muito pequena em valor prático**.
Os IC bootstrap apresentados são intervalos pontuais, sem correção
simultânea por multiplicidade.

Um resultado estrutural ajuda a interpretar: nas fases de regresso do
ABABA, `support` conservou em média os 5 IDs de regras da primeira
ocorrência do conceito, enquanto LRU e FIFO conservaram 0 desses IDs no
início do regresso. Apesar disso, LRU/FIFO tiveram melhor F1. Preservar
IDs antigos não equivale a preservar conhecimento útil; a adaptação pode
exigir a entrada de regras novas. Isto é uma interpretação compatível com
os registos, não prova causal completa do mecanismo.

## Ensaio piloto e outras pastas do repositório

`pilot/` contém **uma única configuração** de drift incremental: 30 seeds,
20 000 observações por seed e 10 processos. O JSON regista 417,1 segundos
de tempo total, mediana de 125,2 segundos por seed e pico de 38,7 MiB por
processo. Serviu para verificar viabilidade no computador; não substitui
as 1 440 execuções principais e não deve ser comparado diretamente com
o tempo da sessão completa.

`results_exp/` é o conjunto original de comparações entre UnimNeuron e
outros modelos em datasets reais e sintéticos, produzido pelo protocolo de
`exp_sota_comparison.py`; reporta sobretudo **accuracy**. `results_exp2/`
contém gráficos e tabela de **ablação** dos componentes do UnimNeuron.
O script atual `exp_ablation.py` aponta para `results_exp3/`, portanto a
proveniência exata da pasta `results_exp2/` não está estabelecida pelo
script atual. São experiências conceptualmente relacionadas, mas **não são
as versões de 5 ou 30 seeds dos pontos 4–8**. Diferem em datasets, métricas,
pré-processamento e perguntas experimentais. Não comparar as suas accuracy
com o macro-F1 deste estudo como se fossem a mesma medida.

## Evidência e próximo uso

O registo em `evidence/terminal_output_redacted.txt` mostra, numa sessão
de 4 de dezembro de 2026, o início e conclusão das cinco etapas, seguido
da análise estatística e de `[Process completed]`. `RUN_30_SEEDS_status.json`
e `VERIFY_STUDY.py` conferem a presença dos resultados e das 30 seeds.
Estes elementos são suficientes para **auditar os artefactos entregues**;
uma reprodução independente continua a ser a confirmação mais forte.

Se os números de 30 seeds forem usados no artigo ou na apresentação, as
tabelas, figuras, legendas e texto ainda precisam de ser atualizados pela
equipa. Em particular, indicar sempre o número de seeds e evitar afirmar
que os cinco pontos tiveram testes estatísticos: o teste emparelhado incluído
aqui incide sobre as políticas de retenção do ponto 8.
