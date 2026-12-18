"""RN08 — data de partida e fuso America/Recife (casos CT-095 a CT-110).

"Hoje" é a data corrente em Recife (UTC-3 fixo, premissa AMB-01). O relógio é
congelado em `app.relogio.agora_utc` pela fixture `congelar_relogio`; nenhum teste
depende do dia em que é executado.

Referência R0 = 2026-06-15T15:00Z (Recife: 15/06 12:00): ontem = 2026-06-14,
hoje+90 = 2026-09-13, hoje+91 = 2026-09-14.
"""
import pytest

from auxiliares import agendar, assert_422_no_campo, total_de_viagens

DEF_09 = "DEF-09: 'hoje' é calculado em UTC e não em America/Recife (RN08)"
DEF_10 = "DEF-10: data de partida em hoje + 90 dias é rejeitada, mas o limite é inclusivo (RN08)"


def test_data_partida_ontem_e_rejeitada(client):
    assert_422_no_campo(agendar(client, data_partida="2026-06-14"), "data_partida")
    assert total_de_viagens(client) == 0


def test_data_partida_hoje_e_aceita(client):
    assert agendar(client, data_partida="2026-06-15").status_code == 201


def test_data_partida_dentro_da_janela_e_aceita(client):
    r = agendar(client, data_partida="2026-06-25")
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2026-06-25"


@pytest.mark.xfail(reason=DEF_10)
def test_data_partida_hoje_mais_90_e_aceita(client):
    assert agendar(client, data_partida="2026-09-13").status_code == 201


def test_data_partida_hoje_mais_91_e_rejeitada(client):
    assert_422_no_campo(agendar(client, data_partida="2026-09-14"), "data_partida")


# ---- virada do dia: 02:30Z ainda é o dia anterior em Recife (hoje = 2026-06-14)
@pytest.mark.xfail(reason=DEF_09)
def test_virada_utc_dia_anterior_em_recife_aceita_a_data_local(client, congelar_relogio):
    congelar_relogio("2026-06-15T02:30:00+00:00")
    assert agendar(client, data_partida="2026-06-14").status_code == 201


def test_virada_utc_ontem_em_recife_e_rejeitada(client, congelar_relogio):
    congelar_relogio("2026-06-15T02:30:00+00:00")
    assert_422_no_campo(agendar(client, data_partida="2026-06-13"), "data_partida")


def test_virada_utc_hoje_mais_90_em_recife_e_aceita(client, congelar_relogio):
    congelar_relogio("2026-06-15T02:30:00+00:00")
    assert agendar(client, data_partida="2026-09-12").status_code == 201


def test_virada_utc_hoje_mais_91_em_recife_e_rejeitada(client, congelar_relogio):
    congelar_relogio("2026-06-15T02:30:00+00:00")
    assert_422_no_campo(agendar(client, data_partida="2026-09-13"), "data_partida")


@pytest.mark.xfail(reason=DEF_09)
def test_ultimo_segundo_do_dia_em_recife_aceita_a_data_local(client, congelar_relogio):
    congelar_relogio("2026-06-15T02:59:59+00:00")
    assert agendar(client, data_partida="2026-06-14").status_code == 201


# ---- 03:00Z em diante já é dia 15 em Recife
def test_primeiro_segundo_do_dia_em_recife_rejeita_o_dia_anterior(client, congelar_relogio):
    congelar_relogio("2026-06-15T03:00:00+00:00")
    assert_422_no_campo(agendar(client, data_partida="2026-06-14"), "data_partida")


def test_apos_a_virada_hoje_em_recife_e_aceito(client, congelar_relogio):
    congelar_relogio("2026-06-15T03:30:00+00:00")
    assert agendar(client, data_partida="2026-06-15").status_code == 201


@pytest.mark.xfail(reason=DEF_10)
def test_apos_a_virada_hoje_mais_90_e_aceito(client, congelar_relogio):
    congelar_relogio("2026-06-15T03:30:00+00:00")
    assert agendar(client, data_partida="2026-09-13").status_code == 201


def test_apos_a_virada_hoje_mais_91_e_rejeitada(client, congelar_relogio):
    congelar_relogio("2026-06-15T03:30:00+00:00")
    assert_422_no_campo(agendar(client, data_partida="2026-09-14"), "data_partida")


@pytest.mark.parametrize("valor", ["2026-02-30", "25/06/2026", "amanhã", ""], ids=["inexistente", "dd_mm_aaaa", "texto", "vazia"])
def test_data_partida_com_formato_invalido_e_rejeitada(client, valor):
    assert_422_no_campo(agendar(client, data_partida=valor), "data_partida")
