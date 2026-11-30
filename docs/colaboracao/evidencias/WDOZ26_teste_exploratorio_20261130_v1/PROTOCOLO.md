# WDOZ26 · protocolo do teste exploratório

Pesquisa separada da validação formal do WINZ26. Os perfis avaliados são a **v5.8 original** e a **Scalper v1.1 otimizada**, que foram congelados na rodada 20 para WIN. O teste isola como essas duas estratégias se comportam no WDO. Arquiteturas para outros intervalos, outros perfis e a validação nativa no Profit ficam fora deste recorte. [Parâmetros congelados na origem](../WINZ26_decisao_elegibilidade_rodada20_v2/protocolo.json) · [Configuração deste estudo](protocolo.json)

A sessão de **30/11/2026** é o único pregão completo da exportação. As últimas 86 barras consecutivas de **27/11** são exclusivamente histórico. A série de 30/11 sem histórico anterior e os pregões incompletos de **25 a 27/11** são controles de sensibilidade à cobertura. Nenhuma barra sintética é inserida. O replay usa fechamento para avaliação, elegibilidade na barra seguinte e as regras OHLC da rodada 20. VWAP usa o preço médio implícito por barra, calculado com volume financeiro e contratos. Trades, Quantity, Volume e saldo de agressão vêm da exportação. O saldo de agressão nativo é injetado.

| Transferência | Distâncias de alvo, stop e folga |
|---|---|
| Mesmos pontos | Fator 1 |
| Mesma quantidade de ticks | Fator 0,1 |
| Mesmo valor monetário por contrato | Fator 0,02 |
| Grade local | Fatores 0,5, 1 e 2 em alvo e stop da conversão monetária bruta, em todas as combinações. Folga monetária fixa |

Os níveis ficam na grade do WDO por arredondamento ao tick mais próximo, com meio tick para cima e mínimo de um tick positivo. Tuplas com distâncias iguais são executadas apenas uma vez na grade. Os demais parâmetros são os congelados, inclusive filtros de Trades. O WDO tem tick de **0,5 ponto** e **R$ 10 por ponto e contrato**. O WIN usa 5 pontos e R$ 0,20 por ponto e contrato. Ambos os perfis são simulados com dois contratos. [Especificação WDO da B3](https://www.b3.com.br/en_us/products-and-services/trading/exchange-rates/mini-u-s-dollar-futures.htm) · [Especificação WIN da B3](https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/mercado-de-acoes/futuro-de-ibovespa.htm)

São quatro cenários de fricção no recorte principal, definidos como **custo em reais por contrato e lado / slippage em ticks**: 0/0, 0,50/1, 1,10/1 e 2,00/2. O principal (1,10/1) é um cenário, sem pretensão de reproduzir a cobrança de uma conta. A comparação de estabilidade usa apenas retornos de fechamento a fechamento em minutos consecutivos presentes nos dois ativos em 25–27/11. Publica mediana absoluta e volatilidade realizada em pontos-base, além de movimentos medianos em tick e em reais por contrato.

A grade é exaustiva dentro da lista de combinações e a sessão observada é exploratória. Nenhum parâmetro será selecionado como aprovado com base nessa sessão. A exportação bruta do Profit permanece no Windows. Os CSVs públicos são agregados produzidos localmente de cobertura e métricas de simulação. [Termo de uso da Nelogica, cláusula 6.3(iv)](https://www.nelogica.com.br/termo-responsabilidade-usuario)
