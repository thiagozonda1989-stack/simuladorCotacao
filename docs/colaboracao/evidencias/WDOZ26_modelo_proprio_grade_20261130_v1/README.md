# Rodada 26 · modelo próprio de VWAP para o WDOZ26

Criamos o **WDO VWAP v1.0** e testamos todas as **576 combinações** da grade nas **58 datas disponíveis**. Nenhuma passou os critérios de ajuste. Nenhuma ficou positiva nos dois custos tanto no recorte inicial quanto no posterior. A reversão #456 foi o melhor diagnóstico entre os perfis com amostra mínima no ajuste, mas perdeu **R$ 1.662,00** no recorte posterior com custo principal. [Grade completa](grade.csv) · [Finalistas por pregão](por_pregao.csv)

## Modelo

NTSL para OHLC de 1 minuto. Usa direção e recuperação do candle, média de preço, ATR, VWAP diária e contagem de negócios. A posição máxima do teste é de um contrato, sem reforços. [Código NTSL](../../../../estrategias/execucao/modelo_wdo_vwap_v1_0.ntsl)

- **Modo 0, retomada.** Compra quando o preço está acima da VWAP, toca a média móvel com a mínima e fecha acima da média, da abertura e do fechamento anterior. A distância entre média e fechamento deve ficar dentro do múltiplo de ATR. O sinal de venda é simétrico.
- **Modo 1, reversão.** Compra abaixo da VWAP quando a mínima se afasta pelo múltiplo de ATR e o fechamento recupera em relação à abertura e ao fechamento anterior. A venda usa a máxima acima da VWAP e um fechamento de reação para baixo.
- **Execução.** A janela de leitura deve ter minutos consecutivos no mesmo pregão. O sinal usa o fechamento do candle e a ordem é elegível na abertura seguinte. Proteções são definidas em ticks a partir do preenchimento e avaliadas desde o candle da entrada. Em ambiguidade de toque entre alvo e stop, vale o tratamento conservador do motor. A ordem stop-limit tem folga de dois ticks.
- **Risco.** A trava diária de R$ 250 usa o resultado líquido com posição marcada no fechamento. A saída por prazo ou trava é solicitada no fechamento e pode ocorrer na abertura seguinte. Em lacunas, o motor cancela as ordens válidas pelo procedimento padrão. Nos replays, a pior perda diária pode ultrapassar R$ 250 por causa de variação intrabar, gaps e do preço da próxima execução.

A entrada é permitida de 09h15 a 16h45, com até 24 solicitações por sessão e zeragem programada a partir de 17h00. A faixa de ATR elegível é de 2 a 40 ticks. O tempo máximo parametriza o momento em que a saída é solicitada, medido em minutos desde a abertura esperada da entrada. [Protocolo](protocolo.json) · [Casos sintéticos](../../../../tests/test_wdo_vwap.py)

## Dados e grade

Fonte WDOZ26 de 01/09 a 30/11/2026, SHA-256 `bdf3cfb19500a2cdf4ff060c2894153a2a3ba57fd6b823e4cbd42316bab3648d`, com 10.000 barras, **57 datas parciais e uma completa**. O split congelado usa 52 datas até 19/11 para ajuste (6.646 barras) e seis datas de 23 a 30/11 para o recorte posterior (3.354 barras). 30/11 é o único dia completo e já havia sido estudado nas rodadas anteriores. A comparação posterior é cronológica e exploratória. [Cobertura da fonte](../WDOZ26_todos_pregoes_20261130_v1/cobertura.csv)

A VWAP foi reconstruída a partir de preço médio calculado por volume financeiro e quantidade. Datas sem operação foram contadas. As lacunas permanecem na série. A diferença de liquidez entre recortes é material. Com janela de 5 e mínimo de 15 negócios, 374 barras passaram pelo horário e continuidade no ajuste, ante 1.892 no recorte posterior. Com mínimo de 400, o placar foi zero ante 442, mesmo antes de ATR e sinal.

| Parâmetro variado | Valores |
|---|---|
| Sinal | Retomada, reversão |
| Período de média e ATR | 5, 9 candles |
| Mínimo de negócios por candle | 15, 40, 120, 400 |
| Alvo | 8, 14, 22 ticks |
| Stop | 8, 14, 20 ticks |
| Prazo para solicitar saída | 3, 8 min |
| Distância relativa | 0,75, 1,50 ATR |

