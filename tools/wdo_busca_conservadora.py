"""Testa limites de risco e frequencia da v5.9 no WDO sem alterar o motor."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from estrategia import Engine, source_text
from ntsl import compile_ntsl
from tools.estudo_exploratorio_wdo import input_frame
from tools.inventario_rodada19 import save
from tools.rodada19 import digest, read_json
from tools.rodada22_wdo_ag import head, load_source, verified_session, with_window
from tools.wdo_preco_medio import PROFILE, aggregate


COSTS = ("principal", "estresse")


def setup_worker(source, frame, day, asset, rules):
    global program, candles, session_day, base, base_rules
    program = compile_ntsl(source)
    candles, session_day, base, base_rules = frame, day, asset, rules


def replay(params):
    results = {}
    for cost in COSTS:
        friction = base["custos"][cost]
        effective = params | {"p_custo_lado": friction["custo_por_contrato_lado"]}
        rules = base_rules | friction
        engine = Engine(program, candles, base["tick_pontos"], effective, base["segundos"],
                        base["reais_por_ponto_contrato"], regras=rules)
        engine.run(record_trace=False)
        metrics = aggregate(engine, candles, session_day)
        metrics["acerto"] = round(metrics["acertos"] / metrics["operacoes"], 6) if metrics["operacoes"] else None
        if not rules["rastrear_ordens"]:
            metrics.pop("reforcos_rejeitados")
        if metrics["max_contratos"] > effective["p_lote_maximo"]:
            raise AssertionError("Lote executado excedeu o teto.")
        results[cost] = metrics
    return results


def rank(metrics, criteria):
    results = list(metrics.values())
    minimum_net = min(m["liquido"] for m in results)
    max_drawdown = max(m["drawdown_max"] for m in results)
    minimum_count = min(m["operacoes"] for m in results)
    passed = (minimum_net > 0 and minimum_count >= criteria["min_operacoes_manha_por_custo"]
              and max_drawdown <= criteria["max_drawdown_manha_por_custo"]
              and all(m["acertos"] >= m["operacoes"] * criteria["min_acerto_manha_por_custo"] for m in results))
    return dict(aprovado_ajuste=passed, menor_liquido=minimum_net, maior_drawdown=max_drawdown,
                menor_frequencia=minimum_count, pontuacao=round(minimum_net - .5 * max_drawdown, 2))


def finalists(adjustment):
    approved = [r for r in adjustment if r["aprovado_ajuste"]]
    if not approved:
        return {"melhor_exploratorio": max(adjustment, key=lambda r: r["pontuacao"])}
    return {
        "equilibrio": max(approved, key=lambda r: r["pontuacao"]),
        "frequencia": max(approved, key=lambda r: (r["menor_frequencia"], r["pontuacao"])),
        "menor_drawdown": min(approved, key=lambda r: (r["maior_drawdown"], -r["pontuacao"])),
    }


def study(path, protocol_path, output):
    cfg = read_json(protocol_path)
    last = Path(cfg["rodada23"])
    previous = read_json(last / "resultado.json")
    ref23 = read_json(last / "protocolo.json")
    r22 = Path(ref23["rodada22"])
    frozen = read_json(r22 / "congelado.json")
    ref22 = read_json(r22 / "protocolo.json")
    asset = read_json(Path(ref22["rodada21"]) / "protocolo.json")
    strategy = previous["fontes_ntsl"]["v59"]
    strategy_path = Path(strategy["caminho"])
    if digest(strategy_path) != strategy["sha256"]:
        raise ValueError("A fonte NTSL mudou desde a rodada 23.")
    source = source_text(strategy_path)
    raw, metadata = load_source(path, asset)
    if metadata != frozen["fonte"]:
        raise ValueError("A fonte de mercado mudou desde o congelamento.")
    session, day = verified_session(raw, asset)
    base_params = frozen["perfis"][PROFILE]["candidato"]["parametros"]
    active = ref23["cenarios"]["preco_medio_1_5"]
    baseline = base_params | active["inputs"]
    rules = frozen["regras"] | active["flags"] | {"rastrear_ordens": False}
    windows = ref22["janelas"]
    cutoff = pd.Timestamp(f"{day} {windows['ajuste']['ultimo']}")
    grids = [(name, baseline | cfg["fixos_grade"] | bounds | dict(zip(cfg["grades"], option, strict=True)))
             for name, bounds in cfg["faixas"].items()
             for option in product(*cfg["grades"].values())]
    controls = {"rodada23_1_a_5": baseline,
                "rodada23_fixo_1": base_params | ref23["cenarios"]["controle_fixo_1"]["inputs"]}
    controls.update({f"somente_teto_{ceiling}": baseline | {"p_risco_max_operacao": int(ceiling)}
                     for ceiling in cfg["faixas"]})
    output.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="wdo-grade-conservadora-") as directory:
        csv = Path(directory) / "barras.csv"
        frame = input_frame(session.loc[session["Data"] <= cutoff], asset["reais_por_ponto_contrato"],
                            asset["fuso"], asset["segundos"], csv)
        params = [with_window(PROFILE, candidate, windows["ajuste"]) for _, candidate in grids]
        with ProcessPoolExecutor(max_workers=cfg["workers"], initializer=setup_worker,
                                 initargs=(source, frame, day, asset, rules)) as executor:
            adjustment = [
                {"faixa": name, "id": number, "parametros": candidate,
                 "metricas": metrics, **rank(metrics, cfg["selecao"])}
                for number, ((name, candidate), metrics) in enumerate(
                    zip(grids, executor.map(replay, params, chunksize=4), strict=True), start=1)
            ]
        selected = finalists(adjustment)
        details = dict(sha_executado=head(), pregao=day, estrategia=strategy,
                       protocolo_sha256=digest(protocol_path), fonte_sha256=metadata["sha256"],
                       regras_busca=rules, custos={c: asset["custos"][c] for c in COSTS},
                       candidatos=adjustment, selecionados={key: row["id"] for key, row in selected.items()})
        frozen_path = output / "selecao.json"
        save(frozen_path, details)
        frame = input_frame(session, asset["reais_por_ponto_contrato"], asset["fuso"], asset["segundos"], csv)
        setup_worker(source, frame, day, asset, rules | {"rastrear_ordens": True})
        final = controls | {name: row["parametros"] for name, row in selected.items()}
        compared = []
        unique = {}
        for scope in ("sessao_completa", "comparacao_tarde"):
            for label, vals in final.items():
                effective = with_window(PROFILE, vals, windows[scope]) if scope in windows else vals
                key = tuple(sorted(effective.items()))
                if key not in unique:
                    unique[key] = replay(effective)
                compared.extend({"recorte": scope, "perfil": label, "custo": cost,
                                 "parametros": effective | {"p_custo_lado": asset["custos"][cost]["custo_por_contrato_lado"]},
                                 **metrics} for cost, metrics in unique[key].items())
        # A grade retrospectiva fica fora da selecao e dos finalistas.
        with ProcessPoolExecutor(max_workers=cfg["workers"], initializer=setup_worker,
                                 initargs=(source, frame, day, asset, rules)) as executor:
            full_grid = [{"id": row["id"], "faixa": row["faixa"], "metricas": metrics}
                         for row, metrics in zip(
                             adjustment, executor.map(replay, (p for _, p in grids), chunksize=4), strict=True)]
    baseline_check = [r for r in compared if r["recorte"] == "sessao_completa" and r["perfil"] == "rodada23_1_a_5"]
    for row in baseline_check:
        old = next(x for x in previous["resultados"] if (x["recorte"], x["custo"], x["perfil"]) ==
                   (row["recorte"], row["custo"], "preco_medio_1_5"))
        for field in ("operacoes", "acertos", "liquido", "drawdown_max", "reforcos", "max_contratos"):
            if row[field] != old[field]:
                raise AssertionError(f"Controle divergiu em {field}.")
    baseline_by_cost = {row["custo"]: row for row in baseline_check}
    for candidate in full_grid:
        candidate["melhora_simultanea"] = all(
            metrics["operacoes"] > baseline_by_cost[cost]["operacoes"]
            and metrics["liquido"] > baseline_by_cost[cost]["liquido"]
            and metrics["drawdown_max"] < baseline_by_cost[cost]["drawdown_max"]
            for cost, metrics in candidate["metricas"].items())
        candidate["meta_frequencia"] = all(
            metrics["operacoes"] >= cfg["metas_comparacao_dia"]["operacoes"]
            for metrics in candidate["metricas"].values())
    save(output / "diagnostico_grade.json", {
        "sha_executado": details["sha_executado"], "selecao_sha256": digest(frozen_path),
        "recorte": "sessao_completa", "candidatos": full_grid,
    })
    save(output / "comparacao.json", {
        "sha_executado": details["sha_executado"], "selecao_sha256": digest(frozen_path),
        "regras_replay": base_rules, "replays_distintos": len(unique) * len(COSTS),
        "resultados": compared,
    })


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("wdo", "protocolo", "saida"):
        cli.add_argument("--" + name, type=Path, required=True)
    args = cli.parse_args()
    study(args.wdo, args.protocolo, args.saida)


if __name__ == "__main__":
    main()
