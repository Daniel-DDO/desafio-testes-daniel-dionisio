"""Funções de apoio da suíte: oráculo de cálculo, geração de CPF e montagem de requisições.

O oráculo abaixo é INDEPENDENTE do sistema: as tabelas foram copiadas da
especificação (RN04, RN06, RN07) e a aritmética usa `decimal.Decimal` com
`ROUND_HALF_UP`. Nenhum valor esperado é obtido de `app/`.
"""
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

# Sentinela: campo omitido do corpo da requisição.
AUSENTE = object()

# Instante de referência dos testes (R0). Em Recife (UTC-3) é 2026-06-15, 12:00.
R0 = datetime(2026, 6, 15, 15, 0, tzinfo=timezone.utc)
HOJE_R0 = date(2026, 6, 15)
DATA_PARTIDA_BASE = "2026-06-25"  # hoje + 10 em R0

PREFIXO = "/api/v1"
URL_COTACOES = f"{PREFIXO}/cotacoes"
URL_VIAGENS = f"{PREFIXO}/viagens"
CABECALHO_JSON = {"Content-Type": "application/json"}

# Tabela da RN04 (especificação, seção 4). Não importar app.config.
TIPOS = {
    "VUC": {"eixos": 2, "carga_max": 3000, "custo_km": "2.10", "carga_descarga": "80.00"},
    "TOCO": {"eixos": 2, "carga_max": 6000, "custo_km": "2.80", "carga_descarga": "120.00"},
    "TRUCK": {"eixos": 3, "carga_max": 14000, "custo_km": "3.50", "carga_descarga": "180.00"},
    "CARRETA": {"eixos": 5, "carga_max": 33000, "custo_km": "4.90", "carga_descarga": "260.00"},
    "BITREM": {"eixos": 7, "carga_max": 45000, "custo_km": "6.20", "carga_descarga": "340.00"},
}
TARIFA_PEDAGIO_POR_EIXO = Decimal("7.40")

CPF_A = "529.982.247-25"