O produto cartesiano tem 576 combinações. São 1.152 replays de ajuste, 1.152 da série completa e 4 replays detalhados dos dois líderes. O custo principal foi R$ 1,10 por contrato e lado com 1 tick de slippage. O estresse foi R$ 2,00 por lado e 2 ticks. Tick de 0,5 ponto, R$ 5 por contrato. Preservaram-se as funções de execução OHLC e foram habilitadas as proteções persistentes e a avaliação pós-preenchimento já existentes no motor.

Os critérios por custo até 19/11 foram líquido positivo, pelo menos 24 operações em seis dias ou mais, pelo menos 45% de acerto e drawdown de até R$ 500. A pontuação usa o menor líquido, descontada metade do maior drawdown. Das 576 combinações, 103 atingiram a amostra mínima nos dois custos. Os líderes por modo foram congelados antes da execução das 10.000 barras. O recorte completo reproduziu as métricas de ajuste de todas as combinações. [Congelamento do ajuste](congelado.json)

## Comparação

| Perfil e recorte | Operações principal | Acertos principal | Líquido principal | Drawdown principal | Líquido estresse |
|---|---:|---:|---:|---:|---:|
| #456 reversão · ajuste | 49 | 29/49 | R$ 17,20 | R$ 267,60 | −R$ 262,00 |
| #456 reversão · posterior | 60 | 22/60 | −R$ 1.662,00 | R$ 1.729,80 | −R$ 1.762,00 |
| #456 reversão · 58 datas | 109 | 51/109 | −R$ 1.644,80 | R$ 1.769,20 | −R$ 2.024,00 |
| #27 retomada · 58 datas | 149 | 44/149 | −R$ 867,80 | R$ 1.298,00 | −R$ 2.359,00 |
| Controle anterior v5.9 · 1 fixo · 58 datas | 12 | 8/12 | R$ 883,60 | R$ 239,40 | R$ 676,00 |

O #456 operou em 16 datas e perdeu R$ 277,00 em 30/11, único pregão completo. As lacunas ocorreram com posição aberta em 28 momentos no custo principal e 27 no estresse. A perda de seu pior dia chegou a R$ 332,60 e R$ 349,00, respectivamente. O #27 operou em 13 datas e fez R$ 22,20 em 30/11 com custo principal, ante −R$ 276,00 sob estresse. [Detalhes dos finalistas](finalistas.json) · [Controle anterior](../WDOZ26_todos_pregoes_20261130_v1/README.md)

### Diagnóstico retrospectivo da grade inteira

- 25 configurações tiveram líquido positivo nos dois custos nas 58 datas. O maior líquido no custo principal foi do **#240**, com **R$ 949,20**, 39 operações e 27 acertos em cinco datas. No estresse, fez **R$ 57,00** em 37 operações e drawdown de **R$ 445,00**. Não operou no recorte de ajuste.
- O **#263** maximizou o menor dos líquidos, com **R$ 512,20** no principal e **R$ 424,00** no estresse. Teve 19 acertos em 24 operações, todos em 30/11. Também não operou no ajuste.
- Nenhuma combinação ficou positiva nos dois recortes e custos. Nenhuma atingiu R$ 3 mil líquidos em uma data. Os resultados #240 e #263 foram localizados após abrir o recorte posterior e ficam como diagnóstico. [Todos os parâmetros e resultados](grade.csv)

## Reprodução

- SHA executado `2c760c451c54dd5d6af4f277e37dc95f4d7d4620`. Referência `c7c2a9f07f44580b307fe00a621834a381173c64`.
- A suíte passou com 166 testes. Os sete casos novos cobrem compra e venda, causalidade do sinal, liquidez, lacunas, retorno à VWAP, prioridade de stop em ambiguidade e saída por prazo. Os 18 replays da rodada 25 mantiveram os resultados. A repetição da grade e dos finalistas gerou os três JSONs idênticos byte a byte.
- O teste foi executado no simulador OHLC. A compilação e a execução nativa no Profit permanecem pendentes. As cotações originais ficam no Windows.
- Os valores inteiros de tick, o código, os dados agregados e a divisão cronológica estão versionados. [Hashes](SHA256SUMS.txt)

```powershell
$protocolo = "docs/colaboracao/evidencias/WDOZ26_modelo_proprio_grade_20261130_v1/protocolo.json"
py -3.11 -m tools.wdo_modelo_grade --wdo $csvWdo --protocolo $protocolo --saida $destinoNovo
py -3.11 -m pytest -q
```
