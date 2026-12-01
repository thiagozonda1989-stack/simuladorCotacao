"""Aplica os perfis WDO congelados a todas as datas observadas na fonte."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from estrategia import Engine, source_text
from ntsl import compile_ntsl
from tools.estudo_exploratorio_wdo import input_frame
from tools.inventario_rodada19 import save
from tools.rodada19 import digest, read_json, totals
from tools.rodada22_wdo_ag import head, load_source
from tools.wdo_busca_conservadora import COSTS
from tools.wdo_preco_medio import aggregate


class DailyAmbiguityEngine(Engine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ambiguities_by_day = Counter()

    def process_orders(self, *args, **kwargs):
        previous = self.ambiguities
        super().process_orders(*args, **kwargs)
        self.ambiguities_by_day[self.days[self.row]] += self.ambiguities - previous


def summarize(days, operations, metrics, target):
    campaigns = [trade for day in days for trade in operations[day]]
    result = totals(campaigns)
    day_net = [metrics[day]["liquido"] for day in days]
    count = result["operacoes"]
    return result | dict(
        dias=len(days), dias_com_operacao=sum(bool(operations[day]) for day in days),
        dias_positivos=sum(n > 0 for n in day_net),
        dias_negativos=sum(n < 0 for n in day_net),
        dias_com_meta=sum(n >= target for n in day_net),
        liquido_medio_dia=round(result["liquido"] / len(days), 2) if days else None,
        operacoes_por_dia=round(count / len(days), 6) if days else None,
        acerto=round(result["acertos"] / count, 6) if count else None,
        pior_dia=min(day_net, default=0), melhor_dia=max(day_net, default=0),
        pior_operacao=min((t["centavos"] for t in campaigns), default=0) / 100,
        max_contratos=max((t["quantidade"] for t in campaigns), default=0),
        reforcos=sum(t["reforcos"] for t in campaigns),
        ambiguidades_ohlc=sum(metrics[day]["ambiguidades_ohlc"] for day in days),
        zeragens_no_fim_da_captura=sum(t["zeragem_fim"] for t in campaigns),
    )


def replay(program, frame, asset, settings, rules, days, *, series_data=None):
    engine = DailyAmbiguityEngine(program, frame, asset["tick_pontos"], settings, asset["segundos"],
                         asset["reais_por_ponto_contrato"], regras=rules, series_data=series_data)
    engine.run(record_trace=False)
    campaigns = defaultdict(list)

    def collect(day, operation):
        campaigns[day].append(operation)

    full = aggregate(engine, frame, None, on_operation=collect)
    daily = {}
    for day in days:
        trades = campaigns[day]
        peak = Counter(t["quantidade"] for t in trades)
        daily[day] = totals(trades) | {
            "max_contratos": max(peak, default=0),
            "reforcos": sum(t["reforcos"] for t in trades),
            "ambiguidades_ohlc": engine.ambiguities_by_day[day],
            "zeragens_no_fim_da_captura": sum(t["zeragem_fim"] for t in trades),
        }
    if max((m["max_contratos"] for m in daily.values()), default=0) > settings["p_lote_maximo"]:
        raise AssertionError("Lote executado excedeu o teto.")
    if round(sum(m["liquido"] for m in daily.values()), 2) != full["liquido"]:
        raise AssertionError("Liquido agregado divergiu do diario.")
    execution = {k: full[k] for k in ("custos", "lucro_bruto", "lacunas_expostas")}
    execution["ordens_canceladas_lacuna"] = engine.orders_cancelled_at_gaps
    return campaigns, daily, execution


def coverage_with_filter(frame, inventory, params, complete):
    time = frame["hora_ntsl"]
    trading = time.between(params["p_hora_inicio"], params["p_hora_fim_entradas"])
    for hour in ("1", "2"):
        start = params[f"p_noticia{hour}_ini"]
        if start > 0:
            trading &= ~time.between(start, params[f"p_noticia{hour}_fim"])
    dense = frame["v_trades_atual"].gt(params["p_minimotrades"]) & trading
    counts = dense.groupby(frame["pregao"], sort=False).sum()
    return [day | {"sessao_completa": day["pregao"] in complete,
                   "barras_no_horario_e_com_densidade": int(counts[day["pregao"]])} for day in inventory]


def study(input_path, protocol_path):
    cfg = read_json(protocol_path)
    r24 = Path(cfg["rodada24"])
    protocol24 = read_json(r24 / "protocolo.json")
    selection_path = r24 / "selecao.json"
    selected = read_json(selection_path)
    comparison = read_json(r24 / "comparacao.json")
    if comparison["selecao_sha256"] != digest(selection_path):
        raise ValueError("O congelamento da rodada anterior mudou.")
    params_from_comparison = {r["perfil"]: r["parametros"] for r in comparison["resultados"]
                              if r["recorte"] == "sessao_completa" and r["custo"] == "principal"}
    scenarios = {label: params_from_comparison[label] for label in cfg["perfis_comparacao"]}
    by_id = {r["id"]: r["parametros"] for r in selected["candidatos"]}
    scenarios.update({label: by_id[key] for label, key in cfg["perfis_grade"].items()})
    params = scenarios["conservador_53"]
    common_filter = ("p_minimotrades", "p_hora_inicio", "p_hora_fim_entradas",
                     "p_noticia1_ini", "p_noticia1_fim", "p_noticia2_ini", "p_noticia2_fim")
    if any(any(s[key] != params[key] for key in common_filter) for s in scenarios.values()):
        raise ValueError("Cobertura exige o mesmo filtro de densidade e horarios.")
    r23 = read_json(Path(protocol24["rodada23"]) / "protocolo.json")
    r22 = Path(r23["rodada22"])
    reference = read_json(r22 / "congelado.json")
    asset = read_json(Path(read_json(r22 / "protocolo.json")["rodada21"]) / "protocolo.json")
    raw, metadata = load_source(input_path, asset)
    if metadata != reference["fonte"]:
        raise ValueError("Captura WDO diverge do congelamento.")
    strategy = selected["estrategia"]
    source = Path(strategy["caminho"])
    if digest(source) != strategy["sha256"]:
        raise ValueError("A fonte NTSL mudou.")
    program = compile_ntsl(source_text(source))
    inventory = metadata["pregoes"]
    days = [d["pregao"] for d in inventory]
    limits = cfg["sessao_completa"]
    complete = [d["pregao"] for d in inventory if not d["ausentes_na_janela_09h00_18h29"]
                and not d["lacunas_internas"] and all(d[k] == v for k, v in limits.items())]
    scopes = {
        "todos": days,
        "parciais": [d for d in days if d not in complete],
        "completo": complete,
        "novembro_24_a_27": [d for d in days if "2026-11-24" <= d <= "2026-11-27"],
    }
    if list(scopes) != cfg["escopos"]:
        raise ValueError("Escopos divergem do protocolo.")
    summaries, by_day, order_metrics = [], [], []
    with TemporaryDirectory(prefix="wdo-todas-datas-") as directory:
        frame = input_frame(raw, asset["reais_por_ponto_contrato"], asset["fuso"], asset["segundos"],
                            Path(directory) / "barras.csv")
        coverage = coverage_with_filter(frame, inventory, params, complete)
        for label, param in scenarios.items():
            for cost in COSTS:
                friction = asset["custos"][cost]
                settings = param | {"p_custo_lado": friction["custo_por_contrato_lado"]}
                rules = comparison["regras_replay"] | friction | {"rastrear_ordens": False}
                operations, daily, extras = replay(program, frame, asset, settings, rules, days)
                order_metrics.append(dict(perfil=label, custo=cost, **extras))
                by_day.extend(dict(perfil=label, custo=cost, pregao=day, **stats)
                              for day, stats in daily.items())
                summaries.extend(dict(perfil=label, custo=cost, escopo=scope,
                                      **summarize(group, operations, daily, cfg["metas"]["liquido_dia"]))
                                 for scope, group in scopes.items())
    check_day = asset["principal"]["pregao"]
    historical = {(r["perfil"], r["custo"]): r for r in comparison["resultados"]
                  if r["recorte"] == "sessao_completa"}
    fields = ("liquido", "acertos", "operacoes", "drawdown_max", "max_contratos", "reforcos")
    controls = [dict(perfil=r["perfil"], custo=r["custo"],
                     delta={key: round(r[key] - historical[(r["perfil"], r["custo"])][key], 6)
                            for key in fields})
                for r in by_day if r["pregao"] == check_day and (r["perfil"], r["custo"]) in historical]
    return dict(sha_executado=head(), protocolo_sha256=digest(protocol_path), fonte_sha256=metadata["sha256"],
                estrategia=strategy, regras=comparison["regras_replay"] | {"rastrear_ordens": False},
                custos={c: asset["custos"][c] for c in COSTS}, parametros=scenarios,
                cobertura=coverage, escopos=scopes, replays=len(scenarios) * len(COSTS),
                resultados=summaries, por_pregao=by_day, eventos_motor=order_metrics, controle_30=controls)


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("wdo", "protocolo", "saida"):
        cli.add_argument("--" + name, type=Path, required=True)
    args = cli.parse_args()
    if args.saida.exists():
        cli.error("Escolha um destino novo.")
    save(args.saida, study(args.wdo, args.protocolo))


if __name__ == "__main__":
    main()