# ----------------------------------------------------------------- oráculo
def _arredondar(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def frete_esperado(tipo: str, km, perigosa: bool = False) -> str:
    """RN06: distância (+20% se perigosa) + carga/descarga; 10% off a partir de 1000 km."""
    t = TIPOS[tipo]
    km = Decimal(str(km))
    componente_distancia = Decimal(t["custo_km"]) * km
    if perigosa:
        componente_distancia *= Decimal("1.2")
    frete = componente_distancia + Decimal(t["carga_descarga"])
    if km >= 1000:
        frete *= Decimal("0.9")
    return f"{_arredondar(frete):.2f}"


def pedagio_esperado(tipo: str, pracas: int) -> str:
    """RN07: R$ 7,40 x eixos do veículo (RN04) x praças."""
    return f"{_arredondar(TARIFA_PEDAGIO_POR_EIXO * TIPOS[tipo]['eixos'] * pracas):.2f}"


def total_esperado(tipo: str, km, perigosa: bool = False, pracas: int = 0) -> str:
    total = Decimal(frete_esperado(tipo, km, perigosa)) + Decimal(pedagio_esperado(tipo, pracas))
    return f"{_arredondar(total):.2f}"


# --------------------------------------------------------------------- CPF
def _digito_verificador(base: str) -> int:
    """Módulo 11 da Receita Federal: resto < 2 -> 0; senão 11 - resto."""
    pesos = range(len(base) + 1, 1, -1)
    resto = sum(int(d) * p for d, p in zip(base, pesos)) % 11
    return 0 if resto < 2 else 11 - resto


def cpf_com_digitos(base9: str) -> str:
    """CPF válido (só dígitos) a partir dos 9 primeiros dígitos."""
    d1 = _digito_verificador(base9)
    d2 = _digito_verificador(base9 + str(d1))
    return f"{base9}{d1}{d2}"


def formatar_cpf(cpf11: str) -> str:
    return f"{cpf11[:3]}.{cpf11[3:6]}.{cpf11[6:9]}-{cpf11[9:]}"


def _cpfs_sem_digito_zero():
    """Gera, em ordem, CPFs válidos cujos dois dígitos verificadores são diferentes de 0.

    Esses CPFs são os "neutros" da suíte: os casos em que o dígito verificador é 0
    ficam só nos testes de RN02, para que os demais testes não dependam deles.
    """
    base = 100_000_000
    while True:
        cpf = cpf_com_digitos(f"{base:09d}")
        if cpf[9] != "0" and cpf[10] != "0":
            yield cpf
        base += 1


_GERADOR_CPF = _cpfs_sem_digito_zero()
_CPFS_GERADOS: list[str] = []


def cpf_unico(n: int) -> str:
    """CPF válido, sem pontuação, distinto para cada `n` (determinístico)."""
    while len(_CPFS_GERADOS) <= n:
        _CPFS_GERADOS.append(next(_GERADOR_CPF))
    return _CPFS_GERADOS[n]


# ---------------------------------------------------------------- payloads
def _montar(base: dict, campos: dict) -> dict:
    corpo = {**base, **campos}
    return {k: v for k, v in corpo.items() if v is not AUSENTE}


def payload_cotacao(**campos) -> dict:
    """COT: TOCO, 100 km, 1000 kg. Passe AUSENTE para omitir um campo."""
    base = {"tipo_veiculo": "TOCO", "distancia_km": 100, "peso_carga_kg": 1000}
    return _montar(base, campos)


def payload_viagem(**campos) -> dict:
    """VIA: payload de COT + dados de agendamento (Recife -> Olinda, partida em 2026-06-25)."""
    base = {
        **payload_cotacao(),
        "placa": "ABC1D23",
        "motorista_nome": "Carlos Souza",
        "motorista_cpf": CPF_A,
        "origem": "Recife",
        "destino": "Olinda",
        "data_partida": DATA_PARTIDA_BASE,
    }
    return _montar(base, campos)


# --------------------------------------------------------------- chamadas
def cotar(client, **campos):
    return client.post(URL_COTACOES, json=payload_cotacao(**campos))


def agendar(client, **campos):
    return client.post(URL_VIAGENS, json=payload_viagem(**campos))


def criar_viagem(client, **campos) -> dict:
    """Agenda uma viagem exigindo 201 e devolve o corpo."""
    r = agendar(client, **campos)
    assert r.status_code == 201, f"massa de teste rejeitada: {r.status_code} {r.text}"
    return r.json()


def criar_varias(client, quantidade: int, **campos) -> list[dict]:
    """Cria `quantidade` viagens com CPFs distintos (evita conflito de RN10)."""
    viagens = []
    for i in range(quantidade):
        dados = {"motorista_cpf": cpf_unico(i), **campos}
        viagens.append(criar_viagem(client, **dados))
    return viagens


def alterar_status(client, viagem_id, status):
    return client.patch(f"{URL_VIAGENS}/{viagem_id}/status", json={"status": status})


def levar_ao_estado(client, viagem_id: int, estado: str) -> None:
    """Leva uma viagem AGENDADA ao estado pedido usando só transições permitidas."""
    caminhos = {
        "AGENDADA": [],
        "EM_TRANSITO": ["EM_TRANSITO"],
        "ENTREGUE": ["EM_TRANSITO", "ENTREGUE"],
        "CANCELADA": ["CANCELADA"],
    }
    for passo in caminhos[estado]:
        r = alterar_status(client, viagem_id, passo)
        assert r.status_code == 200, f"preparação falhou em {passo}: {r.status_code} {r.text}"


def listar(client, **params):
    return client.get(URL_VIAGENS, params=params)


def total_de_viagens(client) -> int:
    return listar(client).json()["total_itens"]


# ------------------------------------------------------------- verificações
def campos_com_erro(resposta) -> list[str]:
    return [e["campo"] for e in resposta.json()["erros"]]


def assert_formato_de_erro(resposta) -> None:
    """Seção 2: {"erros": [{"campo": <texto>, "mensagem": <texto>}, ...]}. Não confere o texto."""
    corpo = resposta.json()
    assert isinstance(corpo, dict) and "erros" in corpo, f"fora do formato padrão: {corpo}"
    assert isinstance(corpo["erros"], list) and corpo["erros"], "lista 'erros' vazia"
    for item in corpo["erros"]:
        assert isinstance(item.get("campo"), str), f"'campo' ausente ou não é texto: {item}"
        assert isinstance(item.get("mensagem"), str) and item["mensagem"], f"'mensagem' ausente: {item}"


def assert_422_no_campo(resposta, campo: str) -> None:
    assert resposta.status_code == 422, f"esperado 422, veio {resposta.status_code}: {resposta.text}"
    assert campo in campos_com_erro(resposta), f"campo '{campo}' não apontado: {resposta.json()}"
