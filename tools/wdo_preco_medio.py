"""Compara lote fixo e preco medio no backtest WDO congelado da rodada 22."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from estrategia import Engine, source_text
from ntsl import compile_ntsl
from tools.estudo_exploratorio_wdo import input_frame
from tools.inventario_rodada19 import save
from tools.rodada19 import digest, read_json, totals
from tools.rodada22_wdo_ag import head, load_source, verified_session, with_window


PROFILE = "v58_original"


def aggregate(engine, frame, day, *, on_operation=None):
    opened = []
    campaigns = []
    exits = Counter()
    moves = []
    peaks = Counter()
    for fill in engine.fills:
        if day is not None and fill["pregao"] != day:
            raise ValueError("Houve ordem durante o aquecimento.")
        if fill["acao"] in {"long", "short"}:
            opened.append(fill)
            continue
        if not opened or fill["posicao"] != 0 or sum(e["quantidade"] for e in opened) != fill["quantidade"]:
            raise ValueError("Zeragem integral ou quantidade inesperada.")
        start = opened[0]
        if start["pregao"] != fill["pregao"]:
            raise ValueError("Operacao atravessou o pregao.")
        seconds = (frame["timestamp"].iat[fill["barra"]-1]
                   - frame["timestamp"].iat[start["barra"]-1]).total_seconds()
        net = sum(e["liquido_reais"] for e in opened) + fill["liquido_reais"]
        quantity = fill["quantidade"]
        average = sum(e["preco"] * e["quantidade"] for e in opened) / quantity
        if len(opened) > 1:
            direction = 1 if start["acao"] == "long" else -1
            moves.append(direction * (start["preco"] - average))
        campaign = dict(centavos=round(net * 100), segundos=seconds)
        campaigns.append(campaign)
        if on_operation is not None:
            on_operation(fill["pregao"], campaign | {
                "quantidade": quantity, "reforcos": len(opened) - 1,
                "zeragem_fim": fill["ordem"] == "fim_pregao",
            })
        peaks[quantity] += 1
        exits[fill["tipo"]] += 1
        opened.clear()
    if opened:
        raise ValueError("Posicao residual.")
    result = totals(campaigns)
    result.update(
        pior_operacao=min((t["centavos"] for t in campaigns), default=0) / 100,
        max_contratos=max(peaks, default=0), posicoes_por_lote_maximo=dict(sorted(peaks.items())),
        reforcos=sum(fill["acao"] in {"long", "short"} for fill in engine.fills) - len(campaigns),
        operacoes_com_reforco=len(moves), melhora_media_pontos=round(sum(moves) / len(moves), 6) if moves else None,
        reforcos_rejeitados=sum(e["evento"] == "reforco_rejeitado_abertura" for e in engine.order_events),
        saidas=dict(exits), ambiguidades_ohlc=engine.ambiguities,
        lacunas_expostas=engine.gaps_with_exposure,
        custos=round(engine.costs, 2), lucro_bruto=round(engine.realized * engine.point_value, 2),
    )
    return result


def run(source, protocol):
    prior = Path(protocol["rodada22"])
    r22 = read_json(prior / "protocolo.json")
    frozen = read_json(prior / "congelado.json")
    reference = read_json(prior / "comparacao.json")
    if digest(prior / "congelado.json") != protocol["congelamento_sha256"]:
        raise ValueError("Perfil de referencia alterado.")
    base = read_json(Path(r22["rodada21"]) / "protocolo.json")
    raw, metadata = load_source(source, base)
    if metadata != frozen["fonte"]:
        raise ValueError("Fonte diverge do congelamento anterior.")
    candles, day = verified_session(raw, base)
    settings = frozen["perfis"][PROFILE]["candidato"]["parametros"]
    programs = {}
    for name, path in protocol["estrategias"].items():
        src = Path(path)
        if name == "v58" and reference["fontes_ntsl"][PROFILE]["sha256"] != digest(src):
            raise ValueError("Fonte v5.8 alterada.")
        programs[name] = (compile_ntsl(source_text(src)), digest(src))
    rows = []
    with TemporaryDirectory(prefix="wdo-preco-medio-") as dir_name:
        frame = input_frame(candles, base["reais_por_ponto_contrato"], base["fuso"],
                            base["segundos"], Path(dir_name) / "barras.csv")
        for scope in protocol["recortes"]:
            params = settings if scope == "sessao_completa" else with_window(
                PROFILE, settings, r22["janelas"]["comparacao_tarde"])
            for cost in protocol["custos"]:
                rules = frozen["regras"] | base["custos"][cost] | {"rastrear_ordens": True}
                engines = {}
                for mode, scenario in protocol["cenarios"].items():
                    overrides = params | scenario["inputs"]
                    if overrides.get("p_media_ativa"):
                        overrides["p_custo_lado"] = rules["custo_por_contrato_lado"]
                    active_rules = rules | scenario.get("flags", {})
                    program = programs[scenario["estrategia"]][0]
                    engine = Engine(program, frame, base["tick_pontos"], overrides, base["segundos"],
                                    base["reais_por_ponto_contrato"], regras=active_rules)
                    engine.run(record_trace=False)
                    engines[mode] = engine
                    rows.append(dict(recorte=scope, custo=cost, perfil=mode, parametros=overrides,
                                     regras=active_rules, **aggregate(engine, frame, day)))
                if engines["v58_fixo_5"].fills != engines["v59_desativada_5"].fills:
                    raise AssertionError("A v5.9 desativada divergiu da referencia.")
    return dict(sha_executado=head(), data=day, fonte_sha256=metadata["sha256"],
                fontes_ntsl={code: {"caminho": protocol["estrategias"][code], "sha256": sha}
                             for code, (_, sha) in programs.items()},
                resultados=rows)


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("wdo", "protocolo", "saida"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error("Use um destino novo.")
    save(args.saida, run(args.wdo, read_json(args.protocolo)))


if __name__ == "__main__":
    main()
