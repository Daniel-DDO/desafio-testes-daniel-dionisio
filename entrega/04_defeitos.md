# Relatórios de defeitos — RotaCerta API v1.3.0

Todos os defeitos abaixo foram **reproduzidos** contra a API em execução (`uvicorn app.main:app`, versão 1.3.0, `GET /health` → `{"status":"ok","versao":"1.3.0"}`) e/ou confirmados rodando o teste que o detecta com `pytest --runxfail`. Nenhum defeito foi relatado apenas por leitura de código; a seção "Causa provável" é complementar.

## Convenções deste documento

- Execução das reproduções em **2026-12-18**. Onde aparece uma data de partida válida, usei `2026-12-28` (hoje + 10 dias). Em outra data, troque por qualquer dia entre hoje e hoje + 90.
- Os comandos `curl` já estão no formato Windows (aspas duplas, JSON com `\"` escapado, em uma linha), prontos para colar no terminal.
- Sempre que o passo "Pré-condições" diz *repositório vazio*, execute antes: `curl -i -X POST http://127.0.0.1:8000/api/v1/_teste/reset` (204).
- Corpo-base de agendamento usado nos defeitos DEF-06 a DEF-14 (só muda o campo indicado em cada defeito):

```json
{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1234","motorista_nome":"Joao Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Olinda","data_partida":"2026-12-28"}
```

## Resumo

| ID | Título | Regra | Severidade | Prioridade |
|---|---|---|---|---|
| DEF-01 | Peso igual à carga máxima do tipo é rejeitado | RN04 | Média | Média |
| DEF-02 | Acréscimo de 20% da carga perigosa incide também sobre carga e descarga | RN06 | Alta | Alta |
| DEF-03 | Desconto de 10% não é aplicado em exatamente 1.000 km | RN06 | Média | Média |
| DEF-04 | Arredondamento do frete não é "meio para cima" (float + `round`) | RN06 | Baixa | Média |
| DEF-05 | Pedágio do BITREM usa 6 eixos em vez de 7 | RN04 / RN07 | Alta | Alta |
| DEF-06 | Placa em minúsculas é rejeitada em vez de normalizada | RN01 | Média | Média |
| DEF-07 | CPF válido com dígito verificador 0 é rejeitado | RN02 | Alta | Alta |
| DEF-08 | CPF com os 11 dígitos iguais é aceito | RN02 | Média | Média |
| DEF-09 | "Hoje" é calculado em UTC e não em America/Recife | RN08 / Seção 2 | Média | Média |
| DEF-10 | Data de partida em hoje + 90 dias é rejeitada | RN08 | Média | Baixa |
| DEF-11 | Carga perigosa com `motorista_mopp` omitido é aceita | RN11 | Alta | Alta |
| DEF-12 | `total_paginas` arredonda para baixo (divisão inteira) | RF04 | Média | Média |
| DEF-13 | Filtro `placa` da listagem não normaliza a placa informada | RF04 / RN01 | Média | Baixa |
| DEF-14 | Viagem `EM_TRANSITO` não bloqueia o motorista na mesma data | RN10 | Alta | Alta |
| DEF-15 | Viagem `EM_TRANSITO` pode ser cancelada | RN09 | Média | Média |
| DEF-16 | `PATCH` com status inexistente causa erro 500 em vez de 422 | RF05 | Média | Média |
| DEF-17 | Respostas 404 não seguem o formato padrão `{"erros": [...]}` | Seção 2 | Baixa | Média |

---

## DEF-01 — Peso igual à carga máxima do tipo é rejeitado

| Campo | Valor |
|---|---|
| Regra violada | RN04 |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_peso_igual_a_carga_maxima_e_aceito` (5 casos, um por tipo); `tests/test_viagem_validacoes.py::test_viagem_peso_igual_a_carga_maxima_e_aceito` |

**Pré-condições:** API no ar. Nenhum dado necessário.

**Passos para reproduzir**
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":3000}"
```

**Resultado esperado:** RN04 — "o peso da carga deve ser maior que zero e **menor ou igual** à carga máxima do tipo". VUC tem carga máxima de 3.000 kg, logo 3.000 kg é aceito: **200** com frete = 2,10 × 100 + 80,00 = `"290.00"`.

**Resultado obtido:** **422**.

