"""Varre um produto cartesiano do modelo WDO, sem usar o teste para escolher."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from estrategia import Engine, source_text
from ntsl import compile_ntsl
from tools.estudo_exploratorio_wdo import input_frame
from tools.inventario_rodada19 import save
from tools.rodada19 import digest, read_json
from tools.rodada22_wdo_ag import head, load_source
from tools.wdo_todos_pregoes import replay, summarize


def init_worker(source, frame, exchange, rules, scoped, costs, target, include_daily):
    global context
    program = compile_ntsl(source)
    series = Engine.prepare_series(program, frame, rules)
    context = (program, frame, exchange, rules, scoped, costs, target, include_daily, series)


def evaluate(item):
    program, frame, exchange, rules, scopes, costs, target, include_daily, series = context
    ident, params = item
    all_days = next(iter(scopes.values()))
    rows, daily, maybe = [], [], []
    for label, friction in costs.items():
        fills, days, notes = replay(program, frame, exchange, params, rules | friction, all_days,
                                    series_data=series)
        rows.extend({"escopo": name, "custo": label, **summarize(sessions, fills, days, target)}
                    for name, sessions in scopes.items())
        maybe.append(notes["lacunas_expostas"])
        if include_daily:
            daily.extend(dict(custo=label, pregao=day, **metrics) for day, metrics in days.items())
    return dict(id=ident, resultados=rows, lacunas_expostas=maybe, por_pregao=daily)


def run_many(grid, source, frame, asset, rules, scopes, costs, cfg, include_daily=False):
    with ProcessPoolExecutor(max_workers=cfg["workers"], initializer=init_worker,
                             initargs=(source, frame, asset, rules, scopes, costs,
                                       cfg["metas"]["liquido_dia"], include_daily)) as executor:
        return list(executor.map(evaluate, grid, chunksize=2))


def fit_rank(row, criteria):
    items = row["resultados"]
    liquid = min(x["liquido"] for x in items)
    dd = max(x["drawdown_max"] for x in items)
    supported = all(x["operacoes"] >= criteria["min_operacoes"]
                    and x["dias_com_operacao"] >= criteria["min_dias_operados"] for x in items)
    passed = (supported and liquid > 0 and dd <= criteria["max_drawdown"]
              and all(x["acertos"] >= criteria["min_acerto"] * x["operacoes"] for x in items))
    return {"pontuacao": round(liquid - dd / 2, 5), "tem_amostra_minima": supported, "passa": passed}


def study(arg):
    cfg = read_json(arg.protocolo)
    r22 = Path(cfg["rodada22"])
    frozen = read_json(r22 / "congelado.json")
    asset = read_json(Path(read_json(r22 / "protocolo.json")["rodada21"]) / "protocolo.json")
    data, meta = load_source(arg.wdo, asset)
    if meta != frozen["fonte"]:
        raise ValueError("A exportacao diverge da fonte auditada.")
    path = Path(cfg["estrategia"])
    source = source_text(path)
    program = compile_ntsl(source)
    used = set(cfg["grade"]) | set(cfg["fixos"])
    if used != set(program.inputs) or not set(cfg["grade"]) <= set(program.used_inputs):
        raise ValueError("Inputs da grade divergem do NTSL.")
    grid = [(ident, cfg["fixos"] | dict(zip(cfg["grade"], values, strict=True)))
            for ident, values in enumerate(product(*cfg["grade"].values()), start=1)]
    dates = [d["pregao"] for d in meta["pregoes"]]
    training = [d for d in dates if d <= cfg["ultimo_ajuste"]]
    later = [d for d in dates if d > cfg["ultimo_ajuste"]]
    completed = [d["pregao"] for d in meta["pregoes"] if d["barras"] == 570
                 and not d["ausentes_na_janela_09h00_18h29"] and not d["lacunas_internas"]]
    scopes = {"todos": dates, "ajuste": training, "posterior": later,
              "somente_completos": completed,
              "posterior_parciais": [d for d in later if d not in completed]}
    costs = {c: asset["custos"][c] for c in cfg["custos"]}
    rules = frozen["regras"] | dict(rastrear_ordens=False, avaliacao_pos_preenchimento=True,
                                   protecoes_ate_cancelar=True)
    opts = {**meta, "sha_executado": head(), "sha_fonte_ntsl": digest(path),
            "protocolo_sha256": digest(arg.protocolo), "custos": costs, "regras": rules, "escopos": scopes}
    arg.saida.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="wdo-modelo-proprio-") as temp:
        csv = Path(temp) / "barras.csv"
        fit = input_frame(data.loc[data["Data"].dt.strftime("%Y-%m-%d").isin(training)], asset["reais_por_ponto_contrato"],
                          asset["fuso"], asset["segundos"], csv)
        print(f"Ajuste: {len(grid)} configuracoes, {len(fit)} barras.", flush=True)
        scored = run_many(grid, source, fit, asset, rules, {"ajuste": training}, costs, cfg)
        for row in scored:
            row.update(fit_rank(row, cfg["criterios"]))
            row.pop("por_pregao")
        ranked = sorted(scored, key=lambda r: (r["passa"], r["tem_amostra_minima"], r["pontuacao"], -r["id"]),
                        reverse=True)
        chosen = ranked[0]
        variants = {"escolhido_no_ajuste": chosen["id"]}
        for regime in (0, 1):
            leading = next(r for r in ranked if grid[r["id"]-1][1]["p_modo"] == regime)
            variants[f"lider_modo_{regime}"] = leading["id"]
        freeze = arg.saida / "congelado.json"
        save(freeze, opts | {"escolhidos": variants, "aprovados_ajuste": sum(r["passa"] for r in ranked),
                            "grade": [{"id": ident, "parametros": p} for ident, p in grid], "ajuste": scored})
        full = input_frame(data, asset["reais_por_ponto_contrato"], asset["fuso"], asset["segundos"], csv)
        print(f"Grade congelada. Replay das {len(full)} barras com os dois custos.", flush=True)
        retest = run_many(grid, source, full, asset, rules, scopes, costs, cfg)
        for row, reference in zip(retest, scored, strict=True):
            if [x for x in row["resultados"] if x["escopo"] == "ajuste"] != reference["resultados"]:
                raise AssertionError(f"O recorte de ajuste mudou no replay completo para o ID {row['id']}.")
            row.pop("por_pregao")
        freeze_hash = digest(freeze)
        save(arg.saida / "grade_replay.json", {"congelado_sha256": freeze_hash, "resultados": retest})
        positions = sorted(set(variants.values()))
        details = run_many([grid[ident-1] for ident in positions], source, full, asset, rules, scopes, costs, cfg, True)
        save(arg.saida / "finalistas.json", {"congelado_sha256": freeze_hash, "replays_grade": len(grid)*len(costs)*2,
                                            "replays_detalhe": len(positions)*len(costs), "escolhidos": variants,
                                            "resultados": details})


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("wdo", "protocolo", "saida"):
        cli.add_argument("--" + name, type=Path, required=True)
    study(cli.parse_args())


if __name__ == "__main__":
    main()
