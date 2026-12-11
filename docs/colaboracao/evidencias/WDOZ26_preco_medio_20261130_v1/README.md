# Rodada 23 · preço médio na v5.9 experimental para WDO

A v5.9 começa com um contrato e permite reforços de um, até o máximo de cinco. No replay do único pregão completo disponível, 30/11/2026, o cenário principal fez **R$ 997,60 líquidos em nove operações**, com **7/9 acertos** e **R$ 488,80 de drawdown**. O lote chegou a quatro. Os testes sintéticos cobrem a progressão até cinco nos dois lados. [Matriz de resultados](replays.csv)

## Regra e configuração

A fonte `Modelo_Unificado_v5_9.ntsl` deriva da v5.8. Para o teste, herda o perfil vencedor do AG da rodada 22, com alvo de 15 pontos, stop de 35, folga do stop-limit de 1 ponto e mínimo de negócios 400. O perfil anterior e a v5.8 permanecem versionados. A função vem com `p_Media_Ativa=0` por padrão. [Fonte NTSL](../../../../estrategias/execucao/Modelo_Unificado_v5_9.ntsl) · [Perfil de origem](../WDOZ26_ag_20261130_v1/congelado.json)

| Input | Valor no cenário principal |
|---|---:|
| `p_Exec_Tick` e `p_Media_Ativa` | 0 e 1 |
| `p_Lote_Inicial` | 1 |
| `p_Lote_Maximo` | 5 |
| `p_Lote_Incremento` | 1 |
| `p_Passo_Media_Pontos` | 5 pts |
| `p_Risco_Max_Operacao` | R$ 1.900 |
| `p_Perda_Max_Dia` | R$ 2.000 |
| `p_Valor_Ponto` | R$ 10 por contrato |
| `p_Custo_Lado` | R$ 1,10 por contrato e lado |

- **Solicitação.** Com posição aberta, o fechamento deve estar adverso à média, a pelo menos um passo do último preenchimento e acima do stop na compra ou abaixo dele na venda. A barra deve mostrar reação na direção da posição, fechando acima da abertura na compra e abaixo na venda. Valem o filtro de negócios e as janelas de entrada e notícia originais. Limita o incremento ao espaço restante e solicita no máximo um reforço por candle.
- **Abertura.** No modo experimental do simulador, o motor confere se existe stop-limit elegível para a posição atual. Cancela o reforço se a abertura ou o preço com slippage já ultrapassou o stop, se o stop já disparou, se a proteção de alvo já executaria na abertura, se há uma ordem concorrente incompatível ou se o preço de preenchimento não melhora a média. Uma lacuna cancela a solicitação de reforço. Os demais efeitos das lacunas seguem as regras OHLC existentes.
- **Preço médio e proteção.** A média pondera apenas contratos realmente preenchidos. O preço do último reforço é recuperado pela diferença entre as quantidades e médias antes e depois do preenchimento. Após o reforço, a avaliação com a última barra fechada redimensiona stop e alvo para toda a posição antes de testar máxima e mínima. O stop fica ancorado na primeira entrada. O alvo acompanha a média ponderada e é arredondado para a grade, para cima na venda de cobertura e para baixo na compra de cobertura. Os três plots exibem média, stop e alvo.
- **Risco.** O limite por operação projeta a distância até o limite do stop com o lote proposto, incluindo taxas dos dois lados. A projeção supõe que a posição possa sair no preço limite. Em gap, o stop-limit pode disparar sem preencher. A trava diária usa resultado realizado líquido mais posição em aberto avaliada no fechamento. Acionada, pede zeragem e bloqueia novas entradas até a troca de pregão. A próxima abertura pode realizar perda superior à estimativa. A prioridade e a proteção do reforço foram testadas no simulador. O comportamento em conta real, preenchimento parcial e a sequência nativa no Profit seguem pendentes.

A combinação usada no motor é `--avaliacao-pos-preenchimento --reforco-posicao-na-abertura`, com ordens na próxima barra, latência adicional zero, fricção principal de 1 tick e R$ 1,10 por contrato e lado. O estresse usa 2 ticks e R$ 2,00 por contrato e lado, com esse mesmo custo na projeção de risco. Preserva-se a semântica OHLC do stop-limit. [Protocolo](protocolo.json) · [Parâmetros efetivos por execução](resultado.json)

