# Rodada 24 · risco e frequência no WDOZ26

No pregão de 30/11/2026, reduzir só o teto de risco projetado para **R$ 750** manteve 9 operações e reduziu o drawdown de R$ 488,80 para **R$ 374,40**. No diagnóstico retrospectivo das 192 combinações, a melhor configuração com pelo menos 12 operações nos dois custos fez **13 operações, R$ 695,40 líquidos e drawdown de R$ 351,00** no custo principal. Nenhuma combinação superou simultaneamente frequência, líquido e drawdown da rodada 23 nos dois custos. [Matriz dos controles e finalistas](comparacao.csv) · [Grade completa no pregão](diagnostico_grade.json)

## Amostra, critérios e controles

Usamos o mesmo WDOZ26 em OHLC de 1 minuto, a única sessão completa de 30/11/2026 e 86 candles de aquecimento de 27/11. O tick vale 0,5 ponto e R$ 5 por contrato. O custo principal foi de R$ 1,10 por contrato e lado, com 1 tick de slippage. O estresse usou R$ 2,00 e 2 ticks. Foram preservados o motor, a v5.9, o stop ancorado na primeira entrada, a VWAP reconstruída, a agressão nativa da exportação, as janelas de notícia e a execução dos reforços na próxima abertura. O original ficou no Windows. [Cobertura e configuração de origem](../WDOZ26_preco_medio_20261130_v1/README.md)

No controle que varia **somente o teto**, mantivemos o potencial de cinco contratos, o stop de 35 pontos, o alvo de 15 e a trava diária de R$ 2.000 da rodada 23. Na busca combinada, os três perfis de risco ficaram em R$ 500/R$ 600 com até dois contratos, R$ 750/R$ 850 com até três e R$ 1.000/R$ 1.100 com até três. Cada par representa o teto projetado da operação e a trava diária. Todos começam com um contrato e sobem de um em um. A busca variou alvo de 5 a 15 pontos, stop de 8 a 25, Z-score 0,85 ou 1,15 e espera de um ou três candles. O limite de 18 entradas permitiu medir a frequência sem o teto anterior de 10. [Protocolo](protocolo.json)

A grade de 192 configurações foi executada só no recorte até 13:29 para escolher os finalistas iniciais. O último sinal de entrada foi permitido às 13:24, com zeragem horária após 13:27. Um candidato passava com lucro positivo, pelo menos 7 operações, 45% de acerto e drawdown de até R$ 400 **em cada custo**. O perfil de equilíbrio maximiza o menor líquido, menos metade do maior drawdown. Os outros finalistas maximizam a menor frequência ou minimizam o maior drawdown, com prioridade à pontuação em empates. Passaram 150 configurações nessa etapa. Congelamos os três finalistas antes do replay da tarde e da sessão completa. A tarde começa com posição zerada e indicadores aquecidos. [Seleção e vetores completos](selecao.json)

Depois do congelamento, rodamos as 192 configurações na sessão inteira como **diagnóstico retrospectivo**, sem reclassificar os finalistas. São 384 replays da manhã, 32 de comparação e 384 diagnósticos da sessão completa. Drawdown mede a queda acumulada do líquido entre operações encerradas. Queda intratrade, posição na fila e sequência de negócios dentro da barra não são medidas pela série OHLC.

## Resultados

