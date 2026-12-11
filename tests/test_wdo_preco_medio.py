from pathlib import Path

import pytest

from estrategia import Engine, ExecutionRules, source_text
from ntsl import compile_ntsl
from tests.test_v5_8_paridade import INPUTS, RULES, market_frame


SOURCES = Path(__file__).resolve().parents[1] / "estrategias" / "execucao"
REF = compile_ntsl(source_text(SOURCES / "Modelo_Unificado_v5_8.ntsl"))
CANDIDATE = compile_ntsl(source_text(SOURCES / "Modelo_Unificado_v5_9.ntsl"))
FEATURE = {"reforco_posicao_na_abertura": True}
PARAMS = INPUTS | dict(p_lote=5, p_alvo_pontos=15, p_stop_pontos=35,
                       p_offset_limite_stop=1, p_max_entradas_dia=1)


def schedule(short=False, rejection=None):
    frame = market_frame(size=22, scale=1000)
    frame.loc[9:, ["abertura", "maxima", "minima", "fechamento"]] = [
        (1005, 1008, 1000, 1002),
        (997, 1000, 996, 999),
        (998, 1000, 997, 999),
        (990, 993, 989, 992),
        (991, 994, 990, 992),
        (984, 987, 983, 985),
        (984, 988, 983, 986),
        (977, 980, 976, 978),
        (977, 980, 976, 978),
        (978, 1010, 974, 1008),
        (1008, 1010, 1004, 1008),
        (1008, 1010, 1004, 1008),
        (1008, 1010, 1004, 1008),
    ]
    if rejection == "gap_stop":
        frame.loc[11, ["abertura", "maxima", "minima", "fechamento"]] = [967, 968, 966, 967]
        frame.loc[12, ["abertura", "maxima", "minima", "fechamento"]] = [970, 971, 969, 970]
    elif rejection == "lacuna":
        frame["lacuna_intradiaria"] = False
        frame.loc[11, "lacuna_intradiaria"] = True
    elif rejection == "opening_stop_after_add":
        frame.loc[11, "minima"] = 969
    elif rejection == "rebound":
        frame.loc[11, ["abertura", "maxima", "minima", "fechamento"]] = [1007, 1008, 1006, 1007]
    if short:
        o, h, l, c = (frame[col].copy() for col in ("abertura", "maxima", "minima", "fechamento"))
        frame["abertura"], frame["maxima"], frame["minima"], frame["fechamento"] = 2000-o, 2000-l, 2000-h, 2000-c
        frame["v_agressao_saldo_referencia"] = -1
    return frame


def replay(frame, program=CANDIDATE, enabled=True, **overrides):
    params = PARAMS | overrides
    if program is CANDIDATE:
        params.update(p_media_ativa=int(enabled))
    rules = RULES | (FEATURE if enabled else {})
    engine = Engine(program, frame, 0.5, params, 60, 10, regras=rules)
    engine.run()
    return engine


@pytest.mark.parametrize("short", [False, True])
def test_preco_medio_cap_recalibra_alvo_sem_afastar_stop(short):
    engine = replay(schedule(short))
    entries = [f for f in engine.fills if not f["acao"].startswith("exit")]
    fills = [event for event in engine.order_events if event["evento"] == "preenchimento"
             and event["acao"] in ("long", "short")]
    assert [abs(f["posicao"]) for f in entries] == [1, 2, 3, 4, 5]
    assert [f["quantidade"] for f in entries] == [1] * 5
    assert [abs(f["preco_medio"] - 1000) for f in fills] == pytest.approx([5, 1.5, 2, 5.5, 9])
    stops = [e for e in engine.order_events if e["evento"].startswith("solicitacao") and e["tipo"] == "stop"]
    assert {e["gatilho"] for e in stops} == {1030 if short else 970}
    for fill in fills[1:]:
        assert any(e["barra"] == fill["barra"] and e["barra_contexto_ntsl"] == fill["barra"] - 1
                   and e["primeira_barra_elegivel"] <= fill["barra"]
                   and e["quantidade"] == abs(fill["posicao"]) for e in stops)
    exit_fill = engine.fills[-1]
    assert (exit_fill["quantidade"], exit_fill["tipo"], exit_fill["preco"]) == (
        5, "limit", 994 if short else 1006,
    )
    assert len(engine.fills) == 6
    assert engine.position == 0


@pytest.mark.parametrize("rejection", ["gap_stop", "lacuna", "rebound"])
def test_reforco_nao_executa_apos_gap_ou_retorno_acima_da_media(rejection):
    engine = replay(schedule(rejection=rejection))
    assert not any(f["barra"] == 12 and abs(f["posicao"]) > 1 for f in engine.fills)
    if rejection == "lacuna":
        assert engine.orders_cancelled_at_gaps >= 2
    else:
        assert any(e["evento"] == "reforco_rejeitado_abertura" and e["barra"] == 12
                   for e in engine.order_events)


def test_stop_cobre_quantidade_aumentada_no_mesmo_candle():
    engine = replay(schedule(rejection="opening_stop_after_add"))
    assert [(f["acao"], f["quantidade"], f["posicao"]) for f in engine.fills if f["barra"] == 12] == [
        ("long", 1, 2), ("exit_long", 2, 0),
    ]


def test_incremento_cortado_pelo_maximo_e_risco_limita_reforco():
    engine = replay(schedule(), p_lote_incremento=2, p_lote_maximo=4)
    assert [f["quantidade"] for f in engine.fills if f["acao"] == "long"] == [1, 2, 1]
    capped = replay(schedule(), p_risco_max_operacao=500)
    assert [f["quantidade"] for f in capped.fills if f["acao"] == "long"] == [1]


def test_zeragem_por_perda_trava_novas_entradas_e_respeita_o_proximo_open():
    engine = replay(schedule(), p_perda_max_dia=40, p_max_entradas_dia=10)
    assert [(f["acao"], f["barra"], f["quantidade"]) for f in engine.fills] == [
        ("long", 10, 1), ("exit_long", 12, 1),
    ]


def test_desativada_reproduz_v58():
    frame = schedule()
    assert replay(frame, enabled=False).fills == replay(frame, REF, enabled=False).fills


def test_regras_exigem_contexto_causal():
    with pytest.raises(ValueError, match="reforco-posicao"):
        ExecutionRules(**FEATURE)