**Evidência**
```
{"erros":[{"campo":"peso_carga_kg","mensagem":"Peso acima do máximo de 3000 kg para VUC"}]}
[HTTP 422]
```
A mesma falha ocorre para TOCO, TRUCK, CARRETA e BITREM (cobertos pelo teste parametrizado) e em `POST /api/v1/viagens`.

**Justificativa da severidade e da prioridade:** Média: afeta apenas o valor exato do limite, mas impede cotar e agendar uma carga completa, caso comum no transporte rodoviário, e não há contorno honesto (declarar peso menor seria informação falsa). Prioridade Média: correção trivial, sem risco financeiro nem de segurança.

**Causa provável:** `app/regras.py:36` usa `>=` em vez de `>`.

---

## DEF-02 — Acréscimo de 20% da carga perigosa incide também sobre carga e descarga

| Campo | Valor |
|---|---|
| Regra violada | RN06 (itens 2 e 3) |
| Severidade | Alta (justifique abaixo) |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_frete_decisao_perigosa_abaixo_de_1000km`, `::test_frete_por_tipo_perigosa_100km`, `::test_frete_por_tipo_perigosa_1500km`, `::test_frete_distancia_maxima_perigosa`, `::test_valor_total_e_frete_mais_pedagio[perigosa]`; `tests/test_viagem_validacoes.py::test_viagem_calcula_valores_como_a_cotacao[perigosa]` |

**Pré-condições:** API no ar.

**Passos para reproduzir**
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"carga_perigosa\":true}"
```

**Resultado esperado:** RN06: o acréscimo de 20% é "sobre o **componente de distância**".
- Componente de distância = 2,10 × 100 = 210,00
- Com acréscimo: 210,00 × 1,2 = 252,00
- Frete = 252,00 + 80,00 (carga e descarga) = **`"332.00"`**; pedágio `"0.00"`; total `"332.00"`.

**Resultado obtido:** `frete_minimo` = **`"348.00"`** (= (210,00 + 80,00) × 1,2: o acréscimo foi aplicado também sobre a carga e descarga).

**Evidência**
```
{"tipo_veiculo":"VUC","distancia_km":100.0,"carga_perigosa":true,"pracas_pedagio":0,"frete_minimo":"348.00","pedagio":"0.00","valor_total":"348.00"}
[HTTP 200]
```

**Justificativa da severidade e da prioridade:** Alta: erro financeiro em **toda** cotação e agendamento de carga perigosa, para todos os tipos de veículo e distâncias (o cliente é cobrado a mais; no exemplo, R$ 16,00 / 4,8%). Prioridade Alta: afeta o cálculo central do produto e se repete em cada viagem perigosa criada, pois o valor é persistido no agendamento.

**Causa provável:** `app/calculo.py:12-14` — o acréscimo multiplica `frete` (distância + carga/descarga) em vez de só `componente_km`.

---

## DEF-03 — Desconto de 10% não é aplicado em exatamente 1.000 km

| Campo | Valor |
|---|---|
| Regra violada | RN06 (item 4) |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_frete_limiar_desconto[1000-comum]` (e `[1000-perigosa]`, que também envolve DEF-02) |

**Pré-condições:** API no ar.

**Passos para reproduzir**
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"TOCO\",\"distancia_km\":1000,\"peso_carga_kg\":1000}"
# controle (1000.1 km recebe o desconto)
curl -i -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"TOCO\",\"distancia_km\":1000.1,\"peso_carga_kg\":1000}"
```

**Resultado esperado:** RN06: "viagens **a partir de** 1.000 km recebem desconto de 10%". Para 1.000 km: (2,80 × 1000 + 120,00) × 0,9 = 2.920,00 × 0,9 = **`"2628.00"`**.

**Resultado obtido:** `frete_minimo` = **`"2920.00"`** (sem desconto). O controle com 1000,1 km retorna `"2628.25"` (com desconto), o que evidencia a descontinuidade: a viagem de 1.000 km custa **mais** que a de 1.000,1 km.

**Evidência**
```
{"tipo_veiculo":"TOCO","distancia_km":1000.0,...,"frete_minimo":"2920.00","pedagio":"0.00","valor_total":"2920.00"}
[HTTP 200]
{"tipo_veiculo":"TOCO","distancia_km":1000.1,...,"frete_minimo":"2628.25","pedagio":"0.00","valor_total":"2628.25"}
[HTTP 200]
```

