# Validação do mini-dólar WDO
Atualizado em 11/12/2026.

WDO passa a ser prioridade de coleta e validação. A hipótese de maior estabilidade será medida por volatilidade em reais por contrato, drawdown, concentração de resultados e sensibilidade a custos. WIN fica com a validação final pendente até completar a própria reserva.

## Coleta no Windows

1. Salve em `C:\Users\thiag\Documents\ProfitRTD\WDO\controle` o backtest do WDOZ26 de 30/11/2026. Use OHLC de 1 minuto, v5.9 da rodada 23, `p_Exec_Tick=0`, `p_Media_Ativa=0`, lote inicial e quantidade máxima de 1, e a configuração efetiva do controle em `resultado.json`. Registre o estado de Executar nos Limites, custo, slippage, versão do Profit e período efetivo. Exporte operações, console e histórico de ordens, quando disponível. Inclua as barras prévias para reconstruir o aquecimento.
2. Salve em `C:\Users\thiag\Documents\ProfitRTD\WDO\reserva` 20 sessões elegíveis ainda não examinadas na pesquisa, com dados da sessão inteira, inclusive aquecimento. Use OHLC de 1 minuto com data e hora de abertura em America/Sao_Paulo, ativo e vencimento efetivos, abertura, máxima, mínima, fechamento, Trades, Quantity, volume financeiro, saldo de agressão nativo e VWAP diária de referência. Quando possível, capture negócios e bid/ask para medir microestrutura em uma rodada separada.
3. Identifique o contrato de cada sessão. Registre rolagens e lacunas. Sem preenchimento artificial de barras. Separe os arquivos por data e vencimento. Preserve os originais no Windows e envie ao GitHub manifesto permitido, hashes, parâmetros, código, comandos e resultados agregados.

## Protocolo

- Reproduza primeiro o controle conhecido de 30/11 e compare sinal, solicitação, preenchimento, quantidade, preço e posição. Identifique a primeira divergência e a evidência necessária. A referência do simulador para o controle de 1 contrato é R$ 635,20 líquidos, 6/9 acertos e R$ 239,40 de drawdown. Esses números vêm de um pregão conhecido.
- Congele fonte, commits do motor e estratégia, parâmetros, comandos, datas elegíveis, critério de completude, aquecimento, rolagens, contagem mínima de operações e critérios de avaliação antes de ver resultados da reserva. Use v5.9 controle de um contrato sem reforço. Mantenha #240 e #263 como diagnósticos retrospectivos.
- Registre o cenário principal com 1 tick e R$ 1,10 por contrato e lado, e o estresse com 2 ticks e R$ 2,00 por contrato e lado. Verifique a aplicação efetiva das fricções por tipo de ordem e concilie custos externos se a exportação do Profit não os refletir.
- Relate por pregão e agregado o líquido, drawdown, frequência, duração, acerto por lado, perdas em falsos positivos se houver rótulos independentes, efeito do estresse, sessões sem operação e concentração. Para comparar estabilidade com WIN, use sessões e horários comparáveis e quantifique volatilidade em reais por contrato. Compare também a estratégia em cada ativo com seus custos e perfil próprios.
- Use 80 operações fechadas como mínimo inicial de leitura da amostra, sujeito a revisão antes do congelamento. Abaixo desse piso, sinalize evidência insuficiente. Vinte pregões são uma meta de coleta. A aprovação depende da evidência e da paridade nativa. Registre a rodada no painel com data e links após execução. As notas atuais permanecem até haver evidência nova.

## Referências

- [Rodada 23 e controle v5.9](https://github.com/thiagozonda1989-stack/simuladorCotacao/blob/7c4f5c13a1c9eaa43cade003ea967abb0974d4af/docs/colaboracao/evidencias/WDOZ26_preco_medio_20261130_v1/README.md)
- [Rodada 26 e grade WDO](https://github.com/thiagozonda1989-stack/simuladorCotacao/blob/2b6d3ead7e9502d121a6abcfbfb1ed5e947cc91c/docs/colaboracao/evidencias/WDOZ26_modelo_proprio_grade_20261130_v1/README.md)
- [PR #2](https://github.com/thiagozonda1989-stack/simuladorCotacao/pull/2)

## Responsáveis pela rodada

- **Codex local.** Inventariar a coleta, reproduzir o controle, confrontar o backtest nativo, congelar a reserva e executar a rodada após revisão. Publicar os derivados e atualizar o painel.
- **Claude.** Auditar NTSL, quantidade, proteções, prioridade de ordens e a primeira divergência Profit × simulador. Revisar as evidências após a execução.
- **Gemini.** Auditar o manifesto, a elegibilidade, as lacunas, a rolagem e o congelamento. Revisar a estabilidade e a concentração após a execução.
- **ChatGPT.** Consolidar os pareceres por SHA, decidir a próxima etapa e incorporar o resultado ao planejamento.
