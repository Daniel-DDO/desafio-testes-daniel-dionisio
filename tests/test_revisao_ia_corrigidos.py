"""T6 — versões corrigidas dos testes de `revisao_ia/test_gerado_por_ia.py`.

Cada função mantém, no nome ou no comentário, o teste original que a originou.
Diferenças em relação ao original:
  - relógio congelado (fixture autouse do conftest) e datas derivadas de constantes fixas;
  - `client` com repositório vazio a cada teste (sem dependência de ordem);
  - valores esperados calculados pelo oráculo independente de `auxiliares.py`
    (nunca copiados da resposta do sistema);
  - asserções exatas (status e campo do erro), sem `in (200, 201, 422)` nem `try/except`;
  - nenhum mock da função sob teste.
Defeitos conhecidos ficam como `xfail` com o identificador do relatório 04_defeitos.md.
"""
import pytest

from auxiliares import (
    CPF_A,
    agendar,
    alterar_status,
    assert_422_no_campo,
    assert_formato_de_erro,
    campos_com_erro,
    cotar,
    criar_viagem,
    frete_esperado,
    levar_ao_estado,
    listar,
    total_de_viagens,
)


# --- origem: test_frete_carreta_carga_perigosa (esperava 900.00, valor errado: ver DEF-02)
@pytest.mark.xfail(reason="DEF-02: acréscimo de 20% da carga perigosa incide também sobre carga e descarga (RN06)")
def test_frete_carreta_carga_perigosa_100km(client):
    r = cotar(client, tipo_veiculo="CARRETA", distancia_km=100, peso_carga_kg=10000, carga_perigosa=True)
    assert r.status_code == 200, r.text
    # RN06: 4,90 x 100 = 490,00; +20% = 588,00; + 260,00 de carga/descarga = 848,00
    assert r.json()["frete_minimo"] == "848.00"
    assert r.json()["frete_minimo"] == frete_esperado("CARRETA", 100, perigosa=True)


def test_frete_carreta_carga_comum_100km(client):
    # controle sem o acréscimo: 490,00 + 260,00 = 750,00
    r = cotar(client, tipo_veiculo="CARRETA", distancia_km=100, peso_carga_kg=10000)
    assert r.status_code == 200, r.text
    assert r.json()["frete_minimo"] == "750.00"


# --- origem: test_criar_viagem (aceitava 200, 201 ou 422)
def test_criar_viagem_retorna_201_com_os_dados_e_valores_calculados(client):
    r = agendar(client, tipo_veiculo="CARRETA", distancia_km=500, peso_carga_kg=20000,
                placa="QWE4R56", motorista_nome="Carlos Souza", destino="Salvador")
    assert r.status_code == 201, r.text
    v = r.json()
    assert v["id"] == 1
    assert v["status"] == "AGENDADA"
    assert v["placa"] == "QWE4R56"
    assert v["motorista_cpf"] == "52998224725"
    assert v["data_partida"] == "2026-06-25"
    assert v["frete_minimo"] == frete_esperado("CARRETA", 500) == "2710.00"  # 4,90 x 500 + 260,00
    assert v["pedagio"] == "0.00"
    assert v["valor_total"] == "2710.00"


# --- origem: test_listar_viagens_retorna_a_viagem_criada (dependia do teste anterior)
def test_listar_retorna_a_viagem_criada_no_proprio_teste(client):
    viagem = criar_viagem(client)
    corpo = listar(client).json()
    assert corpo["total_itens"] == 1
    assert [i["id"] for i in corpo["itens"]] == [viagem["id"]]


def test_listar_sem_viagens_retorna_lista_vazia(client):
    corpo = listar(client).json()
    assert corpo["itens"] == [] and corpo["total_itens"] == 0


# --- origem: test_cancelar_viagem_em_transito (afirmava o oposto da RN09)
def test_cancelar_viagem_agendada_retorna_200(client):
    v = criar_viagem(client)
    r = alterar_status(client, v["id"], "CANCELADA")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "CANCELADA"


