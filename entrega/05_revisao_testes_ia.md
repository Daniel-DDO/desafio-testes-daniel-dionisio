# Revisão dos testes gerados por IA (`revisao_ia/test_gerado_por_ia.py`)

Os 8 testes passam (`pytest revisao_ia -v` → 8 passed), mas **passar não significa estar certo**: vários passam porque o sistema tem defeitos, ou passam por motivo errado, ou não conseguem falhar. As versões corrigidas estão em `tests/test_revisao_ia_corrigidos.py` (17 passed, 4 xfailed; suíte completa: 257 passed, 54 xfailed, nenhuma falha).

## Veredito

| # | Teste original | Decisão | Problema principal |
|---|---|---|---|
| 1 | `test_frete_carreta_carga_perigosa` | **Mudar** | Oráculo errado: o valor esperado (900.00) reproduz o DEF-02 |
| 2 | `test_criar_viagem` | **Mudar** | Asserção tautológica: aceita 200, 201 **ou 422** |
| 3 | `test_listar_viagens_retorna_a_viagem_criada` | **Mudar** | Isolamento: depende do teste 2 e do estado global |
| 4 | `test_cancelar_viagem_em_transito` | **Mudar (inverter)** | Oráculo errado: afirma o contrário da RN09 (DEF-15) |
| 5 | `test_placas_validas` | **Remover e reescrever** | Nunca envia a placa e engole `AssertionError`: não pode falhar |
| 6 | `test_cpf_valido_e_aceito` | **Remover e reescrever** | Mocka a função sob teste e usa asserção sempre verdadeira |
| 7 | `test_peso_maximo_carreta` | **Mudar** | Passa por motivo errado (CPF e data) e não testa o limite |
| 8 | `test_tipo_veiculo_invalido` | **Aceitar** (ajuste pequeno) | Correto; reforçar a asserção |

Nenhum dos 8 testes deve entrar como está.

## Problemas gerais (valem para o arquivo todo)

- **Isolamento:** `client = TestClient(app)` é global e nada limpa o repositório. O estado vaza entre testes (o teste 3 só passa porque o 2 rodou antes; o teste 4 usa outro CPF só para fugir do 409 da RN10, um acoplamento escondido). O repositório do projeto já oferece a fixture `client`, que zera os dados a cada teste. Evidência: rodando o teste 3 sozinho, ele **falha** (`pytest "revisao_ia/test_gerado_por_ia.py::test_listar_viagens_retorna_a_viagem_criada"` → 1 failed).
- **Determinismo:** `VIAGEM_BASE` usa `date.today()` no momento da importação, com o fuso da máquina, e não "hoje em America/Recife". O teste 7 fixa `"2026-12-20"`, que vira data passada. A suíte do projeto congela o relógio (`app.relogio.agora_utc`, ponto previsto na Seção 6 da especificação) e usa datas relativas a ele.
- **Oráculo:** dois testes (1 e 4) copiaram o comportamento atual do sistema como se fosse o esperado. O oráculo deve vir da especificação (RN06, RN09), calculado de forma independente (`auxiliares.py`), nunca da resposta da API.
- **Asserções:** `in (200, 201, 422)`, `try/except AssertionError: pass` e `!= 422 or ... not in ...` não verificam nada.
- **Escopo:** `revisao_ia/` não está em `testpaths` (`pytest.ini` aponta só para `tests`), então esses testes não rodam no `pytest` da raiz e não protegem nada hoje.

**Prova de que testes 1 e 4 travam defeitos:** apliquei, numa cópia descartável do projeto (o `app/` original não foi alterado), a correção de DEF-02 (acréscimo só sobre a distância) e de DEF-15 (retirar `CANCELADA` de `EM_TRANSITO`). Resultado de `pytest revisao_ia`: **2 failed, 6 passed**. `assert '848.00' == '900.00'` (teste 1) e `assert 409 == 200` (teste 4). Ou seja, ao consertar o sistema, esses testes passariam a acusar erro, e um desenvolvedor seria induzido a "consertar" o sistema de volta para o defeito.

---

## Teste 1 — `test_frete_carreta_carga_perigosa` → Mudar

```python
r = client.post("/api/v1/cotacoes", json={"tipo_veiculo": "CARRETA", "distancia_km": 100, "peso_carga_kg": 10000, "carga_perigosa": True})
assert r.json()["frete_minimo"] == "900.00"
```

