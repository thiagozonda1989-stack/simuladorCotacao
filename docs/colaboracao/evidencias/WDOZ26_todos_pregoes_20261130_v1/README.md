# Rodada 25 · perfis do WDOZ26 em todas as datas disponíveis

Os nove perfis foram aplicados às **58 datas disponíveis**, de 01/09 a 30/11/2026. O perfil conservador #53 fez **16 operações e R$ 668,80 líquidos** no custo principal. O dia 30/11, único completo, respondeu por 13 operações e R$ 695,40. Nos outros dias, o mesmo perfil fez três operações e perdeu R$ 26,60. [Resultados por pregão](por_pregao.csv)

## Cobertura e método

A única fonte WDOZ26 local tem 10.000 barras de um minuto e SHA-256 `bdf3cfb19500a2cdf4ff060c2894153a2a3ba57fd6b823e4cbd42316bab3648d`. Há 57 sessões parciais, 17.140 minutos ausentes entre a primeira e a última barra de cada dia e uma sessão completa com 570 barras. A exportação não distingue um minuto sem negócio de um minuto ausente da captura. OHLC, preços na grade, contagens e VWAP foram revalidados. O original permanece no Windows. [Cobertura diária](cobertura.csv) · [Origem e limitações](../WDOZ26_teste_exploratorio_20261130_v1/README.md)

Os nove perfis congelados foram reproduzidos em ordem cronológica sobre as 10.000 barras existentes, sem preencher lacunas com dados artificiais. As regras da rodada 24 preservam histórico na troca de sessão e reiniciam janelas após lacunas intradiárias. Mantivemos o stop-limit, a agressão exportada e a VWAP diária reconstruída. São 18 replays, um por perfil e por custo, com R$ 1,10 por contrato e lado e 1 tick no principal, R$ 2,00 e 2 ticks no estresse. Os parâmetros permanecem congelados. Os dois cenários usam tick de 0,5 ponto e R$ 5 por tick e contrato. [Parâmetros e regras](resultado.json)

Aproximadamente 99% das barras que atendem simultaneamente o corte de hora e densidade estão em 30/11. O teste encontrou 414 barras com `Trades > 400` no horário de entrada dessa data. Nas 57 datas parciais, só seis barras atenderam a ambos os filtros. A cobertura com esses filtros é uma condição necessária para entrada, que ainda depende do sinal da estratégia. As datas que geraram negócios nos perfis foram 24, 26, 27 e 30/11. Em 25/11 o replay respeitou o filtro e encerrou sem operação. [Cobertura por dia](cobertura.csv)

A média diária inclui as 58 datas, inclusive as 54 sem operação. O drawdown é calculado sobre o líquido realizado na sequência de operações encerradas. Não houve posição nem ordem pendente no cruzamento de lacunas nestes replays e não houve zeragem pelo fim da captura. O perfil de frequência teve uma ambiguidade OHLC no cenário principal e uma no estresse, ambas em 30/11. [Resultados por escopo](resumo.csv)

## Resultado nas 58 datas

| Perfil | Operações no principal | Acertos | Líquido principal | Drawdown principal | Líquido no estresse |
|---|---:|---:|---:|---:|---:|
| Referência, teto R$ 1.900 | 12 | 9/12 | R$ 1.246,00 | R$ 488,80 | R$ 1.125,00 |
| Controle fixo 1 contrato | 12 | 8/12 | R$ 883,60 | R$ 239,40 | R$ 676,00 |
| Só teto R$ 500 | 12 | 8/12 | R$ 883,60 | R$ 239,40 | R$ 676,00 |
| Só teto R$ 750 | 12 | 9/12 | R$ 1.202,60 | R$ 374,40 | R$ 1.107,00 |
| Só teto R$ 1.000 | 12 | 9/12 | R$ 1.278,20 | R$ 456,60 | R$ 1.263,00 |
| Equilíbrio #125 | 12 | 7/12 | R$ 848,20 | R$ 481,00 | R$ 739,00 |
| Frequência #5 | 21 | 14/21 | −R$ 27,20 | R$ 368,20 | −R$ 174,00 |
| Menor drawdown da manhã #93 | 14 | 11/14 | R$ 658,80 | R$ 481,00 | R$ 561,00 |
| Conservador #53 | 16 | 9/16 | R$ 668,80 | R$ 351,00 | R$ 501,00 |

O controle de R$ 1.000 teve o maior líquido nos dois custos. Nas 58 datas, fez R$ 22,04 por data no principal e R$ 21,78 sob estresse, com quatro datas operadas. Em relação ao teto de R$ 1.900, ganhou R$ 32,20 a mais com drawdown R$ 32,20 menor no cenário principal. A mudança foi no teto projetado, com a trava diária original de R$ 2.000. O pico de posição foi de três contratos no conjunto. Nenhum perfil atingiu R$ 3 mil líquidos em nenhuma das datas. [Comparação completa](resumo.csv)

## Perfil conservador #53 por data operada

| Data | Cobertura | Operações | Líquido principal | Líquido no estresse |
|---|---|---:|---:|---:|
| 24/11 | Parcial | 1 | −R$ 47,20 | −R$ 59,00 |
| 26/11 | Parcial | 1 | R$ 147,80 | R$ 146,00 |
| 27/11 | Parcial | 1 | −R$ 127,20 | −R$ 134,00 |
| 30/11 | Completa | 13 | R$ 695,40 | R$ 548,00 |
| 57 datas parciais | Agregado | 3 | −R$ 26,60 | −R$ 47,00 |
| Todas as 58 datas | Agregado | 16 | R$ 668,80 | R$ 501,00 |

O #53 teve 56,25% de acerto e R$ 11,53 por data disponível no cenário principal. O teste ampliou o recorte e preservou a amostra incompleta como diagnóstico. Os demais pregões completos necessários para avaliar estabilidade ainda não estão disponíveis na fonte local.

## Reproduzir

- SHA executado `60155b5a53587a06f514b92aa50503083f529dab`. Referência `21b823e3595001542025fa356c6f8a45b3f9eb6e`.
- Os 16 controles de 30/11 coincidiram com a rodada 24 em líquido, acertos, operações, drawdown, lote máximo e reforços. Os resultados dos dois custos do #53 também foram conferidos.
- Os 18 replays foram reproduzidos byte a byte. A suíte passou com 159 testes. [Hashes](SHA256SUMS.txt)

```powershell
$protocolo = "docs/colaboracao/evidencias/WDOZ26_todos_pregoes_20261130_v1/protocolo.json"
py -3.11 -m tools.wdo_todos_pregoes --wdo $csvWdo --protocolo $protocolo --saida $resultado
py -3.11 -m pytest -q
```
