"""RF02 / RN01 / RN02 / RN03 / RN11 / Seção 5 — agendamento de viagem (POST /api/v1/viagens).

Casos CT-008/009, CT-020/021, CT-027/028, CT-033, CT-062 a CT-094 e CT-111 a CT-126
de entrega/03_caso_de_testes.md.
"""
from datetime import datetime

import pytest

from auxiliares import (
    AUSENTE,
    CABECALHO_JSON,
    URL_COTACOES,
    URL_VIAGENS,
    agendar,
    assert_422_no_campo,
    campos_com_erro,
    cotar,
    cpf_com_digitos,
    cpf_unico,
    criar_viagem,
    frete_esperado,
    payload_viagem,
    pedagio_esperado,
    total_de_viagens,
    total_esperado,
)


def _nenhuma_viagem_criada(client):
    assert total_de_viagens(client) == 0


# ------------------------------------- RN04 / RN05 / RF01 também no agendamento
@pytest.mark.xfail(reason="DEF-01: peso igual à carga máxima do tipo é rejeitado (RN04)")
def test_viagem_peso_igual_a_carga_maxima_e_aceito(client):
    assert agendar(client, tipo_veiculo="CARRETA", peso_carga_kg=33000).status_code == 201


def test_viagem_peso_acima_da_carga_maxima_e_rejeitado(client):
    assert_422_no_campo(agendar(client, tipo_veiculo="CARRETA", peso_carga_kg=33001), "peso_carga_kg")
    _nenhuma_viagem_criada(client)


# ------------------------------------------------------------- 6. placa (RN01)
@pytest.mark.parametrize(
    "placa, esperada",
    [
        pytest.param("ABC1234", "ABC1234", id="antiga"),
        pytest.param("ABC1D23", "ABC1D23", id="mercosul"),
        pytest.param(
            "abc1d23", "ABC1D23", id="minuscula",
            marks=pytest.mark.xfail(reason="DEF-06: placa em minúsculas é rejeitada em vez de convertida para maiúsculas (RN01)"),
        ),
        pytest.param("ABC-1234", "ABC1234", id="hifen"),
        pytest.param("  ABC1234  ", "ABC1234", id="espacos_nas_pontas"),
        pytest.param(
            " abc-1d23 ", "ABC1D23", id="tudo_junto",
            marks=pytest.mark.xfail(reason="DEF-06: placa em minúsculas é rejeitada em vez de convertida para maiúsculas (RN01)"),
        ),
        pytest.param("ABC-1D23", "ABC1D23", id="mercosul_com_hifen"),
        pytest.param("AB-C1234", "ABC1234", id="hifen_fora_de_lugar"),
    ],
)
def test_placa_valida_e_normalizada(client, placa, esperada):
    r = agendar(client, placa=placa)
    assert r.status_code == 201, r.text
    assert r.json()["placa"] == esperada


@pytest.mark.parametrize(
    "placa",
    ["AB1234", "ABCD123", "ABC12345", "ABC12D3", "1234ABC", "ABC 1234", "", "ÁBC1234"],
    ids=["curta", "4_letras", "longa", "padrao_misto", "invertida", "espaco_no_meio", "vazia", "acento"],
)
def test_placa_invalida_e_rejeitada(client, placa):
    assert_422_no_campo(agendar(client, placa=placa), "placa")
    _nenhuma_viagem_criada(client)