@pytest.mark.xfail(reason="DEF-15: viagem EM_TRANSITO pode ser cancelada, mas só AGENDADA pode (RN09)")
def test_cancelar_viagem_em_transito_retorna_409_e_mantem_o_status(client):
    v = criar_viagem(client)
    levar_ao_estado(client, v["id"], "EM_TRANSITO")
    r = alterar_status(client, v["id"], "CANCELADA")
    assert r.status_code == 409, r.text
    assert_formato_de_erro(r)
    assert client.get(f"/api/v1/viagens/{v['id']}").json()["status"] == "EM_TRANSITO"


# --- origem: test_placas_validas (nunca enviava a placa e engolia AssertionError)
@pytest.mark.parametrize(
    "enviada, armazenada",
    [
        pytest.param("ABC1234", "ABC1234", id="antiga"),
        pytest.param("ABC-1234", "ABC1234", id="antiga_com_hifen"),
        pytest.param("ABC1D23", "ABC1D23", id="mercosul"),
        pytest.param("abc1d23", "ABC1D23", id="mercosul_minuscula",
                     marks=pytest.mark.xfail(reason="DEF-06: placa em minúsculas é rejeitada em vez de convertida para maiúsculas (RN01)")),
    ],
)
def test_placa_valida_e_aceita_e_normalizada(client, enviada, armazenada):
    r = agendar(client, placa=enviada)
    assert r.status_code == 201, r.text
    assert r.json()["placa"] == armazenada


@pytest.mark.parametrize("placa", ["AB12345", "ABCD123", "ABC12345", "ABC1D2", ""],
                         ids=["2_letras", "4_letras", "5_digitos", "mercosul_curta", "vazia"])
def test_placa_invalida_e_rejeitada(client, placa):
    assert_422_no_campo(agendar(client, placa=placa), "placa")
    assert total_de_viagens(client) == 0


# --- origem: test_cpf_valido_e_aceito (mockava cpf_valido e usava asserção sempre verdadeira)
def test_cpf_valido_e_aceito_e_armazenado_so_com_digitos(client):
    r = agendar(client, motorista_cpf=CPF_A)  # 529.982.247-25
    assert r.status_code == 201, r.text
    assert r.json()["motorista_cpf"] == "52998224725"


def test_cpf_com_digitos_verificadores_errados_e_rejeitado(client):
    r = agendar(client, motorista_cpf="123.456.789-00")
    assert_422_no_campo(r, "motorista_cpf")
    assert campos_com_erro(r) == ["motorista_cpf"]
    assert total_de_viagens(client) == 0


# --- origem: test_peso_maximo_carreta (422 também por CPF e por data; não testava o limite)
@pytest.mark.parametrize(
    "peso, status",
    [
        pytest.param(33000, 201, id="no_limite_e_aceito",
                     marks=pytest.mark.xfail(reason="DEF-01: peso igual à carga máxima do tipo é rejeitado (RN04)")),
        pytest.param(33001, 422, id="acima_do_limite_e_rejeitado"),
    ],
)
def test_peso_na_fronteira_da_carreta(client, peso, status):
    r = agendar(client, tipo_veiculo="CARRETA", peso_carga_kg=peso)  # CPF e data válidos (CPF_A, hoje+10)
    assert r.status_code == status, r.text
    if status == 422:
        assert campos_com_erro(r) == ["peso_carga_kg"]  # único motivo da rejeição


# --- origem: test_tipo_veiculo_invalido (aceito; só reforçada a asserção)
def test_tipo_veiculo_invalido_retorna_422_so_no_campo_tipo_veiculo(client):
    r = cotar(client, tipo_veiculo="CAMINHONETE", distancia_km=10, peso_carga_kg=100)
    assert_422_no_campo(r, "tipo_veiculo")
    assert_formato_de_erro(r)
    assert campos_com_erro(r) == ["tipo_veiculo"]