| Controle ou finalista, custo principal | Operações | Acertos | Líquido no dia | Drawdown no dia | Líquido sob estresse |
|---|---:|---:|---:|---:|---:|
| Rodada 23, teto R$ 1.900 | 9 | 7/9 | R$ 997,60 | R$ 488,80 | R$ 892,00 |
| Só teto R$ 500 | 9 | 6/9 | R$ 635,20 | R$ 239,40 | R$ 443,00 |
| Só teto R$ 750 | 9 | 7/9 | R$ 954,20 | R$ 374,40 | R$ 874,00 |
| Só teto R$ 1.000 | 9 | 7/9 | R$ 1.029,80 | R$ 456,60 | R$ 1.030,00 |
| Equilíbrio da manhã, #125 | 9 | 6/9 | R$ 1.004,80 | R$ 481,00 | R$ 916,00 |
| Frequência da manhã, #5 | 18 | 12/18 | −R$ 75,60 | R$ 368,20 | −R$ 207,00 |
| Menor drawdown da manhã, #93 | 11 | 9/11 | R$ 550,40 | R$ 481,00 | R$ 468,00 |
| Diagnóstico de frequência no dia, #53 | 13 | 8/13 | R$ 695,40 | R$ 351,00 | R$ 548,00 |

Com R$ 750 no teste de teto isolado, foram 5 reforços e 2 contratos no pico. O líquido caiu R$ 43,40 e o drawdown caiu R$ 114,40. R$ 1.000 permitiu 3 contratos no cenário principal, elevou o líquido R$ 32,20 e reduziu o drawdown R$ 32,20, mantendo a frequência. Sob estresse, houve um reforço a menos e o pico foi de dois contratos. As diferenças de lote e execução explicam por que o resultado sob estresse desse controle não segue a ordem dos custos.

O finalista de frequência da manhã teve 18 operações na sessão completa e uma barra com ambiguidade OHLC em cada custo. Os três finalistas fecharam a tarde isolada no negativo nos dois custos. No cenário principal, o recorte deu −R$ 481,00 para #125 e #93 e −R$ 154,20 para #5. [Resultados dos finalistas](comparacao.json)

Na grade retrospectiva, 103 configurações atingiram pelo menos 12 operações nos dois custos. Dessas, 33 foram positivas em ambos. O **#53** teve o maior líquido no pior custo entre as configurações que atingiram essa frequência. Nenhuma chegou a R$ 3 mil líquidos. O #53 aumentou a frequência de 9 para 13, reduziu o drawdown em R$ 137,80 e perdeu R$ 302,20 de líquido frente à referência. Fez 8/13 acertos (61,5%), teve pior operação de −R$ 194,40, máximo de dois contratos e 5 reforços. Sob estresse, fez 8/13 acertos, drawdown de R$ 435,00 e pior operação de −R$ 253,00. Nenhuma barra ambígua foi registrada nos dois custos desse perfil. [Grade retrospectiva](diagnostico_grade.json)

### Parâmetros do #53

| Controle | Valor |
|---|---:|
| Lote inicial / incremento / máximo | 1 / 1 / 2 |
| Teto projetado da operação / trava diária | R$ 500 / R$ 600 |
| Alvo / stop / folga stop-limit | 15 / 12 / 1 ponto |
| Passo do reforço | 3 pontos |
| Z-score / espera / máximo de entradas | 0,85 / 1 candle / 18 |
| Mínimo de negócios | 400 |

O vetor completo consta no registro de ID 53. O teto projetado é aplicado à estimativa no limite do stop incluindo taxas. O stop-limit pode ficar sem preenchimento em gaps e o resultado realizado pode ultrapassar a projeção. A evidência é exploratória, baseada em um pregão já estudado, sem validação nativa do Profit ou em sessão inédita.

## Reprodução

- SHA executado `d3a8aa46aec1d73c7896179d9448cd293266c2c1`. Referência `7c4f5c13a1c9eaa43cade003ea967abb0974d4af`.
- O replay revalidou os indicadores de resultado da rodada 23 em ambos os custos. A suíte passou com 159 testes. A repetição produziu os três JSONs idênticos byte a byte. [Hashes dos artefatos](SHA256SUMS.txt)

```powershell
$protocolo = "docs/colaboracao/evidencias/WDOZ26_risco_conservador_20261130_v1/protocolo.json"
py -3.11 -m tools.wdo_busca_conservadora --wdo $csvWdo --protocolo $protocolo --saida $destinoNovo
py -3.11 -m pytest -q
```