# ------------------------------------------------------------- 7. CPF (RN02)
@pytest.mark.parametrize(
    "cpf, esperado",
    [
        pytest.param("52998224725", "52998224725", id="sem_pontuacao"),
        pytest.param("529.982.247-25", "52998224725", id="com_pontuacao"),
        pytest.param(
            "100.104.729-08", "10010472908", id="primeiro_digito_zero",
            marks=pytest.mark.xfail(reason="DEF-07: CPF válido com dígito verificador 0 é rejeitado (RN02)"),
        ),
        pytest.param(
            "100.209.458-50", "10020945850", id="segundo_digito_zero",
            marks=pytest.mark.xfail(reason="DEF-07: CPF válido com dígito verificador 0 é rejeitado (RN02)"),
        ),
        pytest.param("000.007.919-70", "00000791970", id="zeros_a_esquerda"),
    ],
)
def test_cpf_valido_e_normalizado(client, cpf, esperado):
    # os CPFs acima foram conferidos com o oráculo independente de auxiliares.py
    assert cpf_com_digitos(esperado[:9]) == esperado
    r = agendar(client, motorista_cpf=cpf)
    assert r.status_code == 201, r.text
    assert r.json()["motorista_cpf"] == esperado


@pytest.mark.parametrize(
    "cpf",
    ["529.982.247-26", "529.982.247-35"],
    ids=["segundo_digito_errado", "primeiro_digito_errado"],
)
def test_cpf_invalido_e_rejeitado(client, cpf):
    assert_422_no_campo(agendar(client, motorista_cpf=cpf), "motorista_cpf")
    _nenhuma_viagem_criada(client)


@pytest.mark.xfail(reason="DEF-08: CPF com os 11 dígitos iguais é aceito (RN02)")
@pytest.mark.parametrize("cpf", ["111.111.111-11", "000.000.000-00"])
def test_cpf_com_digitos_iguais_e_rejeitado(client, cpf):
    assert_422_no_campo(agendar(client, motorista_cpf=cpf), "motorista_cpf")


@pytest.mark.parametrize("cpf", ["5299822472", "529982247250"], ids=["10_digitos", "12_digitos"])
def test_cpf_com_tamanho_errado_e_rejeitado(client, cpf):
    assert_422_no_campo(agendar(client, motorista_cpf=cpf), "motorista_cpf")


@pytest.mark.parametrize("cpf", ["abc.def.ghi-jk", ""], ids=["letras", "vazio"])
def test_cpf_nao_numerico_ou_vazio_e_rejeitado(client, cpf):
    assert_422_no_campo(agendar(client, motorista_cpf=cpf), "motorista_cpf")


# ------------------------------------------- 8. nome, origem e destino (RN03)
@pytest.mark.parametrize("tamanho", [1, 100], ids=str)
def test_nome_do_motorista_valido_e_aceito(client, tamanho):
    assert agendar(client, motorista_nome="A" * tamanho).status_code == 201


@pytest.mark.parametrize(
    "nome", ["A" * 101, "", "   "], ids=["101", "vazio", "so_espacos"],
)
def test_nome_do_motorista_invalido_e_rejeitado(client, nome):
    assert_422_no_campo(agendar(client, motorista_nome=nome), "motorista_nome")


def test_nome_do_motorista_espacos_nas_pontas_nao_contam(client):
    r = agendar(client, motorista_nome=" " + "A" * 100 + " ")  # 102 caracteres no total
    assert r.status_code == 201, r.text


def test_origem_vazia_e_rejeitada(client):
    assert_422_no_campo(agendar(client, origem=""), "origem")


def test_destino_vazio_e_rejeitado(client):
    assert_422_no_campo(agendar(client, destino=""), "destino")


@pytest.mark.parametrize(
    "origem, destino", [("Recife", "Recife"), ("Recife", "RECIFE")], ids=["identicos", "caixa_diferente"],
)
def test_origem_igual_ao_destino_e_rejeitada(client, origem, destino):
    r = agendar(client, origem=origem, destino=destino)
    assert r.status_code == 422
    assert set(campos_com_erro(r)) & {"origem", "destino"}
    _nenhuma_viagem_criada(client)


def test_origem_diferente_do_destino_e_aceita(client):
    assert agendar(client, origem="Recife", destino="Olinda").status_code == 201