- **Oráculo:** RN06: 4,90 × 100 = 490,00; +20% = 588,00; + 260,00 de carga e descarga = **848,00**. O 900,00 do teste é (490 + 260) × 1,2, ou seja, o acréscimo aplicado também sobre carga e descarga, que é exatamente o DEF-02. O teste só passa porque o sistema está errado.
- **Asserções:** confere só `frete_minimo`; não confere `pedagio` nem `valor_total`.
- **Como deve ficar:** esperado 848.00 (de preferência via `frete_esperado`), marcado `xfail` com "DEF-02" (a suíte usa `xfail_strict`, então o teste avisa quando o defeito for corrigido). Acrescentei um controle sem perigosa (`750.00`) que passa hoje e protege o cálculo-base.

## Teste 2 — `test_criar_viagem` → Mudar

```python
r = client.post("/api/v1/viagens", json=VIAGEM_BASE)
assert r.status_code in (200, 201, 422)
```

- **Asserções:** o teste aceita sucesso **e** rejeição, logo passa para qualquer comportamento (menos 5xx). A especificação diz **201** (RF02); 200 e 422 não são aceitáveis aqui.
- **Isolamento:** altera o estado global e o teste 3 depende disso.
- **Determinismo:** data de `date.today()` (ver problemas gerais).
- **Como deve ficar:** exigir 201 e conferir `id`, `status = AGENDADA`, placa e CPF normalizados, `data_partida`, e os valores financeiros contra o oráculo (CARRETA, 500 km: 4,90 × 500 + 260,00 = **2710.00**, pedágio 0.00, total 2710.00).

## Teste 3 — `test_listar_viagens_retorna_a_viagem_criada` → Mudar

```python
r = client.get("/api/v1/viagens")
assert r.json()["total_itens"] == 1
```

- **Isolamento:** o nome promete "a viagem criada", mas o teste não cria nada: depende da ordem de execução e de o teste 2 ter criado uma viagem. Sozinho, falha (evidência acima). Se o 2 rodasse com 422, falharia também.
- **Asserções:** `total_itens == 1` não prova que a viagem listada é a criada.
- **Como deve ficar:** criar a viagem dentro do teste (`criar_viagem`), conferir `total_itens == 1` e que o `id` do item é o da viagem criada; mais um caso de lista vazia.

## Teste 4 — `test_cancelar_viagem_em_transito` → Mudar (inverter)

```python
client.patch(.../status, json={"status": "EM_TRANSITO"})
r = client.patch(.../status, json={"status": "CANCELADA"})
assert r.status_code == 200 and r.json()["status"] == "CANCELADA"
```

- **Oráculo:** RN09: "só viagens `AGENDADA` podem ser canceladas"; qualquer outra transição é **409**. O teste afirma que cancelar uma viagem em trânsito funciona. É a regra ao contrário e trava o DEF-15.
- **Asserções:** o primeiro PATCH (para `EM_TRANSITO`) não tem asserção. Se ele falhasse, o segundo PATCH cancelaria uma viagem ainda `AGENDADA` (200 legítimo) e o teste passaria sem nunca ter exercitado o cenário do nome.
- **Isolamento:** usa outro CPF para evitar RN10, sem dizer por quê.
- **Como deve ficar:** dois testes. (a) Cancelar viagem `AGENDADA` → 200 e `CANCELADA` (passa hoje). (b) Levar a viagem a `EM_TRANSITO` com `levar_ao_estado` (que exige 200 na preparação), cancelar e esperar **409**, no formato padrão de erro, com o status mantido em `EM_TRANSITO`; marcado `xfail` "DEF-15".

## Teste 5 — `test_placas_validas` → Remover e reescrever

```python
for placa in ["ABC1234", "ABC1D23", "abc1d23", "AB12345"]:
    try:
        r = client.post("/api/v1/cotacoes", json={...sem placa...})
        assert r.status_code == 200
    except AssertionError:
        pass
```

- **Asserções / oráculo:** o laço **nunca usa a variável `placa`**; o POST vai para `/cotacoes`, que nem tem campo de placa. E o `except AssertionError: pass` engole qualquer falha. O teste **não pode falhar** (nem com `assert False`) e dá falsa sensação de cobertura de RN01. Além disso, a lista mistura placas válidas e inválidas (`AB12345` é inválida) sem separar o resultado esperado.
- **Como deve ficar:** dois testes parametrizados em `POST /viagens`. Válidas: `ABC1234`, `ABC-1234` (→ `ABC1234`), `ABC1D23` e `abc1d23` (→ `ABC1D23`, `xfail` "DEF-06") → 201 e placa normalizada. Inválidas: `AB12345`, `ABCD123`, `ABC12345`, `ABC1D2`, vazia → 422 no campo `placa` e nenhuma viagem criada.

