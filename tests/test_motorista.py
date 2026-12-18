"""RN10 — disponibilidade do motorista (casos CT-174 a CT-181).

Tabela de decisão: mesmo CPF (normalizado) x mesma data x status da viagem existente.
Ativas (bloqueiam): AGENDADA e EM_TRANSITO. Finais (não bloqueiam): ENTREGUE e CANCELADA.
V1 = viagem existente com CPF-A e data D = 2026-06-25.
"""
import pytest

from auxiliares import (
    agendar,
    assert_formato_de_erro,
    cpf_unico,
    criar_viagem,
    levar_ao_estado,
    total_de_viagens,
)


def test_motorista_com_viagem_agendada_na_mesma_data_retorna_409(client):
    criar_viagem(client)
    r = agendar(client)
    assert r.status_code == 409, r.text
    assert_formato_de_erro(r)
    assert total_de_viagens(client) == 1


@pytest.mark.xfail(reason="DEF-14: viagem EM_TRANSITO não bloqueia o motorista na mesma data (RN10)")
def test_motorista_com_viagem_em_transito_na_mesma_data_retorna_409(client):
    v1 = criar_viagem(client)
    levar_ao_estado(client, v1["id"], "EM_TRANSITO")
    r = agendar(client)
    assert r.status_code == 409, f"esperado 409, veio {r.status_code}: {r.text}"
    assert total_de_viagens(client) == 1


def test_motorista_com_viagem_entregue_na_mesma_data_e_aceito(client):
    v1 = criar_viagem(client)
    levar_ao_estado(client, v1["id"], "ENTREGUE")
    assert agendar(client).status_code == 201


def test_motorista_com_viagem_cancelada_na_mesma_data_e_aceito(client):
    v1 = criar_viagem(client)
    levar_ao_estado(client, v1["id"], "CANCELADA")
    assert agendar(client).status_code == 201


def test_mesmo_motorista_em_data_diferente_e_aceito(client):
    criar_viagem(client)
    assert agendar(client, data_partida="2026-06-26").status_code == 201


def test_motorista_diferente_na_mesma_data_e_aceito(client):
    criar_viagem(client)
    assert agendar(client, motorista_cpf=cpf_unico(1)).status_code == 201


def test_conflito_de_motorista_ignora_pontuacao_do_cpf(client):
    criar_viagem(client, motorista_cpf="529.982.247-25")  # com pontuação
    r = agendar(client, motorista_cpf="52998224725")  # sem pontuação: é o mesmo motorista
    assert r.status_code == 409, r.text


def test_validacao_422_tem_precedencia_sobre_conflito_409(client):
    criar_viagem(client)
    r = agendar(client, placa="XX")  # mesmo motorista e data, mas com placa inválida
    assert r.status_code == 422, r.text