# --------------------------------------------- 10. carga perigosa x MOPP (RN11)
def test_carga_perigosa_com_mopp_e_aceita(client):
    assert agendar(client, carga_perigosa=True, motorista_mopp=True).status_code == 201


def test_carga_perigosa_sem_mopp_e_rejeitada(client):
    r = agendar(client, carga_perigosa=True, motorista_mopp=False)
    assert r.status_code == 422
    assert set(campos_com_erro(r)) & {"motorista_mopp", "carga_perigosa"}
    _nenhuma_viagem_criada(client)


@pytest.mark.xfail(reason="DEF-11: carga perigosa com motorista_mopp omitido (padrão false) é aceita (RN11)")
def test_carga_perigosa_com_mopp_omitido_e_rejeitada(client):
    r = agendar(client, carga_perigosa=True, motorista_mopp=AUSENTE)
    assert r.status_code == 422, f"esperado 422, veio {r.status_code}: {r.text}"
    assert set(campos_com_erro(r)) & {"motorista_mopp", "carga_perigosa"}
    _nenhuma_viagem_criada(client)


def test_carga_comum_sem_mopp_e_aceita(client):
    assert agendar(client, carga_perigosa=False, motorista_mopp=False).status_code == 201


def test_carga_comum_com_mopp_e_aceita(client):
    assert agendar(client, carga_perigosa=False, motorista_mopp=True).status_code == 201


def test_carga_comum_com_mopp_omitido_e_aceita(client):
    assert agendar(client, carga_perigosa=False, motorista_mopp=AUSENTE).status_code == 201


# ------------------------- 11. dados devolvidos e validação geral (RF02, Seção 5)
def test_viagem_valida_retorna_201_com_todos_os_campos(client):
    enviado = payload_viagem()
    r = agendar(client)
    assert r.status_code == 201, r.text
    v = r.json()
    assert isinstance(v["id"], int)
    assert v["status"] == "AGENDADA"
    # campos enviados voltam com o mesmo valor (placa e CPF normalizados)
    assert v["tipo_veiculo"] == enviado["tipo_veiculo"]
    assert v["distancia_km"] == enviado["distancia_km"]
    assert v["peso_carga_kg"] == enviado["peso_carga_kg"]
    assert v["placa"] == "ABC1D23"
    assert v["motorista_nome"] == enviado["motorista_nome"]
    assert v["motorista_cpf"] == "52998224725"
    assert v["origem"] == enviado["origem"]
    assert v["destino"] == enviado["destino"]
    assert v["data_partida"] == enviado["data_partida"]
    # valores padrão
    assert v["carga_perigosa"] is False
    assert v["pracas_pedagio"] == 0
    assert v["motorista_mopp"] is False
    # valores financeiros do VIA base (TOCO, 100 km): 2,80 x 100 + 120 = 400,00
    assert (v["frete_minimo"], v["pedagio"], v["valor_total"]) == ("400.00", "0.00", "400.00")
    assert "criada_em" in v


@pytest.mark.parametrize(
    "perigosa",
    [
        pytest.param(False, id="comum"),
        pytest.param(
            True, id="perigosa",
            marks=pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)"),
        ),
    ],
)
def test_viagem_calcula_valores_como_a_cotacao(client, perigosa):
    campos = dict(tipo_veiculo="CARRETA", distancia_km=1500, peso_carga_kg=20000,
                  carga_perigosa=perigosa, motorista_mopp=True, pracas_pedagio=3)
    cotacao = cotar(client, **{k: v for k, v in campos.items() if k != "motorista_mopp"}).json()
    v = criar_viagem(client, **campos)
    assert v["frete_minimo"] == cotacao["frete_minimo"] == frete_esperado("CARRETA", 1500, perigosa)
    assert v["pedagio"] == cotacao["pedagio"] == pedagio_esperado("CARRETA", 3)
    assert v["valor_total"] == cotacao["valor_total"] == total_esperado("CARRETA", 1500, perigosa, 3)


