"""Calibra dois perfis de WDO no AG existente e avalia candidatos congelados."""
import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

import pandas as pd

from estrategia import StrategyReplay, source_text
from ntsl import compile_ntsl
from simulador import optimize
from tools.estudo_exploratorio_wdo import audit, input_frame, replay
from tools.inventariar_coletor_win import read_capture
from tools.inventario_rodada19 import save
from tools.rodada19 import digest, read_json


TIMES = {
    "v58_original": ("p_hora_inicio", "p_hora_fim_entradas", "p_hora_zeragem"),
    "scalper_v11_otimizada": ("p_horarioinicio", "p_horariofimentradas", "p_horariozeragem"),
}
FRICTIONS = ("principal", "estresse")


def head():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()


def load_source(path, protocol):
    if digest(path) != protocol["fontes_sha256"]["wdo"]:
        raise ValueError("SHA-256 da captura WDO diverge da rodada 21.")
    raw, header, encoding = read_capture(path)
    coverage = audit(raw, protocol["tick_pontos"], protocol["reais_por_ponto_contrato"])
    metadata = {"sha256": digest(path), "bytes": path.stat().st_size, "encoding": encoding,
                "colunas": list(raw.columns), "cabecalho_original": header, "pregoes": coverage}
    return raw.sort_values("Data"), metadata


def verified_session(raw, base):
    main = base["principal"]
    day, previous = main["pregao"], main["aquecimento"]
    dates = raw["Data"].dt.strftime("%Y-%m-%d")
    session = raw.loc[dates.eq(day)]
    warmup = raw.loc[dates.eq(previous)].tail(main["barras_aquecimento"])
    for rows, expected in (
        (session, pd.date_range(f"{day} 09:00", f"{day} 18:29", freq="min")),
        (warmup, pd.date_range(f"{previous} 18:29", periods=86, freq="-1min")[::-1]),
    ):
        if not pd.DatetimeIndex(rows["Data"]).equals(expected):
            raise ValueError("A sessao ou o aquecimento diverge do protocolo.")
    return pd.concat([warmup, session]), day


def with_window(profile, parameters, window):
    times = zip(TIMES[profile], ("inicio", "fim_entradas", "zeragem"), strict=True)
    return parameters | {key: window[field] for key, field in times if window[field] is not None}


def evaluate(program, frame, params, base, rules, days, lot):
    config = base | {"lote": lot}
    result = {}
    for cost in FRICTIONS:
        metrics = replay(program, frame, params | {"p_lote": lot}, config, rules | base["custos"][cost], days)
        n = metrics["operacoes"]
        metrics["distancia_acerto_pp"] = round(100 * (metrics["acertos"] / n - .45), 4) if n else None
        metrics["distancia_reais_dia"] = round(metrics["liquido_por_pregao"] - 3000, 2)
        metrics["pior_pregao"] = min(m["liquido"] for m in metrics["por_pregao"].values())
        metrics["dias_3000"] = sum(m["liquido"] >= 3000 for m in metrics["por_pregao"].values())
        result[cost] = metrics
    return result


def evaluate_fit(program, frame, params, base, rules, date, selection):
    metrics = evaluate(program, frame, params, base, rules, [date], selection["lote"])
    score = min(m["liquido"] for m in metrics.values()) - sum(m["drawdown_max"] for m in metrics.values()) / 2
    approved = all(m["operacoes"] >= selection["min_operacoes"] and m["liquido"] > 0
                   and m["drawdown_max"] <= selection["max_drawdown_reais"]
                   and m["acertos"] >= selection["min_acerto"] * m["operacoes"] for m in metrics.values())
    return {"placar": round(score, 2), "passa_filtros": approved, "metricas": metrics}


def neighborhood(genome, grids):
    for index, choices in enumerate(grids.values()):
        offset = choices.index(genome[index])
        for neighbor in (offset - 1, offset + 1):
            if 0 <= neighbor < len(choices):
                yield genome[:index] + (choices[neighbor],) + genome[index + 1:]


