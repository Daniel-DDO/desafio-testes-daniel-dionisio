"""RF01 / RN04 / RN05 / RN06 / RN07 — cotação de frete (POST /api/v1/cotacoes).

Casos CT-001 a CT-061 de entrega/03_caso_de_testes.md.
Os valores esperados vêm do oráculo de `auxiliares.py` (Decimal, ROUND_HALF_UP),
nunca da resposta do sistema.
"""
import re

import pytest

from auxiliares import (
    AUSENTE,
    TIPOS,
    URL_VIAGENS,
    assert_422_no_campo,
    cotar,
    frete_esperado,
    pedagio_esperado,
    total_esperado,
)

TIPOS_VEICULO = list(TIPOS)


def _carga_max(tipo):
    return TIPOS[tipo]["carga_max"]


# ------------------------------------------------------ 1. peso x capacidade
@pytest.mark.parametrize(
    "tipo",
    [
        pytest.param(
            t,
            marks=pytest.mark.xfail(reason="DEF-01: peso igual à carga máxima do tipo é rejeitado (RN04)"),
        )
        for t in TIPOS_VEICULO
    ],
)
def test_peso_igual_a_carga_maxima_e_aceito(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, peso_carga_kg=_carga_max(tipo))
    assert r.status_code == 200, r.text


@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_peso_acima_da_carga_maxima_e_rejeitado(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, peso_carga_kg=_carga_max(tipo) + 1)
    assert_422_no_campo(r, "peso_carga_kg")


@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_peso_um_abaixo_da_carga_maxima_e_aceito(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, peso_carga_kg=_carga_max(tipo) - 1)
    assert r.status_code == 200, r.text


@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_peso_minimo_de_1kg_e_aceito(client, tipo):
    assert cotar(client, tipo_veiculo=tipo, peso_carga_kg=1).status_code == 200


@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_peso_zero_e_rejeitado(client, tipo):
    assert_422_no_campo(cotar(client, tipo_veiculo=tipo, peso_carga_kg=0), "peso_carga_kg")


def test_peso_negativo_e_rejeitado(client):
    assert_422_no_campo(cotar(client, tipo_veiculo="TOCO", peso_carga_kg=-1), "peso_carga_kg")


def test_capacidade_depende_do_tipo_de_veiculo(client):
    # 5000 kg excede a VUC (3000) e cabe no TRUCK (14000)
    assert_422_no_campo(cotar(client, tipo_veiculo="VUC", peso_carga_kg=5000), "peso_carga_kg")
    assert cotar(client, tipo_veiculo="TRUCK", peso_carga_kg=5000).status_code == 200


# ---------------------------------------------------------- 2. distância
@pytest.mark.parametrize("km", [1, 3000, 2999.9, 1.0, 3000.0, 1.5, 100.1], ids=str)
def test_distancia_valida_e_aceita(client, km):
    r = cotar(client, distancia_km=km)
    assert r.status_code == 200, r.text
    assert r.json()["distancia_km"] == km


@pytest.mark.parametrize("km", [0.9, 0, -5, 3000.1, 100.25, 100.05], ids=str)
def test_distancia_invalida_e_rejeitada(client, km):
    assert_422_no_campo(cotar(client, distancia_km=km), "distancia_km")


# ---------------------------------------------------- 3. praças de pedágio
def test_pracas_pedagio_zero_e_aceito(client):
    r = cotar(client, pracas_pedagio=0)
    assert r.status_code == 200
    assert r.json()["pedagio"] == "0.00"


def test_pracas_pedagio_omitido_assume_zero(client):
    r = cotar(client)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["pracas_pedagio"] == 0
    assert corpo["pedagio"] == "0.00"


def test_pracas_pedagio_cinquenta_e_aceito(client):
    r = cotar(client, tipo_veiculo="TOCO", pracas_pedagio=50)
    assert r.status_code == 200
    assert r.json()["pedagio"] == "740.00"  # 7,40 x 2 eixos x 50


@pytest.mark.parametrize("pracas", [51, -1], ids=str)
def test_pracas_pedagio_invalido_e_rejeitado(client, pracas):
    assert_422_no_campo(cotar(client, pracas_pedagio=pracas), "pracas_pedagio")


# ---------------------------------------------------- 4. tipo de veículo
@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_tipo_veiculo_valido_e_aceito(client, tipo):
    r = cotar(client, tipo_veiculo=tipo)
    assert r.status_code == 200, r.text
    assert r.json()["tipo_veiculo"] == tipo