## Teste 6 — `test_cpf_valido_e_aceito` → Remover e reescrever

```python
with patch("app.regras.cpf_valido", return_value=True):
    r = client.post(..., "motorista_cpf": "123.456.789-00")
assert r.status_code != 422 or "motorista_cpf" not in str(r.json())
```

- **Oráculo / isolamento:** o teste substitui por `True` a própria função que deveria validar. Ele não testa a RN02, testa o mock. O CPF `123.456.789-00` é **inválido** (sem o mock, o sistema responde 422 em `motorista_cpf`), o que contradiz o nome "válido".
- **Asserções:** `status != 422 or "motorista_cpf" not in ...` é quase sempre verdadeira: passa com 201, e também com 422 por qualquer outro campo.
- **Como deve ficar:** sem mock. CPF válido real (`529.982.247-25`) → 201 e CPF armazenado só com os dígitos (`52998224725`); e CPF com dígitos verificadores errados (`123.456.789-00`) → 422 apenas em `motorista_cpf`, sem viagem criada.

## Teste 7 — `test_peso_maximo_carreta` → Mudar

```python
r = client.post(..., {**VIAGEM_BASE, "peso_carga_kg": 33001, "motorista_cpf": "390.533.447-05", "data_partida": "2026-12-20"})
assert r.status_code == 422
```

- **Asserções:** só verifica 422, sem dizer **qual campo** falhou. Isso esconde dois outros motivos de rejeição neste mesmo corpo:
  - O CPF `390.533.447-05` é **válido** (confere com o oráculo: `39053344705`), mas o sistema o rejeita por causa do DEF-07 (primeiro dígito verificador 0). Verificado: com `peso_carga_kg = 33001` a resposta traz erros em `peso_carga_kg` **e** em `motorista_cpf`.
  - A data `"2026-12-20"` fixa expira: com o relógio em 2027-01-01 a resposta passa a trazer também erro em `data_partida`.
  Se a validação de peso fosse removida, o teste continuaria passando.
- **Oráculo / escopo:** o nome diz "peso máximo", mas só testa acima do máximo (33001). O valor-limite (33000, que deve ser aceito) não é testado. É justamente onde mora o DEF-01: com este corpo (CPF do DEF-07) um peso de 33000 também dá 422, e o teste não o distingue.
- **Como deve ficar:** parametrizado na fronteira, com CPF e data válidos (padrão da suíte): 33000 → 201 (`xfail` "DEF-01") e 33001 → 422 com `campos_com_erro == ["peso_carga_kg"]`, ou seja, esse campo como único motivo.

## Teste 8 — `test_tipo_veiculo_invalido` → Aceitar (ajuste pequeno)

```python
r = client.post("/api/v1/cotacoes", json={"tipo_veiculo": "CAMINHONETE", "distancia_km": 10, "peso_carga_kg": 100})
assert r.status_code == 422
assert r.json()["erros"][0]["campo"] == "tipo_veiculo"
```

- É o único correto: entrada inválida única, oráculo da especificação (422 e formato de erro) e verifica o campo. A cotação não altera dados, então o estado global não interfere.
- **Ajuste:** `erros[0]` depende da ordem da lista; prefira conferir que o conjunto de campos com erro é exatamente `["tipo_veiculo"]` e validar o formato padrão de erro inteiro (`assert_formato_de_erro`). Passou a usar a fixture `client`.

---

## Resultado da revisão

- Arquivo corrigido: `tests/test_revisao_ia_corrigidos.py`, conta na T4.
- Execução: `pytest tests/test_revisao_ia_corrigidos.py` → **17 passed, 4 xfailed** (DEF-01, DEF-02, DEF-06, DEF-15). Suíte completa: **257 passed, 54 xfailed**, sem falhas.
- Verificação inversa: rodando o arquivo corrigido contra a cópia com DEF-02 e DEF-15 consertados, os dois testes `xfail` correspondentes passam a XPASS e o `xfail_strict` sinaliza para remover a marcação. É o comportamento desejado.
- O arquivo original `revisao_ia/test_gerado_por_ia.py` e o `app/` não foram alterados.