def search_profile(name, program, profile, frame, day, protocol, base, rules, output):
    baseline = profile["variantes"]["mesmos_ticks"]
    lot = protocol["selecao"]["lote"]
    window = protocol["janelas"]["ajuste"]
    fit_params = with_window(name, baseline, window) | {"p_lote": lot}
    grids = protocol["grades"][name]
    fixed = {k: {"valores": [v]} for k, v in fit_params.items() if k not in grids}
    genes = {k: {"valores": v} for k, v in grids.items()} | fixed
    if set(genes) != set(program.inputs) or not set(grids) <= set(program.used_inputs):
        raise ValueError("Grade contem input incompleto ou nao utilizado.")
    original_fit = evaluate_fit(program, frame, fit_params, base, rules, day, protocol["selecao"])
    ag = protocol["ag"]
    model = StrategyReplay(frame, program, base["segundos"], "1C", {"modo": "resultado"}, (),
                           base["tick_pontos"], base["reais_por_ponto_contrato"],
                           regras=rules | base["custos"]["principal"])
    ag_results, shortlist, unique, neighbors = [], {}, set(), set()
    for seed in ag["sementes"]:
        candidates = []

        def collect(generation, names, batch):
            for genome, score, stats in batch:
                unique.add(genome[:len(grids)])
                if score is not None:
                    candidates.append((score, genome[:len(grids)]))

        ag_config = dict(busca="genetica", classe_alvo="1C", pregoes_teste=0, cache_ram_mb=0,
                         threads=ag["workers"], parametros=genes, regras_execucao=model.rules,
                         genetico=dict(populacao=ag["populacao"], geracoes=ag["geracoes"], semente=seed,
                                      mutacao=ag["mutacao"], min_sinais=0, paciencia=0, metrica=ag["metrica"]))
        directory = output / name / str(seed)
        directory.mkdir(parents=True, exist_ok=False)
        summary = optimize(model, ag_config, directory, on_candidates=collect, search_only=True,
                           candidate_gate=lambda m: m["saidas"] >= protocol["selecao"]["min_operacoes"]
                           and m["drawdown_reais"] <= protocol["selecao"]["max_drawdown_reais"])
        ranked = sorted(candidates, reverse=True)[:ag["melhores_por_semente"]]
        for _, genome in ranked:
            shortlist.setdefault(genome, []).append(seed)
        if ranked:
            neighbors.update(neighborhood(ranked[0][1], grids))
        ag_results.append({k: summary[k] for k in (
            "candidatos_avaliados", "espaco_busca", "segundos_busca", "trabalhadores", "nucleos_logicos",
            "modo_paralelo", "parada", "atende_min_sinais", "parametros_otimizados", "resultados"
        )} | {"semente": seed, "candidatos_elegiveis_ag": len(candidates)})
    baseline_key = tuple(baseline[key] for key in grids)
    shortlist.setdefault(baseline_key, [])
    for genome in sorted(neighbors):
        shortlist.setdefault(genome, [])
    checked = []
    for genome, seeds in shortlist.items():
        changes = dict(zip(grids, genome, strict=True))
        params = baseline | changes | {"p_lote": lot}
        checked.append({"parametros": params, "sementes": seeds, "vizinho": genome in neighbors,
                        "baseline": genome == baseline_key, **evaluate_fit(
                            program, frame, fit_params | changes, base, rules, day, protocol["selecao"])})
    chosen = max(checked, key=lambda c: (c["passa_filtros"], c["placar"], c["baseline"]))
    return {"baseline_ajuste": original_fit, "sementes": ag_results, "avaliados_unicos_ag": len(unique),
            "replays_robustez": len(checked) * len(FRICTIONS), "comparados_robustez": checked,
            "candidato": chosen, "status": "apto_ao_diagnostico" if chosen["passa_filtros"] else "somente_diagnostico"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=["ajustar", "comparar"])
    for arg in ("wdo", "protocolo", "saida", "work"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--congelado", type=Path)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error("Use um caminho novo para a saida.")
    if args.etapa == "comparar" and args.congelado is None:
        parser.error("A comparacao exige --congelado.")
    protocol = read_json(args.protocolo)
    prior = Path(protocol["rodada21"])
    base = read_json(prior / "protocolo.json")
    reference = read_json(prior / "resultado.json")
    rules = reference["regras_congeladas"]
    raw, metadata = load_source(args.wdo, base)
    session, day = verified_session(raw, base)
    context = {"fonte": metadata, "sha_executado": head(), "protocolo_sha256": digest(args.protocolo),
               "regras": rules, "motor": base["motor"], "compilador": base["compilador"]}
    profiles = reference["configuracoes"]
    programs = {}
    for key, profile in profiles.items():
        path = Path(profile["fonte"])
        if digest(path) != profile["sha256"]:
            raise ValueError("Fonte de estrategia diverge da rodada 21.")
        programs[key] = compile_ntsl(source_text(path))
    tick, point, timezone, seconds = (base[key] for key in (
        "tick_pontos", "reais_por_ponto_contrato", "fuso", "segundos"))
    with TemporaryDirectory(prefix="wdo-ag-") as directory:
        tmp = Path(directory) / "barras.csv"
        if args.etapa == "ajustar":
            end = protocol["janelas"]["ajuste"]["ultimo"]
            training = session.loc[session["Data"] <= pd.Timestamp(f"{day} {end}")]
            frame = input_frame(training, point, timezone, seconds, tmp)
            search = {name: search_profile(name, program, profiles[name], frame, day, protocol, base, rules, args.work)
                      for name, program in programs.items()}
            bars = training.loc[training["Data"].dt.strftime("%Y-%m-%d").eq(day)]
            amplitude = bars["M\u00e1xima"] - bars["M\u00ednima"]
            save(args.saida, context | {"barras_ajuste": len(bars),
                 "amplitude_pontos_ajuste": {str(q): float(amplitude.quantile(q)) for q in (.25, .5, .75, .9)},
                 "tick_pontos": tick, "perfis": search})
        else:
            frozen = read_json(args.congelado)
            for field in ("sha_executado", "protocolo_sha256", "fonte"):
                if context[field] != frozen[field]:
                    raise ValueError(f"Congelamento diverge em {field}.")
            comparison = input_frame(session, point, timezone, seconds, tmp)
            gaps = base["diagnostico_lacunas"]
            with_gaps = input_frame(raw.loc[raw["Data"].dt.strftime("%Y-%m-%d").isin(gaps)],
                                    point, timezone, seconds, tmp)
            rows = []
            for name, program in programs.items():
                variants = {key: profiles[name]["variantes"][key] for key in ("mesmos_ticks", "mesmo_valor")}
                variants["candidato_ag"] = frozen["perfis"][name]["candidato"]["parametros"]
                for label, params in variants.items():
                    for lot, (scope, frame, days) in product((1, 2), (
                        ("comparacao_tarde", comparison, [day]), ("sessao_completa", comparison, [day]),
                        ("diagnostico_lacunas", with_gaps, gaps)
                    )):
                        window = protocol["janelas"].get(scope)
                        effective = with_window(name, params, window) if window else params
                        metrics = evaluate(program, frame, effective, base, rules, days, lot)
                        rows.extend({"perfil": name, "perfil_parametros": label, "lote": lot, "recorte": scope,
                                     "custo": cost, **value} for cost, value in metrics.items())
            save(args.saida, context | {"congelamento_sha256": digest(args.congelado), "resultados": rows,
                                      "fontes_ntsl": {k: {"arquivo": v["fonte"], "sha256": v["sha256"]}
                                                      for k, v in profiles.items()}})


if __name__ == "__main__":
    main()