@pytest.mark.parametrize("tipo", [""], ids=["vazio"])
def test_tipo_veiculo_invalido_e_rejeitado(client, tipo):
    assert_422_no_campo(cotar(client, tipo_veiculo=tipo), "tipo_veiculo")


@pytest.mark.parametrize("campo", ["tipo_veiculo", "distancia_km", "peso_carga_kg"])
def test_cotacao_campo_obrigatorio_ausente(client, campo):
    assert_422_no_campo(cotar(client, **{campo: AUSENTE}), campo)


# ------------------------------------------- 5. frete mínimo, pedágio, total
def test_frete_decisao_comum_abaixo_de_1000km(client):
    corpo = cotar(client, tipo_veiculo="VUC", distancia_km=100, carga_perigosa=False).json()
    assert (corpo["frete_minimo"], corpo["pedagio"], corpo["valor_total"]) == ("290.00", "0.00", "290.00")


@pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)")
def test_frete_decisao_perigosa_abaixo_de_1000km(client):
    # (2,10 x 100) x 1,2 + 80,00 = 332,00 — o acréscimo incide só sobre o componente de distância
    corpo = cotar(client, tipo_veiculo="VUC", distancia_km=100, carga_perigosa=True).json()
    assert corpo["frete_minimo"] == "332.00"
    assert corpo["valor_total"] == "332.00"


def test_frete_decisao_comum_a_partir_de_1000km(client):
    corpo = cotar(client, tipo_veiculo="VUC", distancia_km=1500, carga_perigosa=False).json()
    assert corpo["frete_minimo"] == "2907.00"  # (2,10 x 1500 + 80) x 0,9
    assert corpo["valor_total"] == "2907.00"


@pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)")
def test_frete_decisao_perigosa_a_partir_de_1000km(client):
    corpo = cotar(client, tipo_veiculo="VUC", distancia_km=1500, carga_perigosa=True).json()
    assert corpo["frete_minimo"] == "3474.00"  # (2,10 x 1500 x 1,2 + 80) x 0,9
    assert corpo["valor_total"] == "3474.00"


# Limiar do desconto (RN06.4): 999,9 / 1000 / 1000,1 km, VUC
@pytest.mark.parametrize(
    "km, perigosa, esperado",
    [
        pytest.param(999.9, False, "2179.79", id="999.9-comum"),
        pytest.param(
            1000, False, "1962.00", id="1000-comum",
            marks=pytest.mark.xfail(reason="DEF-03: desconto de 10% não é aplicado em exatamente 1000 km (RN06)"),
        ),
        pytest.param(1000.1, False, "1962.19", id="1000.1-comum"),
        pytest.param(
            999.9, True, "2599.75", id="999.9-perigosa",
            marks=pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)"),
        ),
        pytest.param(
            1000, True, "2340.00", id="1000-perigosa",
            marks=pytest.mark.xfail(
                reason="DEF-02, DEF-03: acréscimo sobre carga e descarga e desconto ausente em 1000 km (RN06)"
            ),
        ),
        pytest.param(
            1000.1, True, "2340.23", id="1000.1-perigosa",
            marks=pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)"),
        ),
    ],
)
def test_frete_limiar_desconto(client, km, perigosa, esperado):
    r = cotar(client, tipo_veiculo="VUC", distancia_km=km, carga_perigosa=perigosa)
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == esperado


@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_frete_por_tipo_comum_100km(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, distancia_km=100)
    assert r.json()["frete_minimo"] == frete_esperado(tipo, 100)


@pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)")
@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_frete_por_tipo_perigosa_100km(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, distancia_km=100, carga_perigosa=True)
    assert r.json()["frete_minimo"] == frete_esperado(tipo, 100, perigosa=True)


@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_frete_por_tipo_comum_1500km(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, distancia_km=1500)
    assert r.json()["frete_minimo"] == frete_esperado(tipo, 1500)


@pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)")
@pytest.mark.parametrize("tipo", TIPOS_VEICULO)
def test_frete_por_tipo_perigosa_1500km(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, distancia_km=1500, carga_perigosa=True)
    assert r.json()["frete_minimo"] == frete_esperado(tipo, 1500, perigosa=True)


def test_frete_distancia_minima(client):
    assert cotar(client, tipo_veiculo="VUC", distancia_km=1).json()["frete_minimo"] == "82.10"  # 2,10 + 80


@pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)")
def test_frete_distancia_maxima_perigosa(client):
    r = cotar(client, tipo_veiculo="BITREM", distancia_km=3000, carga_perigosa=True, peso_carga_kg=40000)
    assert r.json()["frete_minimo"] == "20394.00"  # (6,20 x 3000 x 1,2 + 340) x 0,9


def test_frete_distancia_maxima_comum(client):
    r = cotar(client, tipo_veiculo="BITREM", distancia_km=3000, peso_carga_kg=40000)
    assert r.json()["frete_minimo"] == "17046.00"


# Arredondamento "meio para cima" (RN06.5): valores exatos terminam em ...5 no 3º decimal
@pytest.mark.parametrize(
    "tipo, km, esperado",
    [
        pytest.param(
            "VUC", 1007.5, "1976.18", id="VUC-1007.5",
            marks=pytest.mark.xfail(reason="DEF-04: arredondamento não é 'meio para cima' (usa float e round)"),
        ),
        pytest.param("VUC", 1000.5, "1962.95", id="VUC-1000.5"),
        pytest.param("TRUCK", 1000.1, "3312.32", id="TRUCK-1000.1"),
        pytest.param("CARRETA", 1000.5, "4646.21", id="CARRETA-1000.5"),
    ],
)
def test_frete_arredondamento_meio_para_cima(client, tipo, km, esperado):
    assert frete_esperado(tipo, km) == esperado  # confere o oráculo antes de confiar nele
    r = cotar(client, tipo_veiculo=tipo, distancia_km=km, peso_carga_kg=1000)
    assert r.json()["frete_minimo"] == esperado


@pytest.mark.parametrize(
    "tipo",
    [
        pytest.param(
            t,
            marks=pytest.mark.xfail(reason="DEF-05: pedágio do BITREM usa 6 eixos em vez de 7 (RN04/RN07)")
            if t == "BITREM" else [],
        )
        for t in TIPOS_VEICULO
    ],
)
def test_pedagio_uma_praca_por_tipo(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, pracas_pedagio=1)
    assert r.json()["pedagio"] == pedagio_esperado(tipo, 1)  # 7,40 x eixos


@pytest.mark.parametrize(
    "tipo",
    [
        pytest.param(
            t,
            marks=pytest.mark.xfail(reason="DEF-05: pedágio do BITREM usa 6 eixos em vez de 7 (RN04/RN07)")
            if t == "BITREM" else [],
        )
        for t in TIPOS_VEICULO
    ],
)
def test_pedagio_cinquenta_pracas_por_tipo(client, tipo):
    r = cotar(client, tipo_veiculo=tipo, pracas_pedagio=50)
    assert r.json()["pedagio"] == pedagio_esperado(tipo, 50)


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
def test_valor_total_e_frete_mais_pedagio(client, perigosa):
    r = cotar(client, tipo_veiculo="CARRETA", distancia_km=1500, peso_carga_kg=20000,
              carga_perigosa=perigosa, pracas_pedagio=3)
    corpo = r.json()
    assert corpo["frete_minimo"] == frete_esperado("CARRETA", 1500, perigosa)
    assert corpo["pedagio"] == pedagio_esperado("CARRETA", 3)  # 111,00
    assert corpo["valor_total"] == total_esperado("CARRETA", 1500, perigosa, 3)


def test_valores_monetarios_sao_strings_com_duas_casas(client):
    for km, pracas in [(1, 0), (100, 2), (1007.5, 3), (3000, 50)]:
        corpo = cotar(client, distancia_km=km, pracas_pedagio=pracas).json()
        for campo in ("frete_minimo", "pedagio", "valor_total"):
            assert isinstance(corpo[campo], str), campo
            assert re.fullmatch(r"\d+\.\d{2}", corpo[campo]), f"{campo}={corpo[campo]!r}"


def test_cotacao_resposta_contem_todos_os_campos(client):
    corpo = cotar(client).json()
    for campo in ("tipo_veiculo", "distancia_km", "carga_perigosa", "pracas_pedagio",
                  "frete_minimo", "pedagio", "valor_total"):
        assert campo in corpo, campo
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == 0


def test_cotacao_nao_cria_viagem(client):
    assert cotar(client, pracas_pedagio=2).status_code == 200
    r = client.get(URL_VIAGENS)
    assert r.status_code == 200
    assert r.json()["total_itens"] == 0
