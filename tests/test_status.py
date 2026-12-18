"""RF05 / RN09 — alteração de status e ciclo de vida (casos CT-151 a CT-173).

Transição de estados. Permitidas (200): AGENDADA->EM_TRANSITO, AGENDADA->CANCELADA,
EM_TRANSITO->ENTREGUE. As outras 13 das 16 combinações (inclusive para o mesmo
status) devem retornar 409.
"""
import pytest

from auxiliares import (
    URL_VIAGENS,
    alterar_status,
    assert_422_no_campo,
    assert_formato_de_erro,
    criar_viagem,
    levar_ao_estado,
)

ESTADOS = ["AGENDADA", "EM_TRANSITO", "ENTREGUE", "CANCELADA"]
PERMITIDAS = {("AGENDADA", "EM_TRANSITO"), ("AGENDADA", "CANCELADA"), ("EM_TRANSITO", "ENTREGUE")}
NAO_PERMITIDAS = [(o, d) for o in ESTADOS for d in ESTADOS if (o, d) not in PERMITIDAS]
XF_DEF_15 = pytest.mark.xfail(reason="DEF-15: viagem EM_TRANSITO pode ser cancelada, mas só AGENDADA pode (RN09)")


@pytest.mark.parametrize("origem, destino", sorted(PERMITIDAS), ids=lambda x: str(x))
def test_transicao_permitida(client, origem, destino):
    viagem = criar_viagem(client)
    levar_ao_estado(client, viagem["id"], origem)
    r = alterar_status(client, viagem["id"], destino)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == destino


@pytest.mark.parametrize(
    "origem, destino",
    [
        pytest.param(o, d, id=f"{o}-{d}", marks=XF_DEF_15 if (o, d) == ("EM_TRANSITO", "CANCELADA") else [])
        for o, d in NAO_PERMITIDAS
    ],
)
def test_transicao_nao_permitida_retorna_409(client, origem, destino):
    viagem = criar_viagem(client)
    levar_ao_estado(client, viagem["id"], origem)
    r = alterar_status(client, viagem["id"], destino)
    assert r.status_code == 409, f"esperado 409, veio {r.status_code}: {r.text}"
    assert_formato_de_erro(r)


def test_ciclo_completo_agendada_em_transito_entregue(client):
    viagem = criar_viagem(client)
    assert alterar_status(client, viagem["id"], "EM_TRANSITO").status_code == 200
    assert alterar_status(client, viagem["id"], "ENTREGUE").status_code == 200
    assert client.get(f"{URL_VIAGENS}/{viagem['id']}").json()["status"] == "ENTREGUE"


def test_patch_retorna_a_viagem_atualizada(client):
    viagem = criar_viagem(client)
    r = alterar_status(client, viagem["id"], "EM_TRANSITO")
    assert r.status_code == 200
    assert r.json() == {**viagem, "status": "EM_TRANSITO"}


def test_transicao_rejeitada_nao_altera_o_status(client):
    viagem = criar_viagem(client)
    levar_ao_estado(client, viagem["id"], "ENTREGUE")
    assert alterar_status(client, viagem["id"], "AGENDADA").status_code == 409
    assert client.get(f"{URL_VIAGENS}/{viagem['id']}").json()["status"] == "ENTREGUE"


def test_patch_viagem_inexistente_retorna_404(client):
    assert alterar_status(client, 99999, "EM_TRANSITO").status_code == 404


@pytest.mark.xfail(reason="DEF-16: PATCH com status inexistente causa erro interno (500) em vez de 422 (RF05)")
def test_patch_status_inexistente_retorna_422(client_sem_excecoes):
    c = client_sem_excecoes
    viagem = criar_viagem(c)
    r = alterar_status(c, viagem["id"], "PERDIDA")
    assert_422_no_campo(r, "status")
    assert c.get(f"{URL_VIAGENS}/{viagem['id']}").json()["status"] == "AGENDADA"


def test_patch_sem_status_retorna_422(client):
    viagem = criar_viagem(client)
    r = client.patch(f"{URL_VIAGENS}/{viagem['id']}/status", json={})
    assert_422_no_campo(r, "status")


@pytest.mark.parametrize("id_", ["abc"])
def test_patch_id_malformado_nao_retorna_sucesso_nem_erro_de_servidor(client_sem_excecoes, id_):
    r = alterar_status(client_sem_excecoes, id_, "EM_TRANSITO")
    assert r.status_code in (404, 422), r.status_code
