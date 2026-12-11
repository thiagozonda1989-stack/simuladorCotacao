# Rodada 21 · teste exploratório no WDOZ26

**O WDO oscilou menos em percentual nos três pregões pareados. Em reais por contrato, o movimento mediano foi maior.** No replay de 30/11, manter as distâncias em pontos do WIN deu prejuízo nos dois perfis. Preservar a quantidade de ticks produziu o melhor líquido observado de cada perfil no cenário principal, em uma única sessão. [Matriz completa](replays.csv) · [Configuração e resultados em JSON](resultado.json)

## Dados e cobertura

A exportação WDOZ26 de 1 minuto contém **10.000 barras em 58 pregões**, de 01/09 a 30/11/2026, 650.816 bytes. SHA-256 `bdf3cfb19500a2cdf4ff060c2894153a2a3ba57fd6b823e4cbd42316bab3648d`. O CSV tem horário, OHLC, Trades, Quantity, Volume financeiro, agressão e VWAP diária. O contrato é identificado no nome da fonte. A tabela de candles não tem coluna de ticker nem eventos de livro. As linhas estão em ordem decrescente e não houve duplicatas, dados ausentes, OHLC inconsistente ou preços fora da grade de 0,5 ponto. O controle de VWAP por volume e quantidade concordou, dentro de 0,01 ponto, em todas as 10.000 barras.

Houve **17.140 minutos ausentes entre as primeiras e últimas barras de cada dia**. A densidade variou de poucas negociações em setembro para 977.270 negócios e 3.583.501 contratos em 30/11. O CSV não permite distinguir, nos minutos ausentes, falta de negociação de ausência na captura. Só 30/11 cobre os 570 minutos de 09:00 a 18:29. O teste principal usa as últimas 86 barras consecutivas de 27/11 (17:04–18:29) como aquecimento, sem contar operações desse histórico. [Inventário por pregão](cobertura.csv) · [Protocolo pré-replay](PROTOCOLO.md)

## Replay principal de 30/11

Foram **114 execuções**: 88 na sessão completa (dois perfis × 11 variantes × quatro cenários de fricção), 22 sem histórico anterior e quatro no diagnóstico de 25–27/11. Os dois perfis usaram **2 contratos**, OHLC de **1 minuto**, tick de **0,5 ponto** e **R$ 10 por ponto e contrato**. Na tabela, custo de **R$ 1,10 por contrato e lado** e slippage de **1 tick**. O motor e os NTSLs foram preservados. [Especificação WDO na B3](https://www.b3.com.br/en_us/products-and-services/trading/exchange-rates/mini-u-s-dollar-futures.htm) · [Parâmetros de todas as variantes](resultado.json)

| Perfil | Conversão | Alvo / stop / folga em pontos WDO | Operações | Acertos | Líquido | Drawdown | Fator de lucro |
|---|---|---:|---:|---:|---:|---:|---:|
| v5.8 original | Mesmos pontos | 400 / 350 / 50 | 3 | 0/3 | −R$ 603,20 | R$ 603,20 | 0,00 |
| v5.8 original | Mesmos ticks | 40 / 35 / 5 | 5 | 2/5 | +R$ 1.128,00 | R$ 388,80 | 3,44 |
| v5.8 original | Mesmo valor monetário | 8 / 7 / 1 | 10 | 5/10 | +R$ 136,00 | R$ 333,20 | 1,21 |
| Scalper v1.1 otimizada | Mesmos pontos | 100 / 150 / 10 | 7 | 3/7 | −R$ 20,80 | R$ 243,20 | 0,93 |
| Scalper v1.1 otimizada | Mesmos ticks | 10 / 15 / 1 | 7 | 3/7 | +R$ 69,20 | R$ 243,20 | 1,24 |
| Scalper v1.1 otimizada | Mesmo valor monetário | 2 / 3 / 0,5 | 7 | 4/7 | −R$ 60,80 | R$ 148,80 | 0,73 |

No cenário principal, **8 das 11** variantes da v5.8 ficaram positivas. A melhor teve 40% de acerto, 5 pontos percentuais abaixo da referência de 45%, e ficou R$ 1.872 abaixo da referência de R$ 3 mil por pregão. A v5.8 monetária passou de +R$ 136,00 no cenário principal a −R$ 80,00 no estresse de dois ticks e R$ 2 por lado. Sem aquecimento anterior, a mesma variante marcou +R$ 446,00 com 6/10 acertos. A diferença de R$ 310 mostra a sensibilidade ao histórico nesse dia.

A Scalper ficou positiva em **1 das 11** variantes no cenário principal e em **0 das 11** no estresse. Sua melhor teve 42,9% de acerto, 2,1 pontos percentuais abaixo de 45%, e ficou R$ 2.930,80 abaixo da referência diária. A versão monetária teve 57,1% de acerto e prejuízo. Os cenários de grade mais estreita da Scalper tiveram barras ambíguas, identificadas na matriz. As seis conversões da tabela tiveram zero ambiguidade no principal.

No diagnóstico esparso de 25 a 27/11, a v5.8 monetária somou **−R$ 299,20 em 18 operações** e a Scalper monetária **+R$ 35,60 em uma operação**. As lacunas reiniciam janelas e podem afetar o estado e o contador diário da v5.8. Esses valores documentam a sensibilidade e ficam fora da avaliação de desempenho da sessão completa. [Diagnóstico anterior de lacunas](../WINZ26_protocolo_rodada20_v1/diagnostico_lacunas.json)

## Comparação de estabilidade com o WIN

Foram **1.644 retornos de um minuto pareados** em 25–27/11, com minutos consecutivos em ambos os ativos. A mediana absoluta e a volatilidade realizada em pontos-base foram menores no WDO nos três dias. A mediana em reais por contrato foi **R$ 15 no WDO**, ante **R$ 10, R$ 10 e R$ 13 no WIN**. A comparação cobre as três sessões compartilhadas. A base WIN termina em 27/11, por isso 30/11 não entra no pareamento. [Volatilidade pareada](estabilidade.csv)

## Reprodução e revisão

- **SHA executado** `d67991fe40ef6d5dd66e9348ad084a755547b772`.
- **Motor** `db9ace693c9396d87198e0973d9708ddeb7668d4`. **Compilador** `e3f474453e4186c9df83392af9f6fd7284a3e234`.
- A suíte local passou com **149 testes**. A matriz inteira foi reproduzida byte a byte no mesmo SHA, em aproximadamente sete segundos por execução da grade no Windows.
- Claude pode revisar a grade de preços, as regras OHLC e o efeito do histórico. Gemini pode conferir cobertura, a definição de estabilidade, fricção e o limite de uma sessão completa. [Fontes para revisão](fontes_gemini.txt)

```powershell
py -3.11 -m tools.estudo_exploratorio_wdo --wdo $csvWdo --win $csvWin --protocolo $protocolo --saida $resultado
py -3.11 -m pytest -q
```

A grade cobre os parâmetros e cenários declarados. Os resultados são exploratórios. Outros recortes, uma execução nativa no Profit e uma validação formal do WDO seguem separados. A amostra formal do WIN segue intacta. Estão publicados somente os agregados gerados pelo simulador e o manifesto. A captura original fica no Windows devido à restrição de redistribuição do Market Data no termo da Nelogica. [Cláusula 6.3(iv) do termo](https://www.nelogica.com.br/termo-responsabilidade-usuario) · [Hashes dos artefatos](SHA256SUMS.txt)
