# Desafio de Engenharia de Testes — RotaCerta API

Suíte automatizada de testes (pytest) da **RotaCerta API v1.3.0**, com pipeline de integração contínua no GitHub Actions.

Documentos do desafio: [REGRAS.md](REGRAS.md) · [INSTRUCOES.md](INSTRUCOES.md) · [docs/ESPECIFICACAO.md](docs/ESPECIFICACAO.md). Documentos da entrega: pasta [`entrega/`](entrega/).

## Como rodar a suíte localmente

Requisitos: **Python 3.11 ou superior** e Git.

**1. Criar e ativar o ambiente virtual** (na raiz do repositório)

```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# Windows (cmd)
python -m venv .venv
.venv\Scripts\activate.bat

# Linux / macOS
python -m venv .venv
source .venv/bin/activate
```

**2. Instalar as dependências**

```bash
pip install -r requirements.txt
```

**3. Executar os testes**

```bash
pytest
```

O `pytest.ini` já aponta para a pasta `tests/`. Não é preciso subir a API: os testes usam o `TestClient` do FastAPI, em processo, e congelam o relógio (`app.relogio.agora_utc`), então não dependem do dia nem do horário em que rodam.

**Resultado esperado:** nenhuma falha e nenhum erro. Atualmente: `257 passed, 54 xfailed`, utilizando o `test_revisao_ia_corrigidos.py`, que está na pasta `tests/`. Sem ele, são `240 passed e 50 xfailed`. 

### O que são os `xfailed`

Cada `xfail` é um **defeito conhecido do sistema**, identificado por `DEF-NN` no motivo do teste e descrito em [`entrega/04_defeitos.md`](entrega/04_defeitos.md). O teste descreve o comportamento correto da especificação e é marcado como falha esperada. Se um defeito for corrigido, o teste passa a "XPASS" e, como o `pytest.ini` usa `xfail_strict = true`, o pytest acusa erro para você remover a marcação.

```bash
pytest -rx                    # lista cada xfail com o motivo (DEF-NN)
pytest --runxfail             # executa os xfail como testes normais (aparecem as falhas dos defeitos)
```

### Cobertura de código

```bash
pytest --cov=app --cov-report=term-missing           # resumo no terminal
pytest --cov=app --cov-report=html                   # relatório navegável em htmlcov/index.html
```

### Rodar parte da suíte

```bash
pytest tests/test_cotacao.py                         # um arquivo
pytest tests/test_status.py::test_patch_viagem_inexistente_retorna_404   # um teste
pytest -k "cpf"                                      # testes cujo nome contém "cpf"
pytest -v                                            # saída detalhada
```

### Estrutura dos testes

| Arquivo | Cobre |
|---|---|
| `tests/test_cotacao.py` | RF01, RN04 a RN07: frete, pedágio, arredondamento, limites |
| `tests/test_viagem_validacoes.py` | RF02, RN01 a RN03, RN11: placa, CPF, nome, origem/destino, MOPP |
| `tests/test_data_partida.py` | RN08: janela de 90 dias e fuso America/Recife |
| `tests/test_motorista.py` | RN10: disponibilidade do motorista |
| `tests/test_status.py` | RF05, RN09: ciclo de vida e transições |
| `tests/test_consulta_e_listagem.py` | RF03 e RF04: consulta, filtros, ordenação, paginação |
| `tests/test_contrato_erro_e_apoio.py` | Seção 2 e RF06: formato de erro e rotas de apoio |
| `tests/test_revisao_ia_corrigidos.py` | versões corrigidas dos testes gerados por IA (T6) |
| `tests/auxiliares.py`, `tests/conftest.py` | oráculo independente do sistema, massa de teste e fixtures |

## Integração contínua

O workflow [`.github/workflows/testes.yml`](.github/workflows/testes.yml) roda a cada `push` (em qualquer branch), em pull requests e manualmente (aba **Actions** → *Testes* → *Run workflow*), em **Python 3.11 e 3.12**. Ele:

1. instala as dependências (`pip install -r requirements.txt`, com cache);
2. executa `pytest --cov=app` e **reprova o job** se houver falha, erro ou cobertura do pacote `app` abaixo de 90%;
3. publica o **resumo** na página da execução (totais de testes, tabela de cobertura por arquivo e lista dos `xfail` com seus `DEF-NN`);
4. anexa o **artefato** `resultados-python-<versão>` com o log do pytest, o `junit.xml`, o `coverage.xml` e o relatório HTML de cobertura (`htmlcov/`), guardado por 30 dias.

Para ver os resultados: aba **Actions** do repositório → execução desejada → resumo no topo da página e artefatos no final.

Para rodar localmente o mesmo comando do pipeline:

```bash
pytest --cov=app --cov-report=term-missing --cov-report=xml --cov-report=html --cov-fail-under=90 --junitxml=resultados/junit.xml
```

## Subir a API (opcional, para testes manuais)

```bash
uvicorn app.main:app --reload
```

Documentação interativa em http://127.0.0.1:8000/docs.