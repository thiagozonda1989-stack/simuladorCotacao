from pathlib import Path

import pandas as pd
import pytest

from estrategia import Engine, source_text
from ntsl import compile_ntsl


SOURCE = Path(__file__).resolve().parents[1] / "estrategias/execucao/modelo_wdo_vwap_v1_0.ntsl"
OHLC = ["abertura", "maxima", "minima", "fechamento"]


def control(short=False, gap=False, dense=True, stop_and_target=False, fade=False, timeout=False, **overrides):
    bars = pd.DataFrame([
        [1000, 1001, 999, 1000],
        [1000, 1001, 999, 1000],
        [1000, 1002, 999.5, 1001],
        [1002, 1006, 998 if stop_and_target else 1001, 1004],
        [1004, 1004, 1004, 1004],
    ], columns=OHLC)
    if timeout:
        bars.loc[3, "maxima"] = 1005
        bars.loc[5] = [1003, 1004, 1003, 1004]
    time = pd.Series(pd.date_range("2026-11-30 09:15", periods=len(bars), freq="min"))
    if gap:
        time += pd.to_timedelta([0, 0, 1, 1, 1], unit="min")
    bars["timestamp"] = time
    bars["pregao"] = "2026-11-30"
    bars["data_ntsl"] = 1261130
    bars["hora_ntsl"] = time.dt.hour * 100 + time.dt.minute
    bars["barra_ntsl"] = range(1, len(bars) + 1)
    bars["lacuna_intradiaria"] = time.diff().dt.total_seconds().gt(60)
    bars["v_trades_atual"] = [30, 30, 30 if dense else 0] + [0] * (len(bars) - 3)
    bars["volume_contratos"] = 30
    bars["v_vwap_barra"] = 1005 if fade else 999.5
    if short:
        o, h, l, c = [bars[col].copy() for col in OHLC]
        bars[OHLC[0]], bars[OHLC[1]], bars[OHLC[2]], bars[OHLC[3]] = 2000-o, 2000-l, 2000-h, 2000-c
        bars["v_vwap_barra"] = 995 if fade else 1000.5
    params = dict(p_periodo=2, p_alvo_ticks=8, p_stop_ticks=8, p_mintrades=15) | overrides
    engine = Engine(compile_ntsl(source_text(SOURCE)), bars, 0.5, params, 60, 10,
                    regras=dict(avaliacao_pos_preenchimento=True, protecoes_ate_cancelar=True,
                                rastrear_ordens=True))
    engine.run()
    return engine


@pytest.mark.parametrize("short", [False, True])
def test_sinal_no_fechamento_e_saida_na_barra_do_fill(short):
    eng = control(short=short)
    entry, exit_fill = eng.fills
    assert entry["barra"] == 4
    assert entry["acao"] == ("short" if short else "long")
    assert entry["preco"] == (998 if short else 1002)
    assert exit_fill["barra"] == 4
    assert exit_fill["tipo"] == "limit"
    assert exit_fill["posicao"] == 0


@pytest.mark.parametrize("condition", [{"gap": True}, {"dense": False}])
def test_exige_janela_contigua_e_densidade(condition):
    assert not control(**condition).fills


def test_oco_ambiguo_mantem_stop_conservador():
    eng = control(stop_and_target=True)
    assert eng.ambiguities == 1
    assert eng.fills[-1]["tipo"] == "stop"
    assert eng.fills[-1]["preco"] == 998


def test_reversao_usa_excursao_abaixo_da_vwap():
    fills = control(fade=True, p_modo=1).fills
    assert [f["acao"] for f in fills] == ["long", "exit_long"]


def test_tempo_limite_gera_saida_a_mercado_na_abertura_seguinte():
    entry, exit_fill = control(timeout=True, p_maxminutos=1).fills
    assert entry["barra"] == 4
    assert (exit_fill["barra"], exit_fill["preco"], exit_fill["tipo"]) == (6, 1003, "market")