## Comparação no WDOZ26

A fonte de 1 minuto é a da rodada 22, SHA-256 `bdf3cfb19500a2cdf4ff060c2894153a2a3ba57fd6b823e4cbd42316bab3648d`. Há 10.000 candles em 58 datas e um único pregão completo, 30/11. Foram usadas 86 barras consecutivas de 27/11 para aquecimento. Hora local America/Sao_Paulo. A agressão veio da exportação nativa. A VWAP foi reconstruída com volume e quantidade. A tarde começa às 13:30 com indicadores aquecidos e posição inicialmente zerada. A sessão já era conhecida. [Cobertura e origem](../WDOZ26_ag_20261130_v1/README.md)

| Cenário principal, dia completo | Líquido | Acertos | Drawdown | Reforços | Lote observado |
|---|---:|---:|---:|---:|---:|
| v5.8 fixa · 5 | R$ 3.176,00 | 6/9 | R$ 1.197,00 | 0 | 5 |
| v5.9 controle · 1 | R$ 635,20 | 6/9 | R$ 239,40 | 0 | 1 |
| v5.9 controle · 5 | R$ 3.176,00 | 6/9 | R$ 1.197,00 | 0 | 5 |
| v5.9 escalonada · passo 5 | R$ 997,60 | 7/9 | R$ 488,80 | 8 | 4 |
| Sensibilidade · passo 2,5 | R$ 843,20 | 7/9 | R$ 786,00 | 10 | 5 |
| Sensibilidade · passo 7,5 | R$ 771,40 | 6/9 | R$ 398,80 | 4 | 3 |

No cenário principal, cinco operações receberam reforços e a média melhorou 5,52 pontos, em média, nesse grupo, medidos do primeiro preenchimento à média final na direção que aproxima a posição do preço adverso. A pior operação foi de −R$ 488,80. Contra o controle de um contrato, a versão escalonada ganhou mais R$ 362,40 e o drawdown aumentou R$ 249,40. Contra cinco fixos, o líquido caiu R$ 2.178,40 e o drawdown caiu R$ 708,20. O resultado ficou R$ 2.002,40 abaixo da meta diária de R$ 3 mil. A tarde isolada deu −R$ 483,20 com o passo principal. No estresse, essa variante fez R$ 892,00 na sessão completa e −R$ 559,00 na tarde. O passo de 2,5 atingiu o teto de cinco e teve maior drawdown. Os passos de sensibilidade foram declarados antes do replay. [Matriz completa](replays.csv)

## Reprodução e testes

- SHA executado `da069794be92fd3e6985d8a93cfcaa15885100a6`. Referência `b9b756cc796db497fd0efd54dca9716a12ae1517`.
- O simulador compilou as duas fontes e a suíte passou com 159 testes. Os 28 replays produziram JSON idêntico na repetição. Nas quatro combinações de horário e custo, os preenchimentos da v5.9 desligada coincidiram com os da v5.8.
- Os sintéticos cobrem compras e vendas, quantidades crescentes, stop fixo, alvo na grade, stop com a quantidade ampliada na barra do reforço, rejeição em gap ou recuperação na abertura, cancelamento na lacuna, incremento truncado, trava diária e equivalência com a opção desligada. [Testes](../../../../tests/test_wdo_preco_medio.py)
- Para conferir no Profit, importe a v5.9 no Editor de Estratégias, selecione Backtest OHLC, **WDOZ26 de 1 min**, pregão 30/11/2026, quantidade inicial 1, quantidade máxima 5, Executar nos Limites ativo e os parâmetros de custo e lógica da matriz. Exporte console, operações, configuração e histórico de ordens se disponível. A aceitação de ordens, as quantidades de proteção e o comportamento stop-limit devem ser conferidos no Profit com essa configuração.
- O CSV original fica no Windows. A publicação contém agregados, parâmetros, manifesto, hashes e fonte NTSL. [Fontes para revisão](fontes_gemini.txt) · [Hashes](SHA256SUMS.txt)

```powershell
$protocolo = "docs/colaboracao/evidencias/WDOZ26_preco_medio_20261130_v1/protocolo.json"
py -3.11 -m tools.wdo_preco_medio --wdo $csvWdo --protocolo $protocolo --saida $resultado
py -3.11 -m pytest -q
```
