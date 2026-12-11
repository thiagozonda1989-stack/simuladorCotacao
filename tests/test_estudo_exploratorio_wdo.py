import pandas as pd
import pytest

from tools.estudo_exploratorio_wdo import audit, input_frame, variants
from tools.inventariar_coletor_win import COLUMNS


def test_porta_distancias_do_win_para_grade_wdo():
    cfg = dict(tick_pontos=.5, distancias={"mesmos_pontos": "1", "mesmos_ticks": ".1", "mesmo_valor": ".02"},
               grade_multiplicadores=[".5", "1", "2"])
    result = variants({"alvo": 400, "stop": 350, "folga": 50, "lote": 2},
                      ["alvo", "stop", "folga"], cfg)
    assert result["mesmos_ticks"] == {"alvo": 40, "stop": 35, "folga": 5, "lote": 2}
    assert result["mesmo_valor"] == {"alvo": 8, "stop": 7, "folga": 1, "lote": 2}
    assert len(result) == 11
    scalper = variants({"alvo": 100, "stop": 150, "folga": 10}, ["alvo", "stop", "folga"], cfg)
    assert scalper["mesmo_valor"]["folga"] == .5


def test_wdo_preserva_volume_e_calcula_vwap_na_unidade_correta(tmp_path):
    source = pd.DataFrame([
        [pd.Timestamp("2026-11-30 09:00"), 5600, 5601, 5599.5, 5600.5, 1, 2, 112000, -2, 5600],
        [pd.Timestamp("2026-11-30 09:02"), 5601, 5602, 5600.5, 5601.5, 1, 2, 112020, 2, 5600.5],
    ], columns=COLUMNS)
    [metrics] = audit(source, .5, 10)
    assert metrics["lacunas_internas"] == 1
    assert metrics["vwap_acumulada_compativel"] == 2
    bars = input_frame(source, 10, "America/Sao_Paulo", 60, tmp_path / "entrada.csv")
    assert list(bars["v_vwap_barra"]) == [5600., 5601.]
    assert list(bars["v_agressao_saldo_referencia"]) == [-2, 2]
    assert list(bars["lacuna_intradiaria"]) == [False, True]
    with pytest.raises(ValueError, match="inconsistente"):
        audit(source, .5, .2)
