"""RF03 e RF04 — consulta, listagem, paginação, ordenação e filtros (casos CT-127 a CT-150)."""
import pytest

from auxiliares import (
    URL_VIAGENS,
    alterar_status,
    assert_422_no_campo,
    cpf_unico,
    criar_varias,
    criar_viagem,
    levar_ao_estado,
    listar,
)


# ------------------------------------------------------- 12. consulta (RF03)
def test_consultar_viagem_existente_retorna_200(client):
    criada = criar_viagem(client)
    r = client.get(f"{URL_VIAGENS}/{criada['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == criada["id"]
    assert r.json()["placa"] == "ABC1D23"


def test_consultar_viagem_inexistente_retorna_404(client):
    assert client.get(f"{URL_VIAGENS}/99999").status_code == 404


@pytest.mark.parametrize("id_", ["abc", "0", "-1", "1.5"])
def test_consultar_id_malformado_nao_retorna_sucesso_nem_erro_de_servidor(client_sem_excecoes, id_):
    r = client_sem_excecoes.get(f"{URL_VIAGENS}/{id_}")
    assert r.status_code in (404, 422), r.status_code


# ------------------------------------------------------- 13. listagem (RF04)
def test_listagem_vazia(client):
    r = listar(client)
    assert r.status_code == 200
    assert r.json() == {"itens": [], "pagina": 1, "tamanho": 10, "total_itens": 0, "total_paginas": 0}


def test_listagem_usa_pagina_1_e_tamanho_10_por_padrao(client):
    criar_varias(client, 3)
    corpo = listar(client).json()
    assert len(corpo["itens"]) == 3
    assert (corpo["pagina"], corpo["tamanho"], corpo["total_itens"]) == (1, 10, 3)


@pytest.mark.parametrize(
    "quantidade, tamanho, esperado",
    [
        pytest.param(1, 10, 1, id="1-10-1",
                     marks=pytest.mark.xfail(reason="DEF-12: total_paginas usa divisão inteira (arredonda para baixo) em vez de teto (RF04)")),
        pytest.param(10, 10, 1, id="10-10-1"),
        pytest.param(11, 10, 2, id="11-10-2",
                     marks=pytest.mark.xfail(reason="DEF-12: total_paginas usa divisão inteira (arredonda para baixo) em vez de teto (RF04)")),
        pytest.param(20, 10, 2, id="20-10-2"),
        pytest.param(23, 10, 3, id="23-10-3",
                     marks=pytest.mark.xfail(reason="DEF-12: total_paginas usa divisão inteira (arredonda para baixo) em vez de teto (RF04)")),
        pytest.param(3, 1, 3, id="3-1-3"),
        pytest.param(23, 50, 1, id="23-50-1",
                     marks=pytest.mark.xfail(reason="DEF-12: total_paginas usa divisão inteira (arredonda para baixo) em vez de teto (RF04)")),
    ],
)
def test_total_de_paginas(client, quantidade, tamanho, esperado):
    criar_varias(client, quantidade)
    corpo = listar(client, tamanho=tamanho).json()
    assert corpo["total_itens"] == quantidade
    assert corpo["total_paginas"] == esperado  # ceil(total_itens / tamanho)


def test_paginas_intermediaria_e_final(client):
    viagens = criar_varias(client, 23)
    ids = [v["id"] for v in viagens]  # mesma data de partida: a ordem é pelo id
    pag1 = [i["id"] for i in listar(client, tamanho=10, pagina=1).json()["itens"]]
    pag2 = [i["id"] for i in listar(client, tamanho=10, pagina=2).json()["itens"]]
    pag3 = [i["id"] for i in listar(client, tamanho=10, pagina=3).json()["itens"]]
    assert (len(pag1), len(pag2), len(pag3)) == (10, 10, 3)
    assert pag1 + pag2 + pag3 == ids  # sem repetição nem omissão, em ordem


def test_pagina_alem_do_total_retorna_lista_vazia(client):
    criar_varias(client, 23)
    r = listar(client, tamanho=10, pagina=5)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["itens"] == []
    assert corpo["total_itens"] == 23
    assert corpo["pagina"] == 5


def test_listagem_com_tamanho_maximo_50(client):
    criar_varias(client, 23)
    corpo = listar(client, tamanho=50).json()
    assert len(corpo["itens"]) == 23
    assert corpo["tamanho"] == 50


@pytest.mark.parametrize("tamanho", [0, 51], ids=str)
def test_tamanho_fora_da_faixa_e_rejeitado(client, tamanho):
    assert_422_no_campo(listar(client, tamanho=tamanho), "tamanho")


@pytest.mark.parametrize("pagina", [0, -1], ids=str)
def test_pagina_menor_que_1_e_rejeitada(client, pagina):
    assert_422_no_campo(listar(client, pagina=pagina), "pagina")


@pytest.mark.parametrize("params", [{"pagina": "abc"}, {"tamanho": "abc"}], ids=["pagina", "tamanho"])
def test_pagina_e_tamanho_nao_numericos_sao_rejeitados(client, params):
    assert listar(client, **params).status_code == 422


def _ids(resposta):
    return [i["id"] for i in resposta.json()["itens"]]


def test_listagem_ordenada_por_data_partida_crescente(client):
    # datas (em relação a hoje = 2026-06-15): id1 = +5, id2 = +1, id3 = +3
    v1 = criar_viagem(client, motorista_cpf=cpf_unico(0), data_partida="2026-06-20")
    v2 = criar_viagem(client, motorista_cpf=cpf_unico(1), data_partida="2026-06-16")
    v3 = criar_viagem(client, motorista_cpf=cpf_unico(2), data_partida="2026-06-18")
    assert _ids(listar(client)) == [v2["id"], v3["id"], v1["id"]]


def test_listagem_desempata_por_id_crescente(client):
    v1 = criar_viagem(client, motorista_cpf=cpf_unico(0), data_partida="2026-06-20")
    v2 = criar_viagem(client, motorista_cpf=cpf_unico(1), data_partida="2026-06-16")
    v3 = criar_viagem(client, motorista_cpf=cpf_unico(2), data_partida="2026-06-20")
    v4 = criar_viagem(client, motorista_cpf=cpf_unico(3), data_partida="2026-06-16")
    assert _ids(listar(client)) == [v2["id"], v4["id"], v1["id"], v3["id"]]


def test_filtro_por_status(client):
    v1, v2, v3 = criar_varias(client, 3)
    levar_ao_estado(client, v2["id"], "EM_TRANSITO")
    levar_ao_estado(client, v3["id"], "CANCELADA")
    r = listar(client, status="EM_TRANSITO")
    assert r.status_code == 200
    assert _ids(r) == [v2["id"]]
    assert r.json()["total_itens"] == 1


def test_status_inexistente_no_filtro_e_rejeitado(client):
    assert_422_no_campo(listar(client, status="XYZ"), "status")


@pytest.mark.parametrize(
    "filtro",
    [
        pytest.param(
            "ABC-1234", id="hifen",
            marks=pytest.mark.xfail(reason="DEF-13: o filtro 'placa' não normaliza a placa informada (RF04/RN01)"),
        ),
        pytest.param(
            " abc-1234 ", id="tudo_junto",
            marks=pytest.mark.xfail(
                reason="DEF-13, DEF-06: o filtro 'placa' não normaliza a placa informada, e a normalização não converte para maiúsculas (RF04/RN01)"
            ),
        ),
    ],
)
def test_filtro_por_placa_normaliza_a_placa(client, filtro):
    criada = criar_viagem(client, placa="ABC1234")
    r = listar(client, placa=filtro)
    assert r.status_code == 200
    assert _ids(r) == [criada["id"]]


def test_filtro_por_placa_com_a_placa_ja_normalizada(client):
    criada = criar_viagem(client, placa="ABC1234")
    criar_viagem(client, placa="XYZ9A99", motorista_cpf=cpf_unico(1))
    assert _ids(listar(client, placa="ABC1234")) == [criada["id"]]


def test_filtro_por_placa_sem_correspondencia_retorna_lista_vazia(client):
    criar_viagem(client, placa="ABC1234")
    r = listar(client, placa="ZZZ9999")
    assert r.status_code == 200
    corpo = r.json()
    assert (corpo["itens"], corpo["total_itens"], corpo["total_paginas"]) == ([], 0, 0)


def test_filtros_combinados_usam_e(client):
    v1 = criar_viagem(client, placa="ABC1234", motorista_cpf=cpf_unico(0))
    v2 = criar_viagem(client, placa="ABC1234", motorista_cpf=cpf_unico(1))
    criar_viagem(client, placa="XYZ9A99", motorista_cpf=cpf_unico(2))
    assert alterar_status(client, v2["id"], "CANCELADA").status_code == 200
    r = listar(client, placa="ABC1234", status="AGENDADA")
    assert _ids(r) == [v1["id"]]
    assert r.json()["total_itens"] == 1