def test_ids_de_viagens_consecutivas_sao_sequenciais(client):
    primeira = criar_viagem(client)
    segunda = criar_viagem(client, motorista_cpf=cpf_unico(1), data_partida="2026-06-26")
    assert segunda["id"] == primeira["id"] + 1


def test_viagem_criada_pode_ser_consultada_com_os_mesmos_dados(client):
    criada = criar_viagem(client)
    r = client.get(f"{URL_VIAGENS}/{criada['id']}")
    assert r.status_code == 200
    assert r.json() == criada


def test_criada_em_e_data_hora_iso_8601(client):
    criada_em = criar_viagem(client)["criada_em"]
    assert isinstance(criada_em, str)
    datetime.fromisoformat(criada_em)  # levanta ValueError se não for ISO 8601


CAMPOS_OBRIGATORIOS_VIAGEM = [
    "tipo_veiculo", "distancia_km", "peso_carga_kg", "placa", "motorista_nome",
    "motorista_cpf", "origem", "destino", "data_partida",
]


@pytest.mark.parametrize("campo", CAMPOS_OBRIGATORIOS_VIAGEM)
def test_viagem_campo_obrigatorio_ausente(client, campo):
    assert_422_no_campo(agendar(client, **{campo: AUSENTE}), campo)
    _nenhuma_viagem_criada(client)


def test_viagem_com_varios_campos_invalidos_lista_todos(client):
    r = agendar(client, placa="XX", motorista_cpf="123", peso_carga_kg=0)
    assert r.status_code == 422
    assert {"placa", "motorista_cpf", "peso_carga_kg"} <= set(campos_com_erro(r))


@pytest.mark.parametrize(
    "campo, valor",
    [
        ("distancia_km", "abc"),
        ("peso_carga_kg", 1500.5),
        ("carga_perigosa", "talvez"),
        ("pracas_pedagio", 1.5),
    ],
    ids=lambda x: str(x),
)
@pytest.mark.parametrize("rota", ["cotacao", "viagem"])
def test_tipo_incompativel_e_rejeitado(client, rota, campo, valor):
    if rota == "cotacao":
        r = cotar(client, **{campo: valor})
    else:
        r = agendar(client, **{campo: valor})
    assert_422_no_campo(r, campo)


def test_tipo_incompativel_em_motorista_mopp_e_rejeitado(client):
    assert_422_no_campo(agendar(client, motorista_mopp="talvez"), "motorista_mopp")


@pytest.mark.parametrize("url", [URL_COTACOES, URL_VIAGENS], ids=["cotacao", "viagem"])
def test_json_malformado_e_rejeitado(client_sem_excecoes, url):
    r = client_sem_excecoes.post(url, content="{", headers=CABECALHO_JSON)
    assert r.status_code == 422, r.status_code


# ----------------- RN04 / RN05 / RF01 no agendamento (mesmas regras da cotação)
def test_viagem_tipo_veiculo_invalido_e_rejeitado(client):
    assert_422_no_campo(agendar(client, tipo_veiculo="MOTO"), "tipo_veiculo")
    _nenhuma_viagem_criada(client)


def test_viagem_distancia_no_limite_superior_e_aceita(client):
    assert agendar(client, distancia_km=3000).status_code == 201


def test_viagem_distancia_acima_do_limite_e_rejeitada(client):
    assert_422_no_campo(agendar(client, distancia_km=3000.1), "distancia_km")
    _nenhuma_viagem_criada(client)


def test_viagem_pracas_pedagio_cinquenta_e_aceito(client):
    r = agendar(client, pracas_pedagio=50)
    assert r.status_code == 201
    assert r.json()["pedagio"] == "740.00"


def test_viagem_pracas_pedagio_cinquenta_e_um_e_rejeitado(client):
    assert_422_no_campo(agendar(client, pracas_pedagio=51), "pracas_pedagio")
    _nenhuma_viagem_criada(client)
