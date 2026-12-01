# Rodada 22 · ajuste genético no WDOZ26

Os dois candidatos aumentaram o líquido no replay da sessão completa de 30/11/2026 e pioraram no recorte cronológico da tarde. A v5.8 candidata atingiu 66,7% de acerto na sessão completa, com drawdown maior e pior resultado sob fricção mais alta. A Scalper candidata ficou em 26,7% de acerto, com 11 saídas por stop-limit em 15 operações. Os resultados sustentam manter as duas candidatas em pesquisa. [Matriz de replays](replays.csv)

## Cobertura e execução

O SHA-256 da fonte permaneceu `bdf3cfb19500a2cdf4ff060c2894153a2a3ba57fd6b823e4cbd42316bab3648d`. A auditoria confirmou 10.000 barras válidas em 58 datas, com 17.140 minutos ausentes entre a primeira e a última barra de cada data. Apenas 30/11 contém os 570 minutos das 09:00 às 18:29. O aquecimento usa as 86 barras consecutivas de 27/11 das 17:04 às 18:29. A fonte tem OHLC, Trades, Quantity, volume financeiro, saldo de agressão e VWAP diária. O replay injeta a agressão nativa exportada e reconstrói a VWAP com volume financeiro e quantidade; a rodada 21 conferiu essa reconstrução com a série diária exportada. Não há negócios individuais, livro ou sequência intrabar. Os insumos privados permaneceram no Windows. [Cobertura da rodada 21](../WDOZ26_teste_exploratorio_20261130_v1/cobertura.csv) · [Manifesto](congelado.json)

- OHLC de 1 minuto, relógio de São Paulo, tick de 0,5 ponto e R$ 5 por tick e contrato. O cenário principal usa R$ 1,10 por contrato e lado e 1 tick de slippage. O estresse usa R$ 2,00 por contrato e lado e 2 ticks.
- Ajuste com 1 contrato até 13:29, última solicitação de entrada até 13:24, zeragem horária configurada a partir de 13:27. Comparação iniciada às 13:30, com indicadores aquecidos pelas barras anteriores e sem negociar durante o aquecimento. O custo mais alto é reexecutado com ordens próprias. O início, fim de entradas e zeragem originais são usados no replay da sessão completa.
- A sessão completa já havia sido analisada na rodada 21. A janela da tarde ficou fora desta busca e serve para diagnóstico temporal. Os dias 25–27/11 entram apenas como diagnóstico de liquidez e lacunas, com reinício de histórico e a mesma lógica OHLC. Nenhuma janela foi classificada como validação inédita.
- O motor preserva a semântica do stop-limit e a validade de ordens. A v5.8 usa `p_Exec_Tick=0`. Os dois NTSLs e as flags da rodada 21 foram preservados. Os parâmetros de risco dependentes de lote permanecem os da estratégia. Na Scalper, a trava nominal por perda diária de R$ 300 explica por que o resultado de dois contratos pode diferir do dobro das operações de um contrato. [Todas as regras e resultados](comparacao.json)

## Busca e congelamento

O recorte de ajuste tem 270 barras. A amplitude mediana das barras é de 4,5 pontos (9 ticks) e o percentil 90 é de 8 pontos (16 ticks). As grades incluem distâncias de alvo, stop e folga alinhadas a 0,5 ponto, janelas de ATR ou fluxo, filtros de atividade e parâmetros de espera ou duração já existentes no NTSL. A v5.8 conserva seu stop inicial de 35 pontos no candidato escolhido; a Scalper testa stop curto e duração maior. [Grades, sementes e critérios](protocolo.json) · [Parâmetros completos e congelamento](congelado.json)

O AG existente maximiza líquido menos drawdown no custo principal, com mínimo de cinco saídas e drawdown máximo de R$ 250 por candidato de um contrato. Rodou com sementes 22017 e 22043, população 32, seis gerações, mutação de 0,28 e quatro processos. Avaliou 368 combinações somadas nas duas sementes da v5.8 (367 únicas) e 370 na Scalper (368 únicas). As quatro buscas levaram de 3,20 a 4,28 s cada. [Evolução por semente](evolucao_ag.csv)

