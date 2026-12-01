"""Executa a grade exploratoria OHLC congelada no WDOZ26 e salva apenas agregados."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from itertools import product
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from estrategia import load_bars, source_text
from ntsl import compile_ntsl
from tools.auditar_reserva_rodada20 import audit_warmup_tail, inspect
from tools.inventariar_coletor_win import FIELDS, OHLC, read_capture
from tools.inventario_rodada19 import save
from tools.rodada19 import DiagnosticEngine, digest, operations, read_json, totals


def snap(value, tick):
    steps = (Decimal(str(value)) / tick).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return float(max(Decimal(1), steps) * tick)


def variants(params, price_fields, config):
    tick = Decimal(str(config["tick_pontos"]))
    distances = [Decimal(str(params[key])) for key in price_fields]
    result = {
        name: tuple(snap(value * Decimal(factor), tick) for value in distances)
        for name, factor in config["distancias"].items()
    }
    money = Decimal(config["distancias"]["mesmo_valor"])
    for a, s in product(config["grade_multiplicadores"], repeat=2):
        factors = (Decimal(a), Decimal(s), Decimal(1))
        levels = tuple(snap(value * money * factor, tick)
                       for value, factor in zip(distances, factors, strict=True))
        if levels not in result.values():
            result[f"grade_a{a}_s{s}"] = levels
    return {name: {**params, **dict(zip(price_fields, levels, strict=True))}
            for name, levels in result.items()}


def audit(data, tick, point):
    if data.isna().any().any() or data["Data"].duplicated().any():
        raise ValueError("Fonte com campos invalidos ou timestamp duplicado.")
    daily = []
    for day, rows in data.groupby(data["Data"].dt.strftime("%Y-%m-%d")):
        rows = rows.sort_values("Data")
        stamps = rows["Data"]
        prices = rows[list(OHLC)]
        trades, qty, volume, _, vwap = (rows[field] for field in FIELDS)
        implied = volume.div(qty * point)
        inside = implied.between(prices[OHLC[2]] - 0.01, prices[OHLC[1]] + 0.01)
        valid = (prices[OHLC[1]].ge(prices[[OHLC[0], OHLC[2], OHLC[3]]].max(axis=1))
                 & prices[OHLC[2]].le(prices[[OHLC[0], OHLC[3]]].min(axis=1))
                 & prices.gt(0).all(axis=1) & prices.mod(tick).eq(0).all(axis=1))
        if (not valid.all() or not inside.all() or not trades.gt(0).all()
                or not trades.le(qty).all() or trades.mod(1).ne(0).any() or qty.mod(1).ne(0).any()):
            raise ValueError(f"OHLC, grade ou volume inconsistente em {day}.")
        first, last = stamps.iloc[0], stamps.iloc[-1]
        accumulated = volume.cumsum().div(qty.cumsum() * point)
        daily.append(dict(
            pregao=day, barras=len(rows), inicio=first.strftime("%H:%M"), fim=last.strftime("%H:%M"),
            lacunas_internas=int((last - first).total_seconds() / 60) + 1 - len(rows),
            ausentes_na_janela_09h00_18h29=570 - int(stamps.dt.strftime("%H:%M").between("09:00", "18:29").sum()),
            negocios=int(trades.sum()), contratos=int(qty.sum()),
            mediana_trades=float(trades.median()), barras_trades_ge_100=int(trades.ge(100).sum()),
            barras_trades_ge_400=int(trades.ge(400).sum()),
            vwap_acumulada_compativel=int(vwap.sub(accumulated).abs().le(0.01).sum()),
        ))
    return daily


def input_frame(data, point, timezone, seconds, path):
    frame = data.rename(columns=dict(zip(
        ("Data", *OHLC, *FIELDS),
        ("timestamp", "abertura", "maxima", "minima", "fechamento", "v_trades_atual",
         "volume_contratos", "volume_financeiro", "v_agressao_saldo_referencia", "vwap_profit"),
        strict=True,
    ))).copy()
    frame["timestamp"] = frame["timestamp"].dt.tz_localize(timezone)
    frame["v_vwap_barra"] = frame["volume_financeiro"].div(point * frame["volume_contratos"])
    frame.pop("vwap_profit")
    frame.to_csv(path, sep=";", decimal=",", index=False, encoding="utf-8-sig", lineterminator="\n")
    return load_bars(path, seconds, "ohlc")


def market_compare(wdo, win, days, tick_wdo, point_wdo):
    cols = ["Data", OHLC[-1]]
    joined = wdo[cols].merge(win[cols], on="Data", suffixes=("_wdo", "_win"), validate="one_to_one")
    stats = []
    for day in days:
        out = {"pregao": day}
        x = joined.loc[joined["Data"].dt.strftime("%Y-%m-%d").eq(day)].sort_values("Data")
        adjacent = x["Data"].diff().dt.total_seconds().eq(60)
        out["retornos_pareados"] = int(adjacent.sum())
        for asset, tick, point in (("wdo", tick_wdo, point_wdo), ("win", 5, .20)):
            close = x[OHLC[-1] + "_" + asset]
            delta = close.diff()[adjacent].abs()
            returns = np.log(close).diff()[adjacent] * 10000
            out.update({f"{asset}_mediana_abs_bps": round(float(returns.abs().median()), 5),
                        f"{asset}_realizada_bps": round(float(np.sqrt(np.square(returns).sum())), 5),
                        f"{asset}_mediana_abs_ticks": float((delta / tick).median()),
                        f"{asset}_mediana_abs_reais_por_contrato": float((delta * point).median())})
        stats.append(out)
    return stats


class StudyEngine(DiagnosticEngine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ambiguities_by_day = Counter()

    def process_orders(self, *args, **kwargs):
        before = self.ambiguities
        super().process_orders(*args, **kwargs)
        self.ambiguities_by_day[self.days[self.row]] += self.ambiguities - before


def replay(program, frame, params, config, rules, evaluated_days):
    engine = StudyEngine(program, frame, config["tick_pontos"], params, config["segundos"],
                         config["reais_por_ponto_contrato"], regras=rules)
    engine.run(record_trace=False)
    trades = [t for t in operations(engine, frame, config["lote"]) if t["pregao"] in evaluated_days]
    metrics = totals(trades)
    count = metrics["operacoes"]
    return dict(
        **metrics, taxa_acerto=metrics["acertos"] / count if count else None,
        operacoes_por_pregao=count / len(evaluated_days), liquido_por_pregao=metrics["liquido"] / len(evaluated_days),
        max_contratos=max((abs(f["posicao"]) for f in engine.fills if f["pregao"] in evaluated_days), default=0),
        ambiguidades_ohlc=sum(engine.ambiguities_by_day[d] for d in evaluated_days),
        motivos=dict(sorted(Counter(t["motivo_saida"] for t in trades).items())),
        por_pregao={day: totals([t for t in trades if t["pregao"] == day]) for day in evaluated_days},
    )


def study(wdo_path, win_path, cfg):
    for asset, path in (("wdo", wdo_path), ("win", win_path)):
        if digest(path) != cfg["fontes_sha256"][asset]:
            raise ValueError(f"SHA-256 da fonte {asset} diverge do congelamento.")
    prior_protocol = Path(cfg["protocolo_win"])
    if digest(prior_protocol) != cfg["protocolo_win_sha256"]:
        raise ValueError("Protocolo de origem diverge do congelamento.")
    original = read_json(prior_protocol)
    wdo, _, encoding = read_capture(wdo_path)
    win, _, _ = read_capture(win_path)
    daily = audit(wdo, cfg["tick_pontos"], cfg["reais_por_ponto_contrato"])
    primary = cfg["principal"]
    target = primary["pregao"]
    warmup = primary["aquecimento"]
    date = wdo["Data"].dt.strftime("%Y-%m-%d")
    data_main = wdo.loc[date.eq(target)]
    prior = wdo.loc[date.eq(warmup)].sort_values("Data").tail(primary["barras_aquecimento"])
    tail = audit_warmup_tail(prior["Data"], f"{warmup} {primary['ultima_barra']}", primary["barras_aquecimento"])
    dmain = next(row for row in daily if row["pregao"] == target)
    if (not tail["continua"] or dmain["ausentes_na_janela_09h00_18h29"]
            or dmain["lacunas_internas"] or dmain["barras"] != 570):
        raise ValueError("O pregao principal ou as barras finais do anterior estao incompletos.")
    gaps_days = cfg["diagnostico_lacunas"]
    datasets = {
        "principal": (pd.concat([prior, data_main]).sort_values("Data"), [target]),
        "sem_historico_anterior": (data_main.sort_values("Data"), [target]),
        "diagnostico_lacunas": (wdo.loc[date.isin(gaps_days)].sort_values("Data"), gaps_days),
    }
    results, parameters, frame_hashes = [], {}, {}
    with TemporaryDirectory(prefix="wdo-exploratorio-") as folder:
        for case, (data, days) in datasets.items():
            path = Path(folder) / (case + ".csv")
            frame = input_frame(data, cfg["reais_por_ponto_contrato"], cfg["fuso"], cfg["segundos"], path)
            frame_hashes[case] = digest(path)
            for profile, price_fields in cfg["perfis"].items():
                frozen = original["perfis"][profile]
                source = Path(frozen["arquivo"])
                if digest(source) != frozen["sha256"]:
                    raise ValueError("Fonte NTSL mudou.")
                program = compile_ntsl(source_text(source))
                if set(program.inputs) != set(frozen["parametros"]):
                    raise ValueError("Parametros da origem incompletos.")
                combinations = variants(frozen["parametros"], price_fields, cfg)
                parameters[profile] = {"fonte": frozen["arquivo"], "sha256": frozen["sha256"],
                                       "variantes": combinations}
                for variant, values in combinations.items():
                    if case == "diagnostico_lacunas" and variant not in {"mesmos_pontos", "mesmo_valor"}:
                        continue
                    for cost, friction in cfg["custos"].items():
                        if case != "principal" and cost != "principal":
                            continue
                        rules = {**original["regras_execucao"], **friction}
                        metrics = replay(program, frame, values, cfg, rules, days)
                        results.append(dict(cenario=case, perfil=profile, variante=variant, custo=cost, **metrics))
    return dict(
        sha_executado=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        fonte_wdo=dict(sha256=digest(wdo_path), bytes=wdo_path.stat().st_size, codificacao=encoding, **inspect(wdo)),
        numeros_por_pregao=daily, aquecimento=tail, entradas_privadas_sha256=frame_hashes,
        configuracoes=parameters, regras_congeladas=original["regras_execucao"],
        estabilidade=market_compare(wdo, win, cfg["estabilidade_pareada"], cfg["tick_pontos"],
                                    cfg["reais_por_ponto_contrato"]),
        execucoes=len(results), resultados=results,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("wdo", "win", "protocolo", "saida"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error("Use um caminho novo para o resultado agregado.")
    save(args.saida, study(args.wdo, args.win, read_json(args.protocolo)))


if __name__ == "__main__":
    main()