**Justificativa da severidade e da prioridade:** Média: erro de 10% no valor, mas só no ponto exato de 1.000 km. Gera cobrança maior para uma distância menor, o que é visível ao cliente. Prioridade Média: correção de uma linha, valor ilustrativo de limite mal implementado que pode indicar o mesmo padrão em outras comparações.

**Causa provável:** `app/calculo.py:15` usa `>` em vez de `>=`.

---

## DEF-04 — Arredondamento do frete não é "meio para cima"

| Campo | Valor |
|---|---|
| Regra violada | RN06 (item 5) |
| Severidade | Baixa (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_frete_arredondamento_meio_para_cima[VUC-1007.5]` |

**Pré-condições:** API no ar.

**Passos para reproduzir**
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":1007.5,\"peso_carga_kg\":1000}"
```

**Resultado esperado:** (2,10 × 1007,5 + 80,00) × 0,9 = 2.195,75 × 0,9 = 1.976,175 exatos; "meio para cima" (0,005 → 0,01) dá **`"1976.18"`**.

**Resultado obtido:** `frete_minimo` = **`"1976.17"`**.

**Evidência**
```
{"tipo_veiculo":"VUC","distancia_km":1007.5,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"1976.17","pedagio":"0.00","valor_total":"1976.17"}
[HTTP 200]
```

**Justificativa da severidade e da prioridade:** Baixa: diferença de R$ 0,01 e só em valores que caem exatamente no meio. Prioridade Média: o mesmo uso de `float` na aritmética monetária pode produzir divergências de centavos em outros valores, e a especificação exige arredondamento determinístico; a correção (usar `Decimal` com `ROUND_HALF_UP`) é pequena.

**Causa provável:** `app/calculo.py:9-22` — cálculos em `float` e `round()` (que usa representação binária e arredondamento bancário) em vez de `Decimal` com `ROUND_HALF_UP`.

---

## DEF-05 — Pedágio do BITREM usa 6 eixos em vez de 7

| Campo | Valor |
|---|---|
| Regra violada | RN04 (tabela de eixos) / RN07 |
| Severidade | Alta (justifique abaixo) |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_pedagio_uma_praca_por_tipo[BITREM]`, `::test_pedagio_cinquenta_pracas_por_tipo[BITREM]` |

**Pré-condições:** API no ar.

**Passos para reproduzir**
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"BITREM\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"pracas_pedagio\":1}"
```

**Resultado esperado:** RN07: pedágio = R$ 7,40 × eixos × praças; BITREM tem 7 eixos (RN04): 7,40 × 7 × 1 = **`"51.80"`**. Frete = 6,20 × 100 + 340,00 = 960,00; total = **`"1011.80"`**.

**Resultado obtido:** pedágio **`"44.40"`** (= 7,40 × 6) e total `"1004.40"`.

**Evidência**
```
{"tipo_veiculo":"BITREM","distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":1,"frete_minimo":"960.00","pedagio":"44.40","valor_total":"1004.40"}
[HTTP 200]
```
Os demais tipos (VUC, TOCO, TRUCK, CARRETA) passam nos testes equivalentes.

**Justificativa da severidade e da prioridade:** Alta: todo pedágio de BITREM é cobrado a menos (R$ 7,40 por praça, 14,3% a menos), erro de receita que cresce com o número de praças (até 50). Prioridade Alta: afeta cotações e agendamentos de um tipo inteiro de veículo e é uma correção de dado.

**Causa provável:** `app/config.py:13` — `EIXOS_PEDAGIO` tem `"BITREM": 6`; `TIPOS_VEICULO["BITREM"]["eixos"]` (linha 9) já está correto com 7, o que indica duplicação de fonte.

---

## DEF-06 — Placa em minúsculas é rejeitada em vez de normalizada

| Campo | Valor |
|---|---|
| Regra violada | RN01 |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagem_validacoes.py::test_placa_valida_e_normalizada[minuscula]`, `[tudo_junto]` |

**Pré-condições:** repositório vazio.

**Passos para reproduzir** (corpo-base com `placa` alterada)
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"placa\":\"abc1234\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"529.982.247-25\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2026-12-28\"}"
# idem com "placa":"abc1d23" (Mercosul em minúsculas)
```

**Resultado esperado:** RN01: antes de validar, o sistema "converte as letras para maiúsculas". `abc1234` é aceita e armazenada como `ABC1234`: **201** com `"placa":"ABC1234"`.

**Resultado obtido:** **422** em ambos os casos. Controle: `ABC1234` retorna 201.

**Evidência**
```
{"erros":[{"campo":"placa","mensagem":"Placa inválida"}]}
[HTTP 422]
```

**Justificativa da severidade e da prioridade:** Média: rejeita entrada que a especificação manda aceitar, mas o usuário contorna digitando em maiúsculas. Prioridade Média: afeta a usabilidade de qualquer integração que envie placa em minúsculas e também alimenta o DEF-13.

**Causa provável:** `app/validacoes.py:9` — `normalizar_placa` faz `strip()` e remove o hífen, mas não chama `.upper()`.

---

## DEF-07 — CPF válido com dígito verificador 0 é rejeitado

| Campo | Valor |
|---|---|
| Regra violada | RN02 |
| Severidade | Alta (justifique abaixo) |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagem_validacoes.py::test_cpf_valido_e_normalizado[primeiro_digito_zero]`, `[segundo_digito_zero]` |

**Pré-condições:** repositório vazio.

**Passos para reproduzir** (corpo-base com `motorista_cpf` alterado)
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"placa\":\"ABC1234\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"100.104.729-08\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2026-12-28\"}"
# idem com "motorista_cpf":"100.209.458-50"
```

**Resultado esperado:** ambos os CPFs têm dígitos verificadores válidos pelo algoritmo da Receita (o 1º dígito do primeiro é 0, e o 2º dígito do segundo é 0). Esperado **201** com `"motorista_cpf":"10010472908"` e `"10020945850"`.

**Resultado obtido:** **422** em ambos.

**Evidência**
```
{"erros":[{"campo":"motorista_cpf","mensagem":"CPF inválido"}]}
[HTTP 422]
```
O teste confere os dois CPFs com um oráculo independente (`cpf_com_digitos`), e o controle `529.982.247-25` é aceito.

**Justificativa da severidade e da prioridade:** Alta: motoristas reais ficam impedidos de ser agendados. Pelo algoritmo, o resto 10 ocorre em cerca de 1 a cada 11 cálculos de cada dígito, o que (estimativa, não medida) atinge algo como 17% dos CPFs válidos. Não há contorno para o usuário. Prioridade Alta: bloqueia a função principal (agendar) para uma parcela relevante dos motoristas.

**Causa provável:** `app/validacoes.py:24` — `(soma * 10) % 11` devolve 10 quando o resto é 10; a regra da Receita trata 10 como 0 (deveria ser `((soma * 10) % 11) % 10`), então a comparação com o dígito informado falha.

---

## DEF-08 — CPF com os 11 dígitos iguais é aceito

| Campo | Valor |
|---|---|
| Regra violada | RN02 |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagem_validacoes.py::test_cpf_com_digitos_iguais_e_rejeitado[111.111.111-11]`, `[000.000.000-00]` |

**Pré-condições:** repositório vazio.

**Passos para reproduzir** (corpo-base com `motorista_cpf` alterado)
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"placa\":\"ABC1234\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"111.111.111-11\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2026-12-28\"}"
# idem com "motorista_cpf":"000.000.000-00"
```

**Resultado esperado:** RN02: "CPFs com os 11 dígitos iguais (por exemplo, `111.111.111-11`) são inválidos" → **422** com erro no campo `motorista_cpf`.

**Resultado obtido:** **201**; a viagem é criada e o CPF fica armazenado como `11111111111` (e `00000000000` no segundo caso).

**Evidência**
```
{"id":1,"placa":"ABC1234",...,"motorista_cpf":"11111111111",...,"status":"AGENDADA",...}
[HTTP 201]
```

**Justificativa da severidade e da prioridade:** Média: dado inválido entra na base e passa a identificar o motorista na regra RN10 (disponibilidade por CPF), mas a validação "padrão" continua funcionando para os demais CPFs inválidos. Prioridade Média: correção simples e ligada à integridade do cadastro.

**Causa provável:** `app/validacoes.py:28-33` — `cpf_valido` não rejeita sequências de dígitos repetidos (esses CPFs satisfazem a conta dos dígitos verificadores).

---

## DEF-09 — "Hoje" é calculado em UTC e não em America/Recife

| Campo | Valor |
|---|---|
| Regra violada | RN08 / Seção 2 (fuso de referência) |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_data_partida.py::test_virada_utc_dia_anterior_em_recife_aceita_a_data_local`, `::test_ultimo_segundo_do_dia_em_recife_aceita_a_data_local` |

**Pré-condições:** o comportamento depende do relógio. Reproduzido com o relógio da aplicação congelado pela fixture `congelar_relogio` (que substitui `app.relogio.agora_utc`, ponto de extensão previsto na Seção 6). Em produção o defeito aparece todos os dias entre 21:00 e 23:59 no horário de Recife.

**Passos para reproduzir** (PowerShell ou bash, na raiz do projeto)
```bash
pytest --runxfail "tests/test_data_partida.py::test_virada_utc_dia_anterior_em_recife_aceita_a_data_local"
```
O teste congela o relógio em `2026-06-15T02:30:00+00:00` (em Recife: 14/06 23:30) e agenda uma viagem com `data_partida` `2026-06-14`.

**Resultado esperado:** Seção 2: "hoje" é a data corrente em America/Recife (UTC-3), ou seja, 2026-06-14. A data de partida de hoje é aceita: **201**.

**Resultado obtido:** **422** (a aplicação considera "hoje" = 2026-06-15, a data UTC, e trata 14/06 como passado).

**Evidência**
```
>       assert agendar(client, data_partida="2026-06-14").status_code == 201
E       AssertionError: assert 422 == 201
tests/test_data_partida.py:46: AssertionError
```

**Justificativa da severidade e da prioridade:** Média: durante 3 horas por dia (21:00–24:00 em Recife) é impossível agendar para "hoje" e a janela de 90 dias fica deslocada. O erro é intermitente e de baixa frequência, mas fere o fuso definido como regra do sistema. Prioridade Média: correção localizada (converter o instante para `America/Recife` antes de tomar a data); `tzdata` já está em `requirements.txt`.

**Causa provável:** `app/regras.py:63` — `hoje = relogio.agora_utc().date()` usa a data UTC; falta converter para `config.FUSO_HORARIO` (`America/Recife`).

---

## DEF-10 — Data de partida em hoje + 90 dias é rejeitada

| Campo | Valor |
|---|---|
| Regra violada | RN08 |
| Severidade | Média (justifique abaixo) |
| Prioridade | Baixa |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_data_partida.py::test_data_partida_hoje_mais_90_e_aceita`, `::test_apos_a_virada_hoje_mais_90_e_aceito` |

**Pré-condições:** repositório vazio. Data de execução usada: 2026-12-18, logo hoje + 90 = **2027-03-18** (recalcule se executar em outro dia).

**Passos para reproduzir** (corpo-base com `data_partida` alterada)
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"placa\":\"ABC1234\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"529.982.247-25\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2027-03-18\"}"
```

**Resultado esperado:** RN08: a data "deve estar a no máximo 90 dias de hoje, **inclusive**" → hoje + 90 é aceita: **201**.

**Resultado obtido:** **422**. (Controle: hoje + 91 = 2027-03-19 também retorna 422, como esperado.)

**Evidência**
```
{"erros":[{"campo":"data_partida","mensagem":"A partida deve ocorrer em até 90 dias"}]}
[HTTP 422]
```
Confirmado também com o relógio congelado: `pytest --runxfail tests/test_data_partida.py::test_data_partida_hoje_mais_90_e_aceita` → `assert 422 == 201` para `data_partida='2026-09-13'`.

**Justificativa da severidade e da prioridade:** Média: rejeita uma data válida pela especificação, mas apenas no último dia da janela, e o usuário contorna escolhendo um dia antes. Prioridade Baixa: baixo impacto de negócio; correção de um caractere.

**Causa provável:** `app/regras.py:66` — usa `>=` com `JANELA_AGENDAMENTO_DIAS` (90) em vez de `>`.

---

## DEF-11 — Carga perigosa com `motorista_mopp` omitido é aceita

| Campo | Valor |
|---|---|
| Regra violada | RN11 (com RF02: `motorista_mopp` padrão `false`) |
| Severidade | Alta (justifique abaixo) |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagem_validacoes.py::test_carga_perigosa_com_mopp_omitido_e_rejeitada` |

**Pré-condições:** repositório vazio.

**Passos para reproduzir** (corpo-base, adicionando `carga_perigosa` e **sem** o campo `motorista_mopp`)
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"carga_perigosa\":true,\"placa\":\"ABC1234\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"529.982.247-25\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2026-12-28\"}"
# controle: o mesmo corpo com "motorista_mopp":false
```

**Resultado esperado:** RF02 define `motorista_mopp` como "não obrigatório (padrão `false`)". RN11: carga perigosa exige `motorista_mopp = true`; caso contrário **422** (campo `motorista_mopp`).

**Resultado obtido:** **201**; a viagem de carga perigosa é criada e persistida com `"motorista_mopp":false`. Informar `"motorista_mopp":false` explicitamente retorna 422 corretamente.

**Evidência**
```
{"id":1,...,"motorista_mopp":false,...,"carga_perigosa":true,...,"status":"AGENDADA","frete_minimo":"348.00",...}
[HTTP 201]
```
Controle (`"motorista_mopp":false` explícito):
```
{"erros":[{"campo":"motorista_mopp","mensagem":"Carga perigosa exige motorista com curso MOPP"}]}
[HTTP 422]
```

**Justificativa da severidade e da prioridade:** Alta: contorna uma exigência de segurança/conformidade (curso MOPP para produtos perigosos) bastando **omitir** um campo opcional, e o registro resultante afirma que o motorista não tem o curso. Não chega a Crítica porque exige envio incompleto e não provoca falha do sistema por si só. Prioridade Alta: é uma regra regulatória e a correção é pequena.

**Causa provável:** `app/modelos.py:29` define `motorista_mopp: Optional[bool] = None`, e `app/regras.py:69` verifica `motorista_mopp is False`, de modo que `None` passa. O padrão deveria ser `False` e a checagem `not dados.motorista_mopp`.

---

## DEF-12 — `total_paginas` arredonda para baixo

| Campo | Valor |
|---|---|
| Regra violada | RF04 |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_consulta_e_listagem.py::test_total_de_paginas[1-10-1]`, `[11-10-2]`, `[23-10-3]`, `[23-50-1]` |

**Pré-condições:** repositório vazio; criar 11 viagens com datas de partida diferentes (mesmo motorista, para não acionar RN10), por exemplo `2026-12-21` a `2026-12-31`, usando o corpo-base.

**Passos para reproduzir**
```bash
# repetir o POST do corpo-base 11 vezes, trocando data_partida (2026-12-21 ... 2026-12-31)
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"placa\":\"ABC1234\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"529.982.247-25\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2026-12-21\"}"
curl -i "http://127.0.0.1:8000/api/v1/viagens?tamanho=10&pagina=1"
curl -i "http://127.0.0.1:8000/api/v1/viagens?tamanho=10&pagina=2"
```
(Caso mínimo: com **uma** única viagem, `GET /api/v1/viagens` já mostra o defeito.)

**Resultado esperado:** RF04: `total_paginas` é o número de páginas necessárias para exibir todos os itens (teto da divisão; 0 sem itens). 11 itens com `tamanho=10` → **`total_paginas` = 2**; 1 item → **1**.

**Resultado obtido:** 11 itens → `total_paginas` = **1** (porém a página 2 existe e traz 1 item); 1 item → `total_paginas` = **0**.

**Evidência**
```
{'pagina': 1, 'tamanho': 10, 'total_itens': 11, 'total_paginas': 1} itens= 10
{'pagina': 2, 'tamanho': 10, 'total_itens': 11, 'total_paginas': 1} itens= 1
```
```
... "pagina":1,"tamanho":10,"total_itens":1,"total_paginas":0}   (com 1 viagem)
```

**Justificativa da severidade e da prioridade:** Média: o conteúdo das páginas está correto, mas o metadado de paginação é inconsistente consigo mesmo e clientes que o usam para navegar perdem a última página (ou mostram "0 páginas" com dados). Prioridade Média: afeta qualquer listagem com quantidade de itens não múltipla do tamanho da página, ou seja, a maioria dos casos reais.

**Causa provável:** `app/main.py:118` — `total // tamanho` (divisão inteira) em vez de teto (`-(-total // tamanho)`).

---

## DEF-13 — Filtro `placa` da listagem não normaliza a placa informada

| Campo | Valor |
|---|---|
| Regra violada | RF04 (placa "normalizada como em RN01") |
| Severidade | Média (justifique abaixo) |
| Prioridade | Baixa |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_consulta_e_listagem.py::test_filtro_por_placa_normaliza_a_placa[hifen]` (e `[tudo_junto]`, que depende também do DEF-06) |

**Pré-condições:** repositório vazio; uma viagem criada com o corpo-base (placa `ABC1234`).

**Passos para reproduzir**
```bash
curl -i "http://127.0.0.1:8000/api/v1/viagens?placa=ABC1234"
curl -i "http://127.0.0.1:8000/api/v1/viagens?placa=ABC-1234"
```

**Resultado esperado:** RF04: a placa informada no filtro é normalizada como em RN01 (hífen removido). `placa=ABC-1234` deve retornar a mesma viagem que `placa=ABC1234`: `total_itens` = 1.

**Resultado obtido:** `placa=ABC1234` retorna a viagem; `placa=ABC-1234` retorna lista vazia.

**Evidência**
```
GET ...?placa=ABC1234   → {"itens":[{"id":1,"placa":"ABC1234",...
GET ...?placa=ABC-1234  → {"itens":[],"pagina":1,"tamanho":10,"total_itens":0,"total_paginas":0}   [HTTP 200]
```

**Justificativa da severidade e da prioridade:** Média: a busca silenciosamente devolve vazio para um formato de placa que a própria API aceita no agendamento (`ABC-1234`), induzindo o usuário a concluir que não há viagens. Prioridade Baixa: existe contorno simples (informar a placa sem hífen) e o dado não é corrompido.

**Causa provável:** `app/main.py:107-108` compara `v["placa"] == placa` sem aplicar `normalizar_placa` ao parâmetro.

---

## DEF-14 — Viagem `EM_TRANSITO` não bloqueia o motorista na mesma data

| Campo | Valor |
|---|---|
| Regra violada | RN10 |
| Severidade | Alta (justifique abaixo) |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_motorista.py::test_motorista_com_viagem_em_transito_na_mesma_data_retorna_409` |

**Pré-condições:** repositório vazio.

**Passos para reproduzir**
```bash
# 1) cria a viagem 1 (corpo-base, placa ABC1234)
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"placa\":\"ABC1234\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"529.982.247-25\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2026-12-28\"}"
# 2) coloca em trânsito
curl -i -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d "{\"status\":\"EM_TRANSITO\"}"
# 3) agenda outra viagem para o mesmo CPF e a mesma data (placa diferente)
curl -i -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d "{\"tipo_veiculo\":\"VUC\",\"distancia_km\":100,\"peso_carga_kg\":1000,\"placa\":\"XYZ9876\",\"motorista_nome\":\"Joao Teste\",\"motorista_cpf\":\"529.982.247-25\",\"origem\":\"Recife\",\"destino\":\"Olinda\",\"data_partida\":\"2026-12-28\"}"
```

**Resultado esperado:** RN10: o motorista não pode ter mais de uma viagem **ativa** (`AGENDADA` **ou** `EM_TRANSITO`) na mesma data → o passo 3 retorna **409**.

**Resultado obtido:** passo 2 retorna 200 (viagem 1 em `EM_TRANSITO`) e o passo 3 retorna **201** (cria a viagem 2): o motorista fica com duas viagens ativas na mesma data. Controle: com a viagem 1 ainda `AGENDADA`, o passo 3 retorna 409.

**Evidência**
```
PATCH → {"id":1,...,"status":"EM_TRANSITO",...}
POST  → {"id":2,"placa":"XYZ9876",...,"motorista_cpf":"52998224725",...,"status":"AGENDADA"...}
```

**Justificativa da severidade e da prioridade:** Alta: permite sobrealocar um motorista que já está na estrada, falha operacional real (a regra existe para impedir isso). Prioridade Alta: regra de negócio central de agendamento, correção de uma linha.

**Causa provável:** `app/regras.py:15` — `STATUS_ATIVOS = {StatusViagem.AGENDADA}` deveria incluir `StatusViagem.EM_TRANSITO`.

---

## DEF-15 — Viagem `EM_TRANSITO` pode ser cancelada

| Campo | Valor |
|---|---|
| Regra violada | RN09 |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_transicao_nao_permitida_retorna_409[EM_TRANSITO-CANCELADA]` |

**Pré-condições:** repositório vazio; uma viagem criada com o corpo-base (id 1).

**Passos para reproduzir**
```bash
curl -i -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d "{\"status\":\"EM_TRANSITO\"}"
curl -i -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d "{\"status\":\"CANCELADA\"}"
```

**Resultado esperado:** RN09: "só viagens `AGENDADA` podem ser canceladas"; qualquer outra transição é rejeitada com **409**. O segundo PATCH deve retornar 409 e manter o status `EM_TRANSITO`.

**Resultado obtido:** **200**; a viagem passa para `CANCELADA`.

**Evidência**
```
{"id":1,...,"status":"CANCELADA",...}
[HTTP 200]
```

**Justificativa da severidade e da prioridade:** Média: permite uma transição proibida de estado, e uma viagem com carga já na estrada pode ser dada como cancelada e liberar o motorista (RN10) indevidamente. O efeito depende de alguém executar a ação, e o resto do ciclo de vida está correto (as demais transições inválidas retornam 409). Prioridade Média: correção de uma entrada na tabela de transições.

**Causa provável:** `app/regras.py:10` — a tabela `TRANSICOES` inclui `StatusViagem.CANCELADA` como destino válido de `EM_TRANSITO`.

---

## DEF-16 — `PATCH` com status inexistente causa erro 500 em vez de 422

| Campo | Valor |
|---|---|
| Regra violada | RF05 |
| Severidade | Média (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_patch_status_inexistente_retorna_422` |

**Pré-condições:** repositório vazio; uma viagem criada com o corpo-base (id 1).

**Passos para reproduzir**
```bash
curl -i -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d "{\"status\":\"PERDIDA\"}"
```

**Resultado esperado:** RF05: "**422** quando o status informado não existe", no formato padrão `{"erros":[{"campo":"status","mensagem":"..."}]}`.

**Resultado obtido:** **500 Internal Server Error** com corpo de texto simples e exceção não tratada no servidor.

**Evidência**
```
Internal Server Error
[HTTP 500]
```
Log do servidor:
```
INFO:     "PATCH /api/v1/viagens/1/status HTTP/1.1" 500 Internal Server Error
ERROR:    Exception in ASGI application
...
KeyError: 'PERDIDA'
```

**Justificativa da severidade e da prioridade:** Média: erro interno disparado por entrada inválida de um cliente (sem perda de dados: a viagem não é alterada) e que polui logs e alarmes. Qualquer cliente pode provocá-lo. Prioridade Média: correção simples (validar o status antes de usá-lo).

**Causa provável:** `app/main.py:127` — `StatusViagem[entrada.status]` levanta `KeyError` para nome inexistente; `StatusEntrada.status` (`app/modelos.py`) é `str` e não o enum.

---

## DEF-17 — Respostas 404 não seguem o formato padrão de erro

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 (formato padrão de erro) |
| Severidade | Baixa (justifique abaixo) |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_contrato_erro_e_apoio.py::test_formato_de_erro_404[GET]`, `[PATCH]` |

**Pré-condições:** repositório vazio (não existe viagem com id 999).

**Passos para reproduzir**
```bash
curl -i http://127.0.0.1:8000/api/v1/viagens/999
curl -i -X PATCH http://127.0.0.1:8000/api/v1/viagens/999/status -H "Content-Type: application/json" -d "{\"status\":\"EM_TRANSITO\"}"
```

**Resultado esperado:** Seção 2: "toda resposta 404, 409 ou 422 tem o corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}`", por exemplo `{"erros":[{"campo":"id","mensagem":"Viagem não encontrada"}]}`.

**Resultado obtido:** o status 404 está correto, mas o corpo é o padrão do FastAPI.

**Evidência**
```
{"detail":"Viagem não encontrada"}
[HTTP 404]
```
(idêntico para o `PATCH`). Os 409 e 422 seguem o formato padrão.

**Justificativa da severidade e da prioridade:** Baixa: o status HTTP e a mensagem estão corretos; só a estrutura do corpo diverge do contrato. Prioridade Média: clientes que tratam erros pelo formato único `erros[]` quebram ou perdem a mensagem em todo 404, e a correção é pequena e localizada.

**Causa provável:** `app/main.py:93` e `app/main.py:126` — `HTTPException(status_code=404, detail=...)`; falta um handler que converta `HTTPException` para `{"erros": [...]}` ou o uso de `JSONResponse` como nos 409.