A segunda seleção reexecutou os seis melhores de cada semente, vizinhos de um parâmetro dos líderes e o baseline. Foram 84 replays de robustez na v5.8 e 78 na Scalper. Em ambos os cenários de custo, a seleção exigiu líquido positivo, cinco operações ou mais, 45% de acerto e drawdown de até R$ 250. Entre os aprovados, venceu o maior líquido no pior dos dois custos, descontada a média dos drawdowns. O candidato da v5.8 veio da semente 22043. O da Scalper veio da vizinhança. O JSON registra os vetores completos e os candidatos desfavoráveis daquela seleção. [Congelamento e seleção](congelado.json)

| Perfil, 1 contrato no ajuste | Baseline, líquido e acertos | Candidato, líquido e acertos | Candidato sob estresse |
|---|---:|---:|---:|
| v5.8 | R$ 758,40 · 2/3 | R$ 874,60 · 6/7 | R$ 706,00 · 5/6 |
| Scalper v1.1 | −R$ 121,60 · 0/3 | R$ 492,40 · 4/8 | R$ 423,00 · 4/8 |

## Comparação com dois contratos

Custo principal. O baseline mantém a quantidade de ticks da configuração WIN da rodada 21. Os controles que mantêm o valor monetário também foram reexecutados e constam da matriz.

| Perfil · recorte | Baseline | Candidato | Δ líquido | Acertos do candidato | Drawdown candidato |
|---|---:|---:|---:|---:|---:|
| v5.8 · sessão completa | R$ 1.128,00 | R$ 1.270,40 | +R$ 142,40 | 6/9 · 66,7% | R$ 478,80 |
| v5.8 · tarde | −R$ 388,80 | −R$ 478,80 | −R$ 90,00 | 0/2 | R$ 478,80 |
| Scalper v1.1 · sessão completa | R$ 69,20 | R$ 464,00 | +R$ 394,80 | 4/15 · 26,7% | R$ 520,80 |
| Scalper v1.1 · tarde | R$ 312,40 | −R$ 372,00 | −R$ 684,40 | 0/5 | R$ 372,00 |

Na sessão completa, o drawdown subiu R$ 90,00 na v5.8 e R$ 277,60 na Scalper. Sob estresse, a v5.8 candidata caiu a R$ 886,00, ante R$ 1.050,00 do baseline. A Scalper candidata fez R$ 230,00, ante −R$ 314,00 do baseline. Na tarde, o custo maior manteve as duas candidatas no negativo. Os candidatos tiveram fator de lucro de 3,52 e 1,55 no custo principal e duração mediana de 24 e 3 minutos, respectivamente. A v5.8 ficou R$ 1.729,60 abaixo de R$ 3 mil no dia, 21,7 p.p. acima de 45% de acerto. A Scalper ficou R$ 2.536,00 e 18,3 p.p. abaixo das referências. Nenhum perfil atingiu a meta de líquido.

Em 25–27/11, a v5.8 candidata teve duas operações, uma em 26/11 e outra em 27/11, e R$ 591,20 líquidos no total. A Scalper candidata não sinalizou nenhuma operação elegível. A baixa densidade de negócios e as lacunas limitam a comparação com 30/11. No recorte completo são necessárias novas sessões WDO com o mesmo esquema de captura para verificar estabilidade. A referência formal do projeto exige 20 pregões completos inéditos e pelo menos 80 operações por perfil.

## Reprodução

- SHA executado `4d7f3b335e857f2680b665112f84021974c8251b`. Referência da rodada 21 `726fdf9fc3e281b1405149d7c19ada354d6b0b76`.
- Motor `db9ace693c9396d87198e0973d9708ddeb7668d4`. Compilador `e3f474453e4186c9df83392af9f6fd7284a3e234`.
- Rodaram 149 testes. Os oito controles da sessão completa com dois contratos coincidiram em todos os campos em comum com a rodada 21. Os 72 replays após o congelamento foram repetidos com JSON idêntico byte a byte. [Hashes dos artefatos](SHA256SUMS.txt)
- Claude pode revisar a ativação das saídas, a trava diária, o cálculo da métrica na busca e o custo estressado. Gemini pode avaliar o impacto da janela única e do viés pela escolha de parâmetros. [Fontes para revisão](fontes_gemini.txt)

```powershell
$protocolo = "docs/colaboracao/evidencias/WDOZ26_ag_20261130_v1/protocolo.json"
py -3.11 -m tools.rodada22_wdo_ag ajustar --wdo $csvWdo --protocolo $protocolo --saida $congelado --work $work
py -3.11 -m tools.rodada22_wdo_ag comparar --wdo $csvWdo --protocolo $protocolo --saida $comparacao --congelado $congelado --work $work
py -3.11 -m pytest -q
```
