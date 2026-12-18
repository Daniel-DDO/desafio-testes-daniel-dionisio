"""Seções 2 e 5 (formato de erro, validação) e RF06 (rotas de apoio): CT-182 a CT-191."""
import pytest

from auxiliares import (
    CABECALHO_JSON,
    URL_COTACOES,
    URL_VIAGENS,
    PREFIXO,
    agendar,
    alterar_status,
    assert_formato_de_erro,
    cotar,
    criar_varias,
    criar_viagem,
    levar_ao_estado,
    listar,
    total_de_viagens,
)

RESET = f"{PREFIXO}/_teste/reset"


# -------------------------------------------------------- formato de erro (S2)
def test_formato_de_erro_422_de_corpo(client):
    r = cotar(client, tipo_veiculo="MOTO")
    assert r.status_code == 422
    assert_formato_de_erro(r)


def test_formato_de_erro_422_de_parametro_de_url(client):
    r = listar(client, tamanho=0)
    assert r.status_code == 422
    assert_formato_de_erro(r)


@pytest.mark.xfail(reason="DEF-17: resposta 404 não segue o formato padrão {'erros': [...]} (Seção 2)")
@pytest.mark.parametrize("rota", ["GET", "PATCH"])
def test_formato_de_erro_404(client, rota):
    if rota == "GET":
        r = client.get(f"{URL_VIAGENS}/99999")
    else:
        r = alterar_status(client, 99999, "EM_TRANSITO")
    assert r.status_code == 404
    assert_formato_de_erro(r)


def test_formato_de_erro_409_de_transicao(client):
    v = criar_viagem(client)
    levar_ao_estado(client, v["id"], "ENTREGUE")
    r = alterar_status(client, v["id"], "AGENDADA")
    assert r.status_code == 409
    assert_formato_de_erro(r)


def test_formato_de_erro_409_de_conflito_de_motorista(client):
    criar_viagem(client)
    r = agendar(client)
    assert r.status_code == 409
    assert_formato_de_erro(r)


# ------------------------------------------------------ entradas malformadas
CORPOS_MALFORMADOS = {
    "vazio": "{}",
    "lista": "[]",
    "nulo": "null",
    "tipo_errado": '{"tipo_veiculo": 5}',
    "json_truncado": '{"tipo_veiculo": "TOCO", ',
}


@pytest.mark.parametrize("url", [URL_COTACOES, URL_VIAGENS], ids=["cotacao", "viagem"])
@pytest.mark.parametrize("corpo", list(CORPOS_MALFORMADOS.values()), ids=list(CORPOS_MALFORMADOS))
def test_entrada_malformada_nunca_causa_erro_de_servidor(client_sem_excecoes, url, corpo):
    r = client_sem_excecoes.post(url, content=corpo, headers=CABECALHO_JSON)
    assert r.status_code == 422, f"esperado 422, veio {r.status_code}"
    assert_formato_de_erro(r)


# ----------------------------------------------------------- rotas de apoio
def test_reset_apaga_todas_as_viagens(client):
    criar_varias(client, 2)
    assert total_de_viagens(client) == 2
    r = client.post(RESET)
    assert r.status_code == 204
    assert r.content in (b"", None)
    assert total_de_viagens(client) == 0


def test_reset_sem_viagens_retorna_204(client):
    assert client.post(RESET).status_code == 204


def test_viagem_nao_existe_apos_o_reset(client):
    v = criar_viagem(client)
    assert client.post(RESET).status_code == 204
    assert client.get(f"{URL_VIAGENS}/{v['id']}").status_code == 404
