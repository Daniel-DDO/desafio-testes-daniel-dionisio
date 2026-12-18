# Casos de teste — RotaCerta v1.3

## Convenções

**Colunas.** ID · regra coberta (RF/RN; `S2` = Seção 2, formato de erro; `S5` = Seção 5, validação) · técnica · pré-condições · entrada · resultado esperado · se está automatizado · nome do teste.

**Resultados esperados.** Saem da especificação, nunca da resposta do sistema. Os valores de frete e pedágio foram calculados com `decimal.Decimal` e `ROUND_HALF_UP` (tabelas da RN04 e regras RN06/RN07), de forma independente do código. Quando há premissa do `01`, ela aparece na coluna da regra, como `(AMB-xx)`. Nos casos de 422 afirma-se o status e que o `campo` do campo violado aparece em `erros`. O texto de `mensagem` nunca é verificado.

**Nomes de teste.** São os nomes reservados para a suíte da T4 (`tests/`), seguindo a convenção do plano. `[x]` indica a instância parametrizada. Linhas com várias instâncias dizem quantas e quais. A coluna "Autom." é `sim` para os casos que a T4 implementa e passa a refletir o estado real quando a suíte for escrita. Os que já existem em `tests/test_exemplo.py` estão indicados.

**Atalhos de entrada.**
- **COT** = `POST /api/v1/cotacoes` com o payload base `tipo_veiculo=TOCO, distancia_km=100, peso_carga_kg=1000`. A linha só informa os campos que diferem do base.
- **VIA** = `POST /api/v1/viagens` com o payload base de COT mais `placa="ABC1D23", motorista_nome="Carlos Souza", motorista_cpf="529.982.247-25" (CPF-A), origem="Recife", destino="Olinda", data_partida=2026-06-25`. Também informa só os campos que diferem.
- Todo teste começa com o repositório vazio (reset por fixture). Todo teste de `POST /viagens` roda com o relógio congelado em **R0 = 2026-06-15T15:00:00Z** (hoje em Recife = 2026-06-15), salvo indicação na linha.
- "Nenhuma viagem criada" significa `GET /viagens` com `total_itens`=0 depois da rejeição.

**Resumo.** 201 casos: 191 automatizados na T4 e 10 exploratórios.


## 1. Peso da carga × capacidade do tipo (RN04)

**Técnica:** valor-limite. **Riscos do plano:** R02.

Limites calculados a partir da tabela da RN04 (carga máxima: VUC 3000, TOCO 6000, TRUCK 14000, CARRETA 33000, BITREM 45000).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-001 | RN04 | valor-limite | — | COT: peso = carga máxima do tipo (VUC 3000, TOCO 6000, TRUCK 14000, CARRETA 33000, BITREM 45000). 5 instâncias, uma por tipo (a de CARRETA é `peso=33000`) | 200 (aceito) | sim | `test_peso_igual_a_carga_maxima_e_aceito` |
| CT-002 | RN04 | valor-limite | — | COT: peso = carga máxima + 1 (VUC 3001, TOCO 6001, TRUCK 14001, CARRETA 33001, BITREM 45001). 5 instâncias | 422; `erros` contém `campo`=`peso_carga_kg` | sim | `test_peso_acima_da_carga_maxima_e_rejeitado` |
| CT-003 | RN04 | valor-limite | — | COT: peso = carga máxima − 1 (VUC 2999, TOCO 5999, TRUCK 13999, CARRETA 32999, BITREM 44999). 5 instâncias | 200 (aceito) | sim | `test_peso_um_abaixo_da_carga_maxima_e_aceito` |
| CT-004 | RN04 | valor-limite | — | COT: peso = 1, nos 5 tipos | 200 (aceito) | sim | `test_peso_minimo_de_1kg_e_aceito` |
| CT-005 | RN04 | valor-limite | — | COT: peso = 0, nos 5 tipos | 422; `campo`=`peso_carga_kg` | sim | `test_peso_zero_e_rejeitado` |
| CT-006 | RN04 | valor-limite | — | COT: peso = −1 (TOCO) | 422; `campo`=`peso_carga_kg` | sim | `test_peso_negativo_e_rejeitado` |
| CT-007 | RN04 | partição de equivalência | — | COT: peso = 5000 com tipo=VUC; e peso = 5000 com tipo=TRUCK | VUC: 422 (`peso_carga_kg`). TRUCK: 200. A capacidade depende do tipo | sim | `test_capacidade_depende_do_tipo_de_veiculo` |
| CT-008 | RN04, RF02 | valor-limite | — | VIA: tipo=CARRETA, peso=33000 | 201 | sim | `test_viagem_peso_igual_a_carga_maxima_e_aceito` |
| CT-009 | RN04, RF02 | valor-limite | — | VIA: tipo=CARRETA, peso=33001 | 422; `campo`=`peso_carga_kg`; nenhuma viagem criada (`GET /viagens` com `total_itens`=0) | sim | `test_viagem_peso_acima_da_carga_maxima_e_rejeitado` |

## 2. Distância (RN05)

**Técnica:** valor-limite + partição de equivalência. **Riscos do plano:** R02.

Faixa válida: 1 a 3000 km, inclusive, com no máximo uma casa decimal. Avalia-se o valor numérico (premissa AMB-14).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-010 | RN05 | valor-limite | — | COT: distancia_km = 1 | 200 | sim | `test_distancia_valida_e_aceita[1]` |
| CT-011 | RN05 | valor-limite | — | COT: distancia_km = 3000 | 200 | sim | `test_distancia_valida_e_aceita[3000]` |
| CT-012 | RN05 | valor-limite | — | COT: distancia_km = 2999.9 | 200 | sim | `test_distancia_valida_e_aceita[2999.9]` |
| CT-013 | RN05 (AMB-14) | partição de equivalência | — | COT: distancia_km = 1.0 e distancia_km = 3000.0 | 200 nas duas | sim | `test_distancia_valida_e_aceita[1.0] e [3000.0]` |
| CT-014 | RN05 (AMB-14) | partição de equivalência | — | COT: distancia_km = 1.5 e distancia_km = 100.1 (uma casa decimal) | 200 nas duas | sim | `test_distancia_valida_e_aceita[1.5] e [100.1]` |
| CT-015 | RN05 | valor-limite | — | COT: distancia_km = 0.9 | 422; `campo`=`distancia_km` (abaixo do mínimo, mesmo com uma casa decimal) | sim | `test_distancia_invalida_e_rejeitada[0.9]` |
| CT-016 | RN05 | valor-limite | — | COT: distancia_km = 0 e distancia_km = −5 | 422; `campo`=`distancia_km` nas duas | sim | `test_distancia_invalida_e_rejeitada[0] e [-5]` |
| CT-017 | RN05 | valor-limite | — | COT: distancia_km = 3000.1 | 422; `campo`=`distancia_km` | sim | `test_distancia_invalida_e_rejeitada[3000.1]` |
| CT-018 | RN05 (AMB-14) | partição de equivalência | — | COT: distancia_km = 100.25 e distancia_km = 100.05 (duas casas decimais) | 422; `campo`=`distancia_km` nas duas | sim | `test_distancia_invalida_e_rejeitada[100.25] e [100.05]` |
| CT-019 | RN05, RF01 | partição de equivalência | — | COT: sem o campo distancia_km | 422; `campo`=`distancia_km` | sim | `test_cotacao_campo_obrigatorio_ausente[distancia_km]` |
| CT-020 | RN05, RF02 | valor-limite | — | VIA: distancia_km = 3000 | 201 | sim | `test_viagem_distancia_no_limite_superior_e_aceita` |
| CT-021 | RN05, RF02 | valor-limite | — | VIA: distancia_km = 3000.1 | 422; `campo`=`distancia_km`; nenhuma viagem criada | sim | `test_viagem_distancia_acima_do_limite_e_rejeitada` |

## 3. Praças de pedágio (RF01, faixa 0 a 50)

**Técnica:** valor-limite. **Riscos do plano:** R02.

A faixa só aparece no RF01 (premissa AMB-04): 0 e 50 aceitos; −1 e 51 rejeitados, na cotação e no agendamento.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-022 | RF01 (AMB-04) | valor-limite | — | COT: pracas_pedagio = 0 (explícito) | 200; `pedagio`=`"0.00"` | sim | `test_pracas_pedagio_zero_e_aceito` |
| CT-023 | RF01 | partição de equivalência | — | COT: sem o campo pracas_pedagio (padrão 0) | 200; `pracas_pedagio`=0 e `pedagio`=`"0.00"` na resposta | sim | `test_pracas_pedagio_omitido_assume_zero` |
| CT-024 | RF01 (AMB-04) | valor-limite | — | COT: pracas_pedagio = 50 (tipo TOCO) | 200; `pedagio`=`"740.00"` (7,40 × 2 × 50) | sim | `test_pracas_pedagio_cinquenta_e_aceito` |
| CT-025 | RF01 (AMB-04) | valor-limite | — | COT: pracas_pedagio = 51 | 422; `campo`=`pracas_pedagio` | sim | `test_pracas_pedagio_invalido_e_rejeitado[51]` |
| CT-026 | RF01 (AMB-04) | valor-limite | — | COT: pracas_pedagio = −1 | 422; `campo`=`pracas_pedagio` | sim | `test_pracas_pedagio_invalido_e_rejeitado[-1]` |
| CT-027 | RF01, RF02 (AMB-04) | valor-limite | — | VIA: pracas_pedagio = 50 | 201; `pedagio`=`"740.00"` | sim | `test_viagem_pracas_pedagio_cinquenta_e_aceito` |
| CT-028 | RF01, RF02 (AMB-04) | valor-limite | — | VIA: pracas_pedagio = 51 | 422; `campo`=`pracas_pedagio`; nenhuma viagem criada | sim | `test_viagem_pracas_pedagio_cinquenta_e_um_e_rejeitado` |

## 4. Tipo de veículo (RN04)

**Técnica:** partição de equivalência. **Riscos do plano:** R02.

Classes: 5 tipos válidos, tipo desconhecido, vazio e ausente. Maiúsculas e minúsculas ficam fora (AMB-05).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-029 | RN04, RF01 | partição de equivalência | — | COT: tipo_veiculo ∈ {VUC, TOCO, TRUCK, CARRETA, BITREM}. 5 instâncias | 200; `tipo_veiculo` devolvido igual ao enviado | sim | `test_tipo_veiculo_valido_e_aceito` |
| CT-030 | RN04 (AMB-05) | partição de equivalência | — | COT: tipo_veiculo = MOTO | 422; `campo`=`tipo_veiculo` | sim | `test_tipo_de_veiculo_inexistente` (já existe em `test_exemplo.py`) |
| CT-031 | RN04 (AMB-05) | partição de equivalência | — | COT: tipo_veiculo = "" (vazio) | 422; `campo`=`tipo_veiculo` | sim | `test_tipo_veiculo_invalido_e_rejeitado[vazio]` |
| CT-032 | RN04, RF01 | partição de equivalência | — | COT: sem o campo tipo_veiculo | 422; `campo`=`tipo_veiculo` | sim | `test_cotacao_campo_obrigatorio_ausente[tipo_veiculo]` |
| CT-033 | RN04, RF02 | partição de equivalência | — | VIA: tipo_veiculo = MOTO | 422; `campo`=`tipo_veiculo`; nenhuma viagem criada | sim | `test_viagem_tipo_veiculo_invalido_e_rejeitado` |

## 5. Frete mínimo, pedágio e total (RN06, RN07)

**Técnica:** tabela de decisão + valor-limite + oráculo. **Riscos do plano:** R01.

Resultados esperados calculados com `decimal.Decimal` e `ROUND_HALF_UP` a partir das tabelas da RN04 e das regras RN06/RN07, arredondando uma única vez no final do frete (AMB-16). Fórmula: componente de distância = custo/km × km; se perigosa, componente × 1,2; frete = componente + carga e descarga; se km ≥ 1000, frete × 0,9. Pedágio = 7,40 × eixos × praças. Entrada de cotação com o payload base COT (peso 1000) e 0 praças, salvo indicação.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-034 | RN06 | tabela de decisão | — | COT: VUC, 100 km, perigosa=false (regra 1: comum, < 1000 km) | `frete_minimo`=`"290.00"`, `pedagio`=`"0.00"`, `valor_total`=`"290.00"` (2,10×100 + 80) | sim | `test_frete_decisao_comum_abaixo_de_1000km` |
| CT-035 | RN06 | tabela de decisão | — | COT: VUC, 100 km, perigosa=true (regra 2: perigosa, < 1000 km) | `frete_minimo`=`"332.00"`, `valor_total`=`"332.00"` (2,10×100×1,2 + 80; acréscimo só sobre a distância) | sim | `test_frete_decisao_perigosa_abaixo_de_1000km` |
| CT-036 | RN06 | tabela de decisão | — | COT: VUC, 1500 km, perigosa=false (regra 3: comum, ≥ 1000 km) | `frete_minimo`=`"2907.00"`, `valor_total`=`"2907.00"` ((2,10×1500 + 80) × 0,9) | sim | `test_frete_decisao_comum_a_partir_de_1000km` |
| CT-037 | RN06 | tabela de decisão | — | COT: VUC, 1500 km, perigosa=true (regra 4: perigosa, ≥ 1000 km) | `frete_minimo`=`"3474.00"`, `valor_total`=`"3474.00"` ((2,10×1500×1,2 + 80) × 0,9) | sim | `test_frete_decisao_perigosa_a_partir_de_1000km` |
| CT-038 | RN06 (AMB-15) | valor-limite | — | COT: VUC, 999.9 km, comum | `frete_minimo`=`"2179.79"` (sem desconto) | sim | `test_frete_limiar_desconto[999.9-comum]` |
| CT-039 | RN06 (AMB-15) | valor-limite | — | COT: VUC, 1000 km, comum | `frete_minimo`=`"1962.00"` (com desconto: (2100 + 80) × 0,9) | sim | `test_frete_limiar_desconto[1000-comum]` |
| CT-040 | RN06 (AMB-15) | valor-limite | — | COT: VUC, 1000.1 km, comum | `frete_minimo`=`"1962.19"` | sim | `test_frete_limiar_desconto[1000.1-comum]` |
| CT-041 | RN06 (AMB-15) | valor-limite | — | COT: VUC, 999.9 km, perigosa | `frete_minimo`=`"2599.75"` (sem desconto) | sim | `test_frete_limiar_desconto[999.9-perigosa]` |
| CT-042 | RN06 (AMB-15) | valor-limite | — | COT: VUC, 1000 km, perigosa | `frete_minimo`=`"2340.00"` (com desconto) | sim | `test_frete_limiar_desconto[1000-perigosa]` |
| CT-043 | RN06 (AMB-15) | valor-limite | — | COT: VUC, 1000.1 km, perigosa | `frete_minimo`=`"2340.23"` | sim | `test_frete_limiar_desconto[1000.1-perigosa]` |
| CT-044 | RN04, RN06 | partição de equivalência | — | COT: 100 km, comum, um caso por tipo | `frete_minimo`: VUC 290.00; TOCO 400.00; TRUCK 530.00; CARRETA 750.00; BITREM 960.00 | sim | `test_frete_por_tipo_comum_100km` |
| CT-045 | RN04, RN06 | partição de equivalência | — | COT: 100 km, perigosa, um caso por tipo | `frete_minimo`: VUC 332.00; TOCO 456.00; TRUCK 600.00; CARRETA 848.00; BITREM 1084.00 | sim | `test_frete_por_tipo_perigosa_100km` |
| CT-046 | RN04, RN06 | partição de equivalência | — | COT: 1500 km, comum, um caso por tipo | `frete_minimo`: VUC 2907.00; TOCO 3888.00; TRUCK 4887.00; CARRETA 6849.00; BITREM 8676.00 | sim | `test_frete_por_tipo_comum_1500km` |
| CT-047 | RN04, RN06 | partição de equivalência | — | COT: 1500 km, perigosa, um caso por tipo | `frete_minimo`: VUC 3474.00; TOCO 4644.00; TRUCK 5832.00; CARRETA 8172.00; BITREM 10350.00 | sim | `test_frete_por_tipo_perigosa_1500km` |
| CT-048 | RN05, RN06 | valor-limite | — | COT: VUC, 1 km, comum | `frete_minimo`=`"82.10"` (2,10 + 80) | sim | `test_frete_distancia_minima` |
| CT-049 | RN05, RN06 | valor-limite | — | COT: BITREM, 3000 km, perigosa | `frete_minimo`=`"20394.00"` ((6,20×3000×1,2 + 340) × 0,9) | sim | `test_frete_distancia_maxima_perigosa` |
| CT-050 | RN05, RN06 | valor-limite | — | COT: BITREM, 3000 km, comum | `frete_minimo`=`"17046.00"` | sim | `test_frete_distancia_maxima_comum` |
| CT-051 | RN06 (AMB-16) | valor-limite | — | COT: VUC, 1007.5 km, comum (valor exato 1976,175) | `frete_minimo`=`"1976.18"` (meio para cima) | sim | `test_frete_arredondamento_meio_para_cima[VUC-1007.5]` |
| CT-052 | RN06 (AMB-16) | valor-limite | — | COT: VUC, 1000.5 km, comum (valor exato 1962,945) | `frete_minimo`=`"1962.95"` | sim | `test_frete_arredondamento_meio_para_cima[VUC-1000.5]` |
| CT-053 | RN06 (AMB-16) | valor-limite | — | COT: TRUCK, 1000.1 km, comum (valor exato 3312,315) | `frete_minimo`=`"3312.32"` | sim | `test_frete_arredondamento_meio_para_cima[TRUCK-1000.1]` |
| CT-054 | RN06 (AMB-16) | valor-limite | — | COT: CARRETA, 1000.5 km, comum (valor exato 4646,205) | `frete_minimo`=`"4646.21"` | sim | `test_frete_arredondamento_meio_para_cima[CARRETA-1000.5]` |
| CT-055 | RN07 | partição de equivalência | — | COT: 1 praça, um caso por tipo | `pedagio`: VUC 14.80; TOCO 14.80; TRUCK 22.20; CARRETA 37.00; BITREM 51.80 (7,40 × eixos da RN04) | sim | `test_pedagio_uma_praca_por_tipo` |
| CT-056 | RN07 | valor-limite | — | COT: 50 praças, um caso por tipo | `pedagio`: VUC 740.00; TOCO 740.00; TRUCK 1110.00; CARRETA 1850.00; BITREM 2590.00 | sim | `test_pedagio_cinquenta_pracas_por_tipo` |
| CT-057 | RN07 | funcional | — | COT: TRUCK, 100 km, peso 8000, 2 praças (exemplo do pacote) | `frete_minimo`=`"530.00"`, `pedagio`=`"44.40"`, `valor_total`=`"574.40"` | sim | `test_cotacao_truck_sem_adicionais` (já existe em `test_exemplo.py`) |
| CT-058 | RN06, RN07 | funcional | — | COT: CARRETA, 1500 km, perigosa, 3 praças | `frete_minimo`=`"8172.00"`, `pedagio`=`"111.00"`, `valor_total`=`"8283.00"` (total = frete + pedágio) | sim | `test_valor_total_e_frete_mais_pedagio` |
| CT-059 | RF01, S2 | partição de equivalência | — | COT: qualquer entrada válida | Os 3 valores monetários são strings com exatamente 2 casas e ponto (ex.: `"290.00"`, `"0.00"`) | sim | `test_valores_monetarios_sao_strings_com_duas_casas` |
| CT-060 | RF01 | funcional | — | COT: entrada válida sem campos opcionais | 200; corpo com `tipo_veiculo`, `distancia_km`, `carga_perigosa`=false, `pracas_pedagio`=0, `frete_minimo`, `pedagio`, `valor_total` | sim | `test_cotacao_resposta_contem_todos_os_campos` |
| CT-061 | RF01 | funcional | Repositório vazio | COT: qualquer entrada válida; depois `GET /viagens` | Cotação 200; a listagem tem `total_itens`=0 (a cotação não cria viagem) | sim | `test_cotacao_nao_cria_viagem` |

## 6. Placa (RN01)

**Técnica:** partição de equivalência. **Riscos do plano:** R10.

Normalização: remove espaços das pontas, converte para maiúsculas e remove o hífen; armazena `ABC1234`. Em todos os casos, o restante do payload é o VIA base. Hífen removido de qualquer posição (premissa AMB-12).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-062 | RN01 | partição de equivalência | — | VIA: placa = "ABC1234" (formato antigo) | 201; `placa`=`"ABC1234"` | sim | `test_placa_valida_e_normalizada[antiga]` |
| CT-063 | RN01 | partição de equivalência | — | VIA: placa = "ABC1D23" (Mercosul) | 201; `placa`=`"ABC1D23"` | sim | `test_placa_valida_e_normalizada[mercosul]` |
| CT-064 | RN01 | partição de equivalência | — | VIA: placa = "abc1d23" (minúsculas) | 201; `placa`=`"ABC1D23"` | sim | `test_placa_valida_e_normalizada[minuscula]` |
| CT-065 | RN01 | partição de equivalência | — | VIA: placa = "ABC-1234" (antiga com hífen) | 201; `placa`=`"ABC1234"` | sim | `test_placa_valida_e_normalizada[hifen]` |
| CT-066 | RN01 | partição de equivalência | — | VIA: placa = "  ABC1234  " (espaços nas pontas) | 201; `placa`=`"ABC1234"` | sim | `test_placa_valida_e_normalizada[espacos_nas_pontas]` |
| CT-067 | RN01 | partição de equivalência | — | VIA: placa = " abc-1d23 " (todas as normalizações juntas) | 201; `placa`=`"ABC1D23"` | sim | `test_placa_valida_e_normalizada[tudo_junto]` |
| CT-068 | RN01 (AMB-12) | partição de equivalência | — | VIA: placa = "ABC-1D23" (Mercosul com hífen) | 201; `placa`=`"ABC1D23"` | sim | `test_placa_valida_e_normalizada[mercosul_com_hifen]` |
| CT-069 | RN01 (AMB-12) | partição de equivalência | — | VIA: placa = "AB-C1234" (hífen em outra posição) | 201; `placa`=`"ABC1234"` | sim | `test_placa_valida_e_normalizada[hifen_fora_de_lugar]` |
| CT-070 | RN01 | partição de equivalência | — | VIA: placa inválida, uma instância por valor: "AB1234" (curta), "ABCD123" (4 letras), "ABC12345" (longa), "ABC12D3" (padrão misto), "1234ABC" (invertida), "ABC 1234" (espaço no meio), "" (vazia), "ÁBC1234" (acento) | 422; `campo`=`placa`; nenhuma viagem criada | sim | `test_placa_invalida_e_rejeitada` |
| CT-071 | RN01, RF02 | partição de equivalência | — | VIA: sem o campo placa | 422; `campo`=`placa` | sim | `test_viagem_campo_obrigatorio_ausente[placa]` |

## 7. CPF do motorista (RN02)

**Técnica:** partição de equivalência. **Riscos do plano:** R10.

CPFs de teste gerados por função própria da suíte (módulo 11, independente do sistema). Valores abaixo gerados e conferidos antes de entrarem aqui. Todos fictícios.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-072 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "52998224725" (sem pontuação) | 201; `motorista_cpf`=`"52998224725"` | sim | `test_cpf_valido_e_normalizado[sem_pontuacao]` |
| CT-073 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "529.982.247-25" (com pontuação) | 201; `motorista_cpf`=`"52998224725"` | sim | `test_cpf_valido_e_normalizado[com_pontuacao]` |
| CT-074 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "100.104.729-08" (1º dígito verificador 0, resto 10) | 201; `motorista_cpf`=`"10010472908"` | sim | `test_cpf_valido_e_normalizado[primeiro_digito_zero]` |
| CT-075 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "100.209.458-50" (2º dígito verificador 0) | 201; `motorista_cpf`=`"10020945850"` | sim | `test_cpf_valido_e_normalizado[segundo_digito_zero]` |
| CT-076 | RN02 (AMB-13) | partição de equivalência | — | VIA: motorista_cpf = "000.007.919-70" (zeros à esquerda) | 201; `motorista_cpf`=`"00000791970"` | sim | `test_cpf_valido_e_normalizado[zeros_a_esquerda]` |
| CT-077 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "529.982.247-26" (2º dígito errado) | 422; `campo`=`motorista_cpf` | sim | `test_cpf_invalido_e_rejeitado[segundo_digito_errado]` |
| CT-078 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "529.982.247-35" (1º dígito errado) | 422; `campo`=`motorista_cpf` | sim | `test_cpf_invalido_e_rejeitado[primeiro_digito_errado]` |
| CT-079 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "111.111.111-11" e "000.000.000-00" (11 dígitos iguais; passam no módulo 11, mas a regra os invalida) | 422; `campo`=`motorista_cpf` nas duas | sim | `test_cpf_com_digitos_iguais_e_rejeitado` |
| CT-080 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "5299822472" (10 dígitos) e "529982247250" (12 dígitos) | 422; `campo`=`motorista_cpf` nas duas | sim | `test_cpf_com_tamanho_errado_e_rejeitado` |
| CT-081 | RN02 | partição de equivalência | — | VIA: motorista_cpf = "abc.def.ghi-jk" e "" (vazio) | 422; `campo`=`motorista_cpf` nas duas | sim | `test_cpf_nao_numerico_ou_vazio_e_rejeitado` |
| CT-082 | RN02, RF02 | partição de equivalência | — | VIA: sem o campo motorista_cpf | 422; `campo`=`motorista_cpf` | sim | `test_viagem_campo_obrigatorio_ausente[motorista_cpf]` |

## 8. Nome do motorista, origem e destino (RN03)

**Técnica:** valor-limite + partição de equivalência. **Riscos do plano:** R13.

Nome com 1 a 100 caracteres após remover espaços das pontas. Origem e destino não vazios e diferentes sem distinguir caixa (premissa AMB-06).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-083 | RN03 | valor-limite | — | VIA: motorista_nome = "A" (1 caractere) | 201 | sim | `test_nome_do_motorista_valido_e_aceito[1]` |
| CT-084 | RN03 | valor-limite | — | VIA: motorista_nome com 100 caracteres | 201 | sim | `test_nome_do_motorista_valido_e_aceito[100]` |
| CT-085 | RN03 | valor-limite | — | VIA: motorista_nome com 101 caracteres | 422; `campo`=`motorista_nome` | sim | `test_nome_do_motorista_invalido_e_rejeitado[101]` |
| CT-086 | RN03 | valor-limite | — | VIA: motorista_nome = "" (vazio) | 422; `campo`=`motorista_nome` | sim | `test_nome_do_motorista_invalido_e_rejeitado[vazio]` |
| CT-087 | RN03 | valor-limite | — | VIA: motorista_nome = "   " (só espaços) | 422; `campo`=`motorista_nome` | sim | `test_nome_do_motorista_invalido_e_rejeitado[so_espacos]` |
| CT-088 | RN03 (AMB-06) | valor-limite | — | VIA: motorista_nome = 1 espaço + 100 caracteres + 1 espaço (102 no total) | 201 (os espaços das pontas não contam) | sim | `test_nome_do_motorista_espacos_nas_pontas_nao_contam` |
| CT-089 | RN03 | partição de equivalência | — | VIA: origem = "" | 422; `campo`=`origem` | sim | `test_origem_vazia_e_rejeitada` |
| CT-090 | RN03 | partição de equivalência | — | VIA: destino = "" | 422; `campo`=`destino` | sim | `test_destino_vazio_e_rejeitado` |
| CT-091 | RN03 | partição de equivalência | — | VIA: origem = "Recife", destino = "Recife" | 422; `campo` é `origem` ou `destino` | sim | `test_origem_igual_ao_destino_e_rejeitada[identicos]` |
| CT-092 | RN03 | partição de equivalência | — | VIA: origem = "Recife", destino = "RECIFE" | 422; `campo` é `origem` ou `destino` | sim | `test_origem_igual_ao_destino_e_rejeitada[caixa_diferente]` |
| CT-093 | RN03 | partição de equivalência | — | VIA: origem = "Recife", destino = "Olinda" | 201 | sim | `test_origem_diferente_do_destino_e_aceita` |
| CT-094 | RN03, RF02 | partição de equivalência | — | VIA: sem cada um dos campos motorista_nome, origem e destino. 3 instâncias | 422; `campo` = nome do campo ausente | sim | `test_viagem_campo_obrigatorio_ausente[motorista_nome], [origem] e [destino]` |

## 9. Data de partida e fuso (RN08)

**Técnica:** valor-limite. **Riscos do plano:** R03, R08.

Relógio congelado em `app.relogio.agora_utc`. **R0** = 2026-06-15T15:00:00Z (12:00 em Recife; hoje = 2026-06-15). Premissa AMB-01: hoje = data de `agora_utc()` em UTC−3 fixo. Janela válida: de hoje até hoje+90, inclusive. Em R0: ontem = 2026-06-14, hoje+90 = 2026-09-13, hoje+91 = 2026-09-14.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-095 | RN08 | valor-limite | Relógio = R0 | VIA: data_partida = 2026-06-14 (ontem) | 422; `campo`=`data_partida`; nenhuma viagem criada | sim | `test_data_partida_ontem_e_rejeitada` |
| CT-096 | RN08 | valor-limite | Relógio = R0 | VIA: data_partida = 2026-06-15 (hoje) | 201 | sim | `test_data_partida_hoje_e_aceita` |
| CT-097 | RN08 | partição de equivalência | Relógio = R0 | VIA: data_partida = 2026-06-25 (hoje+10, dentro da janela) | 201; `data_partida`=`"2026-06-25"` | sim | `test_data_partida_dentro_da_janela_e_aceita` |
| CT-098 | RN08 | valor-limite | Relógio = R0 | VIA: data_partida = 2026-09-13 (hoje+90) | 201 | sim | `test_data_partida_hoje_mais_90_e_aceita` |
| CT-099 | RN08 | valor-limite | Relógio = R0 | VIA: data_partida = 2026-09-14 (hoje+91) | 422; `campo`=`data_partida` | sim | `test_data_partida_hoje_mais_91_e_rejeitada` |
| CT-100 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T02:30:00Z (Recife: 14/06, 23:30; hoje = 2026-06-14) | VIA: data_partida = 2026-06-14 | 201 (em Recife ainda é dia 14) | sim | `test_virada_utc_dia_anterior_em_recife_aceita_a_data_local` |
| CT-101 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T02:30:00Z | VIA: data_partida = 2026-06-13 | 422; `campo`=`data_partida` (é ontem em Recife) | sim | `test_virada_utc_ontem_em_recife_e_rejeitada` |
| CT-102 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T02:30:00Z | VIA: data_partida = 2026-09-12 (hoje+90 em Recife) | 201 | sim | `test_virada_utc_hoje_mais_90_em_recife_e_aceita` |
| CT-103 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T02:30:00Z | VIA: data_partida = 2026-09-13 (hoje+91 em Recife) | 422; `campo`=`data_partida` | sim | `test_virada_utc_hoje_mais_91_em_recife_e_rejeitada` |
| CT-104 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T02:59:59Z (último segundo do dia 14 em Recife) | VIA: data_partida = 2026-06-14 | 201 | sim | `test_ultimo_segundo_do_dia_em_recife_aceita_a_data_local` |
| CT-105 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T03:00:00Z (primeiro segundo do dia 15 em Recife) | VIA: data_partida = 2026-06-14 | 422; `campo`=`data_partida` | sim | `test_primeiro_segundo_do_dia_em_recife_rejeita_o_dia_anterior` |
| CT-106 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T03:30:00Z (Recife: 15/06, 00:30) | VIA: data_partida = 2026-06-15 | 201 | sim | `test_apos_a_virada_hoje_em_recife_e_aceito` |
| CT-107 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T03:30:00Z | VIA: data_partida = 2026-09-13 (hoje+90) | 201 | sim | `test_apos_a_virada_hoje_mais_90_e_aceito` |
| CT-108 | RN08 (AMB-01) | valor-limite | Relógio = 2026-06-15T03:30:00Z | VIA: data_partida = 2026-09-14 (hoje+91) | 422; `campo`=`data_partida` | sim | `test_apos_a_virada_hoje_mais_91_e_rejeitada` |
| CT-109 | RN08 (AMB-03) | partição de equivalência | Relógio = R0 | VIA: data_partida = "2026-02-30"; "25/06/2026"; "amanhã"; "". 4 instâncias | 422; `campo`=`data_partida` | sim | `test_data_partida_com_formato_invalido_e_rejeitada` |
| CT-110 | RN08, RF02 | partição de equivalência | Relógio = R0 | VIA: sem o campo data_partida | 422; `campo`=`data_partida` | sim | `test_viagem_campo_obrigatorio_ausente[data_partida]` |

## 10. Carga perigosa × MOPP (RN11)

**Técnica:** tabela de decisão. **Riscos do plano:** R06.

Condições: `carga_perigosa` (V/F) × `motorista_mopp` (verdadeiro, falso, omitido; o padrão é falso). Ação: 201 ou 422. Em RN11 aceita-se `campo` = `carga_perigosa` ou `motorista_mopp` (AMB-02).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-111 | RN11 | tabela de decisão | — | VIA: carga_perigosa=true, motorista_mopp=true | 201 | sim | `test_carga_perigosa_com_mopp_e_aceita` |
| CT-112 | RN11 | tabela de decisão | — | VIA: carga_perigosa=true, motorista_mopp=false | 422; `campo` é `motorista_mopp` ou `carga_perigosa`; nenhuma viagem criada | sim | `test_carga_perigosa_sem_mopp_e_rejeitada` |
| CT-113 | RN11 | tabela de decisão | — | VIA: carga_perigosa=true, sem o campo motorista_mopp (padrão false) | 422; `campo` é `motorista_mopp` ou `carga_perigosa` | sim | `test_carga_perigosa_com_mopp_omitido_e_rejeitada` |
| CT-114 | RN11 | tabela de decisão | — | VIA: carga_perigosa=false, motorista_mopp=false | 201 | sim | `test_carga_comum_sem_mopp_e_aceita` |
| CT-115 | RN11 | tabela de decisão | — | VIA: carga_perigosa=false, motorista_mopp=true | 201 | sim | `test_carga_comum_com_mopp_e_aceita` |
| CT-116 | RN11 | tabela de decisão | — | VIA: carga_perigosa=false, sem o campo motorista_mopp | 201 | sim | `test_carga_comum_com_mopp_omitido_e_aceita` |

## 11. Agendamento: dados devolvidos e validação geral (RF02, Seção 5)

**Técnica:** partição de equivalência. **Riscos do plano:** R13, R11.

VIA base: TOCO, 100 km, peso 1000, placa ABC1D23, "Carlos Souza", CPF-A, Recife → Olinda, partida em 2026-06-25 (hoje+10). Valores esperados do VIA base: frete 400.00, pedágio 0.00, total 400.00.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-117 | RF02 | funcional | Relógio = R0 | VIA base | 201; corpo com `id` inteiro, `status`=`"AGENDADA"`, todos os campos enviados com os mesmos valores, `frete_minimo`=`"400.00"`, `pedagio`=`"0.00"`, `valor_total`=`"400.00"` e `criada_em` | sim | `test_viagem_valida_retorna_201_com_todos_os_campos` |
| CT-118 | RF02, RN06, RN07 | funcional | Relógio = R0 | VIA: CARRETA, 1500 km, perigosa=true, mopp=true, 3 praças, peso 20000 | 201; `frete_minimo`=`"8172.00"`, `pedagio`=`"111.00"`, `valor_total`=`"8283.00"` (iguais aos da cotação equivalente) | sim | `test_viagem_calcula_valores_como_a_cotacao` |
| CT-119 | RF02 (AMB-07) | funcional | Relógio = R0 | VIA base duas vezes, a 2ª com outro CPF e outra data (sem conflito RN10) | As duas retornam 201 e `id` da 2ª = `id` da 1ª + 1 | sim | `test_ids_de_viagens_consecutivas_sao_sequenciais` |
| CT-120 | RF02, RF03 | funcional | Relógio = R0 | VIA base; depois `GET /viagens/{id}` | O GET devolve 200 com corpo igual ao do 201 | sim | `test_viagem_criada_pode_ser_consultada_com_os_mesmos_dados` |
| CT-121 | RF02 (AMB-07) | funcional | Relógio = R0 | VIA base | `criada_em` é texto ISO 8601 interpretável como data e hora (fuso não verificado) | sim | `test_criada_em_e_data_hora_iso_8601` |
| CT-122 | RF02, S5 | partição de equivalência | Relógio = R0 | VIA: omitir, um de cada vez, tipo_veiculo, distancia_km, peso_carga_kg, placa, motorista_nome, motorista_cpf, origem, destino, data_partida. 9 instâncias | 422; `campo` = nome do campo omitido; nenhuma viagem criada | sim | `test_viagem_campo_obrigatorio_ausente` |
| CT-123 | RF01, S5 | partição de equivalência | — | COT: omitir, um de cada vez, tipo_veiculo, distancia_km, peso_carga_kg. 3 instâncias | 422; `campo` = nome do campo omitido | sim | `test_cotacao_campo_obrigatorio_ausente` |
| CT-124 | RF02, S5 | partição de equivalência | Relógio = R0 | VIA: placa="XX", motorista_cpf="123", peso_carga_kg=0 (3 campos inválidos ao mesmo tempo) | 422; `erros` tem uma entrada para cada um: `placa`, `motorista_cpf`, `peso_carga_kg` | sim | `test_viagem_com_varios_campos_invalidos_lista_todos` |
| CT-125 | RF01, RF02, S5 (AMB-03) | partição de equivalência | Relógio = R0 | Tipo incompatível, uma instância por valor, nas duas rotas: distancia_km="abc"; peso_carga_kg=1500.5; carga_perigosa="talvez"; pracas_pedagio=1.5; motorista_mopp="talvez" (só em VIA) | 422; `campo` = nome do campo com o tipo errado | sim | `test_tipo_incompativel_e_rejeitado` |
| CT-126 | S5 (AMB-03) | partição de equivalência | Relógio = R0 | Corpo com JSON inválido (`{`), nas duas rotas | 422 (e nunca 5xx) | sim | `test_json_malformado_e_rejeitado` |

## 12. Consulta de viagem (RF03)

**Técnica:** partição de equivalência. **Riscos do plano:** R13, R11.

Id inteiro positivo inexistente: 404 (firme). Id malformado: 404 ou 422, nunca 200 nem 5xx (premissa AMB-08).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-127 | RF03 | partição de equivalência | Uma viagem criada (id = X) | `GET /viagens/X` | 200 com a viagem (campos do RF02) | sim | `test_consultar_viagem_existente_retorna_200` |
| CT-128 | RF03, S2 | partição de equivalência | Repositório vazio | `GET /viagens/99999` | 404; corpo no formato padrão (`erros` com `campo` e `mensagem`) | sim | `test_consultar_viagem_inexistente_retorna_404` |
| CT-129 | RF03 (AMB-08) | partição de equivalência | — | `GET /viagens/abc`, `/0`, `/-1`, `/1.5`. 4 instâncias | Status 404 ou 422; nunca 200 nem 5xx | sim | `test_consultar_id_malformado_nao_retorna_sucesso_nem_erro_de_servidor` |

## 13. Listagem, paginação, ordenação e filtros (RF04)

**Técnica:** valor-limite + partição de equivalência. **Riscos do plano:** R09.

Massa criada pela API a cada teste (CPFs distintos gerados pela função da suíte, para não conflitar com a RN10). `total_paginas` = ⌈`total_itens` ÷ `tamanho`⌉ (0 quando não há itens).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-130 | RF04 | valor-limite | Repositório vazio | `GET /viagens` | 200; `itens`=[], `pagina`=1, `tamanho`=10, `total_itens`=0, `total_paginas`=0 | sim | `test_listagem_vazia` |
| CT-131 | RF04 | partição de equivalência | 3 viagens | `GET /viagens` (sem parâmetros) | 200; 3 itens; `pagina`=1, `tamanho`=10, `total_itens`=3, `total_paginas`=1 | sim | `test_listagem_usa_pagina_1_e_tamanho_10_por_padrao` |
| CT-132 | RF04 | valor-limite | 1 viagem | `GET /viagens?tamanho=10` | `total_itens`=1; `total_paginas`=1 | sim | `test_total_de_paginas[1-10-1]` |
| CT-133 | RF04 | valor-limite | 10 viagens | `GET /viagens?tamanho=10` | `total_itens`=10; `total_paginas`=1 (cabe exatamente numa página) | sim | `test_total_de_paginas[10-10-1]` |
| CT-134 | RF04 | valor-limite | 11 viagens | `GET /viagens?tamanho=10` | `total_itens`=11; `total_paginas`=2 | sim | `test_total_de_paginas[11-10-2]` |
| CT-135 | RF04 | valor-limite | 20 viagens | `GET /viagens?tamanho=10` | `total_itens`=20; `total_paginas`=2 (múltiplo exato) | sim | `test_total_de_paginas[20-10-2]` |
| CT-136 | RF04 | partição de equivalência | 23 viagens | `GET /viagens?tamanho=10` | `total_itens`=23; `total_paginas`=3 (não múltiplo) | sim | `test_total_de_paginas[23-10-3]` |
| CT-137 | RF04 | partição de equivalência | 3 viagens | `GET /viagens?tamanho=1` | `total_itens`=3; `total_paginas`=3; 1 item na página | sim | `test_total_de_paginas[3-1-3]` |
| CT-138 | RF04 | partição de equivalência | 23 viagens | `GET /viagens?tamanho=10&pagina=3`; e `pagina=2` | Página 3: 3 itens (última, parcial). Página 2: 10 itens. Sem repetição de itens entre as páginas | sim | `test_paginas_intermediaria_e_final` |
| CT-139 | RF04 (AMB-09) | partição de equivalência | 23 viagens | `GET /viagens?tamanho=10&pagina=5` | 200; `itens`=[]; `total_itens`=23; `total_paginas`=3 | sim | `test_pagina_alem_do_total_retorna_lista_vazia` |
| CT-140 | RF04 | valor-limite | 23 viagens | `GET /viagens?tamanho=50` | 200; 23 itens; `total_paginas`=1 | sim | `test_listagem_com_tamanho_maximo_50` |
| CT-141 | RF04 | valor-limite | — | `GET /viagens?tamanho=0` e `?tamanho=51` | 422 nas duas; `campo`=`tamanho` | sim | `test_tamanho_fora_da_faixa_e_rejeitado` |
| CT-142 | RF04 | valor-limite | — | `GET /viagens?pagina=0` e `?pagina=-1` | 422 nas duas; `campo`=`pagina` | sim | `test_pagina_menor_que_1_e_rejeitada` |
| CT-143 | RF04 (AMB-09) | partição de equivalência | — | `GET /viagens?pagina=abc` e `?tamanho=abc` | 422 nas duas | sim | `test_pagina_e_tamanho_nao_numericos_sao_rejeitados` |
| CT-144 | RF04 | partição de equivalência | 3 viagens com data_partida: id1 = hoje+5, id2 = hoje+1, id3 = hoje+3 | `GET /viagens` | `itens` na ordem de `id`: 2, 3, 1 (data crescente) | sim | `test_listagem_ordenada_por_data_partida_crescente` |
| CT-145 | RF04 | partição de equivalência | 4 viagens: id1 = hoje+5, id2 = hoje+1, id3 = hoje+5, id4 = hoje+1 | `GET /viagens` | `itens` na ordem de `id`: 2, 4, 1, 3 (empate de data desempata por `id` crescente) | sim | `test_listagem_desempata_por_id_crescente` |
| CT-146 | RF04 | partição de equivalência | 3 viagens: id1 AGENDADA, id2 EM_TRANSITO, id3 CANCELADA | `GET /viagens?status=EM_TRANSITO` | 200; apenas o id2; `total_itens`=1 | sim | `test_filtro_por_status` |
| CT-147 | RF04 | partição de equivalência | — | `GET /viagens?status=XYZ` | 422; `campo`=`status` | sim | `test_status_inexistente_no_filtro_e_rejeitado` |
| CT-148 | RF04 | partição de equivalência | Uma viagem com placa ABC1234 | `GET /viagens?placa=abc-1234` | 200; a viagem aparece (a placa do filtro é normalizada como em RN01) | sim | `test_filtro_por_placa_normaliza_a_placa` |
| CT-149 | RF04 | partição de equivalência | Uma viagem com placa ABC1234 | `GET /viagens?placa=ZZZ9999` | 200; `itens`=[]; `total_itens`=0; `total_paginas`=0 | sim | `test_filtro_por_placa_sem_correspondencia_retorna_lista_vazia` |
| CT-150 | RF04 (AMB-09) | partição de equivalência | v1 (ABC1234, AGENDADA), v2 (ABC1234, CANCELADA), v3 (XYZ9A99, AGENDADA) | `GET /viagens?placa=ABC1234&status=AGENDADA` | 200; apenas v1 (filtros combinados com E); `total_itens`=1 e `total_paginas`=1 | sim | `test_filtros_combinados_usam_e` |

## 14. Ciclo de vida e alteração de status (RF05, RN09)

**Técnica:** transição de estados. **Riscos do plano:** R04.

Estados: AGENDADA, EM_TRANSITO, ENTREGUE, CANCELADA. Permitidas (200): AGENDADA→EM_TRANSITO, AGENDADA→CANCELADA e EM_TRANSITO→ENTREGUE. As outras 13 das 16 combinações, inclusive para o mesmo status, retornam 409 (premissa AMB-17: sem restrição de data).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-151 | RN09, RF05 | transição de estados | Viagem em AGENDADA (recém-criada) | PATCH status=`AGENDADA` | 409 (mesmo status); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[AGENDADA-AGENDADA]` |
| CT-152 | RN09, RF05 | transição de estados | Viagem em AGENDADA (recém-criada) | PATCH status=`EM_TRANSITO` | 200; `status`=`"EM_TRANSITO"` na resposta | sim | `test_transicao_permitida[AGENDADA-EM_TRANSITO]` |
| CT-153 | RN09, RF05 | transição de estados | Viagem em AGENDADA (recém-criada) | PATCH status=`ENTREGUE` | 409; corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[AGENDADA-ENTREGUE]` |
| CT-154 | RN09, RF05 | transição de estados | Viagem em AGENDADA (recém-criada) | PATCH status=`CANCELADA` | 200; `status`=`"CANCELADA"` na resposta | sim | `test_transicao_permitida[AGENDADA-CANCELADA]` |
| CT-155 | RN09, RF05 | transição de estados | Viagem em EM_TRANSITO (AGENDADA → EM_TRANSITO) | PATCH status=`AGENDADA` | 409; corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[EM_TRANSITO-AGENDADA]` |
| CT-156 | RN09, RF05 | transição de estados | Viagem em EM_TRANSITO (AGENDADA → EM_TRANSITO) | PATCH status=`EM_TRANSITO` | 409 (mesmo status); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[EM_TRANSITO-EM_TRANSITO]` |
| CT-157 | RN09, RF05 | transição de estados | Viagem em EM_TRANSITO (AGENDADA → EM_TRANSITO) | PATCH status=`ENTREGUE` | 200; `status`=`"ENTREGUE"` na resposta | sim | `test_transicao_permitida[EM_TRANSITO-ENTREGUE]` |
| CT-158 | RN09, RF05 | transição de estados | Viagem em EM_TRANSITO (AGENDADA → EM_TRANSITO) | PATCH status=`CANCELADA` | 409 (só AGENDADA pode ser cancelada); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[EM_TRANSITO-CANCELADA]` |
| CT-159 | RN09, RF05 | transição de estados | Viagem em ENTREGUE (AGENDADA → EM_TRANSITO → ENTREGUE) | PATCH status=`AGENDADA` | 409 (estado final); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[ENTREGUE-AGENDADA]` |
| CT-160 | RN09, RF05 | transição de estados | Viagem em ENTREGUE (AGENDADA → EM_TRANSITO → ENTREGUE) | PATCH status=`EM_TRANSITO` | 409 (estado final); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[ENTREGUE-EM_TRANSITO]` |
| CT-161 | RN09, RF05 | transição de estados | Viagem em ENTREGUE (AGENDADA → EM_TRANSITO → ENTREGUE) | PATCH status=`ENTREGUE` | 409 (mesmo status); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[ENTREGUE-ENTREGUE]` |
| CT-162 | RN09, RF05 | transição de estados | Viagem em ENTREGUE (AGENDADA → EM_TRANSITO → ENTREGUE) | PATCH status=`CANCELADA` | 409 (estado final); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[ENTREGUE-CANCELADA]` |
| CT-163 | RN09, RF05 | transição de estados | Viagem em CANCELADA (AGENDADA → CANCELADA) | PATCH status=`AGENDADA` | 409 (estado final); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[CANCELADA-AGENDADA]` |
| CT-164 | RN09, RF05 | transição de estados | Viagem em CANCELADA (AGENDADA → CANCELADA) | PATCH status=`EM_TRANSITO` | 409 (estado final); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[CANCELADA-EM_TRANSITO]` |
| CT-165 | RN09, RF05 | transição de estados | Viagem em CANCELADA (AGENDADA → CANCELADA) | PATCH status=`ENTREGUE` | 409 (estado final); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[CANCELADA-ENTREGUE]` |
| CT-166 | RN09, RF05 | transição de estados | Viagem em CANCELADA (AGENDADA → CANCELADA) | PATCH status=`CANCELADA` | 409 (mesmo status); corpo no formato padrão | sim | `test_transicao_nao_permitida_retorna_409[CANCELADA-CANCELADA]` |
| CT-167 | RN09 | transição de estados | Viagem recém-criada | PATCH EM_TRANSITO e depois PATCH ENTREGUE; depois `GET` | 200 e 200; o `GET` final mostra `status`=`ENTREGUE` (ciclo completo) | sim | `test_ciclo_completo_agendada_em_transito_entregue` |
| CT-168 | RF05 | funcional | Viagem recém-criada | PATCH status=`EM_TRANSITO` | 200 com a viagem atualizada: mesmo `id` e demais campos iguais ao criado, só o `status` muda | sim | `test_patch_retorna_a_viagem_atualizada` |
| CT-169 | RF05, RN09 | funcional | Viagem em ENTREGUE | PATCH status=`AGENDADA` (rejeitado); depois `GET` | 409; o `GET` mostra `status` ainda `ENTREGUE` | sim | `test_transicao_rejeitada_nao_altera_o_status` |
| CT-170 | RF05, S2 | partição de equivalência | Repositório vazio | PATCH `/viagens/99999/status` com status=`EM_TRANSITO` | 404; corpo no formato padrão | sim | `test_patch_viagem_inexistente_retorna_404` |
| CT-171 | RF05 (AMB-10) | partição de equivalência | Viagem existente | PATCH status=`PERDIDA` | 422; `campo`=`status`; o `status` da viagem não muda | sim | `test_patch_status_inexistente_retorna_422` |
| CT-172 | RF05 (AMB-10) | partição de equivalência | Viagem existente | PATCH com corpo `{}` (sem `status`) | 422; `campo`=`status` | sim | `test_patch_sem_status_retorna_422` |
| CT-173 | RF05 (AMB-08) | partição de equivalência | — | PATCH `/viagens/abc/status` com status=`EM_TRANSITO` | Status 404 ou 422; nunca 200 nem 5xx | sim | `test_patch_id_malformado_nao_retorna_sucesso_nem_erro_de_servidor` |

## 15. Disponibilidade do motorista (RN10)

**Técnica:** tabela de decisão. **Riscos do plano:** R05.

Condições: mesmo CPF (normalizado) × mesma data de partida × status da viagem existente (ativa = AGENDADA ou EM_TRANSITO; final = ENTREGUE ou CANCELADA). V1 = viagem existente com CPF-A (529.982.247-25) e data D = 2026-06-25. A nova viagem é o VIA base com os campos indicados.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-174 | RN10 | tabela de decisão | V1 em AGENDADA | VIA: CPF-A, data = D | 409; corpo no formato padrão; `GET /viagens` continua com `total_itens`=1 | sim | `test_motorista_com_viagem_agendada_na_mesma_data_retorna_409` |
| CT-175 | RN10 | tabela de decisão | V1 em EM_TRANSITO | VIA: CPF-A, data = D | 409 | sim | `test_motorista_com_viagem_em_transito_na_mesma_data_retorna_409` |
| CT-176 | RN10 | tabela de decisão | V1 em ENTREGUE | VIA: CPF-A, data = D | 201 (viagem final não bloqueia) | sim | `test_motorista_com_viagem_entregue_na_mesma_data_e_aceito` |
| CT-177 | RN10 | tabela de decisão | V1 em CANCELADA | VIA: CPF-A, data = D | 201 (viagem final não bloqueia) | sim | `test_motorista_com_viagem_cancelada_na_mesma_data_e_aceito` |
| CT-178 | RN10 | tabela de decisão | V1 em AGENDADA | VIA: CPF-A, data = 2026-06-26 (outra data) | 201 | sim | `test_mesmo_motorista_em_data_diferente_e_aceito` |
| CT-179 | RN10 | tabela de decisão | V1 em AGENDADA | VIA: CPF-B (123.456.789-09), data = D | 201 | sim | `test_motorista_diferente_na_mesma_data_e_aceito` |
| CT-180 | RN10 (AMB-18) | tabela de decisão | V1 criada com CPF-A "529.982.247-25" (com pontuação), em AGENDADA | VIA: CPF-A "52998224725" (sem pontuação), data = D | 409 (mesmo motorista) | sim | `test_conflito_de_motorista_ignora_pontuacao_do_cpf` |
| CT-181 | RN10, S5 | tabela de decisão | V1 em AGENDADA | VIA: CPF-A, data = D, mas com placa inválida ("XX") | 422 (e não 409): a validação vem antes da RN10 | sim | `test_validacao_422_tem_precedencia_sobre_conflito_409` |

## 16. Contrato de erro e entradas malformadas (Seções 2 e 5)

**Técnica:** partição de equivalência. **Riscos do plano:** R11.

Verifica o status e a estrutura de `erros`, nunca o texto de `mensagem` (premissa AMB-02). O valor de `campo` só é afirmado em 422 de corpo.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-182 | S2 | partição de equivalência | — | COT: tipo_veiculo = MOTO | 422; corpo `{"erros": [...]}` com lista não vazia; cada item tem `campo` e `mensagem` como textos não vazios | sim | `test_formato_de_erro_422_de_corpo` |
| CT-183 | S2 | partição de equivalência | — | `GET /viagens?tamanho=0` | 422 no mesmo formato (`erros` com `campo` e `mensagem` não vazios) | sim | `test_formato_de_erro_422_de_parametro_de_url` |
| CT-184 | S2 | partição de equivalência | Repositório vazio | `GET /viagens/99999` | 404 no formato padrão | sim | `test_formato_de_erro_404` |
| CT-185 | S2 | partição de equivalência | Viagem ENTREGUE | PATCH status=`AGENDADA` | 409 no formato padrão | sim | `test_formato_de_erro_409_de_transicao` |
| CT-186 | S2 | partição de equivalência | V1 em AGENDADA (CPF-A, D) | VIA: CPF-A, data = D | 409 no formato padrão | sim | `test_formato_de_erro_409_de_conflito_de_motorista` |
| CT-187 | S5 | partição de equivalência | — | COT e VIA: corpo vazio; corpo `[]`; corpo `null`; `{"tipo_veiculo": 5}`; JSON truncado. 5 entradas × 2 rotas | Status 422; nunca 5xx | sim | `test_entrada_malformada_nunca_causa_erro_de_servidor` |

## 17. Rotas de apoio (RF06)

**Técnica:** funcional. **Riscos do plano:** R12.

O reset é usado também como fixture de isolamento em todos os testes.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-188 | RF06 (AMB-11) | funcional | — | `GET /health` | 200; `status`=`"ok"`; `versao` é texto não vazio (valor não verificado) | sim | `test_health` (já existe em `test_exemplo.py`) |
| CT-189 | RF06 | funcional | 2 viagens criadas | `POST /api/v1/_teste/reset`; depois `GET /viagens` | 204 sem corpo; a listagem mostra `total_itens`=0 | sim | `test_reset_apaga_todas_as_viagens` |
| CT-190 | RF06 | funcional | Repositório vazio | `POST /api/v1/_teste/reset` | 204 | sim | `test_reset_sem_viagens_retorna_204` |
| CT-191 | RF06, RF03 | funcional | 1 viagem criada (id = X) | reset; depois `GET /viagens/X` | 404 | sim | `test_viagem_nao_existe_apos_o_reset` |

## 18. Casos exploratórios (não automatizados)

**Técnica:** palpite de erro (exploratório). **Riscos do plano:** R07.

Comportamentos que a especificação não define. Ficam fora da suíte de regressão para não gerar falso positivo; são executados à mão (curl ou `/docs`) e registrados.

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado | Autom. | Nome do teste |
|---|---|---|---|---|---|---|---|
| CT-192 | RF01 (AMB-05) | palpite de erro | — | COT: tipo_veiculo = "toco" e " TOCO " | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-193 | S5 (AMB-03) | palpite de erro | — | COT: distancia_km = "100" (texto numérico); peso_carga_kg = 1500.0; `null` em campos opcionais; campo extra no corpo; carga_perigosa = 1 | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-194 | RF04, RF05 (AMB-09, AMB-10) | palpite de erro | — | Status em minúsculas (`agendada`, `entregue`) no filtro e no PATCH | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-195 | RF04 (AMB-09) | palpite de erro | — | `GET /viagens?placa=XX` (placa de formato inválido) | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-196 | RF05 (AMB-10) | palpite de erro | — | PATCH em viagem inexistente com status inexistente (qual código prevalece?) | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-197 | RN03 (AMB-06) | palpite de erro | — | VIA: origem = "   "; origem "São Paulo" × destino "Sao Paulo"; espaços internos duplicados | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-198 | RN05 (AMB-14) | palpite de erro | — | COT: distancia_km = 1e2 (notação científica) | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-199 | RN02 (AMB-13) | palpite de erro | — | VIA: motorista_cpf com pontuação parcial (`123.456.78909`) ou espaços | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |
| CT-200 | RN10 (AMB-18) | palpite de erro | V1 em AGENDADA (placa P, CPF-A, data D) | VIA: mesma placa P, CPF-B, data D | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito (lacuna de negócio, vai ao relatório final) | não | — |
| CT-201 | RF02, RF06 (AMB-07) | palpite de erro | — | Reset e depois criar viagem: o `id` reinicia? Uma criação rejeitada consome `id`? | Indefinido na especificação: observar, registrar e levar ao time. Não vira defeito | não | — |

## Matriz de rastreabilidade

| Regra | Descrição | Casos | Qtd |
|---|---|---|---|
| RF01 | Cotar frete | CT-019; CT-022 a CT-029; CT-032; CT-059 a CT-061; CT-123; CT-125; CT-192 | 16 |
| RF02 | Agendar viagem | CT-008, CT-009; CT-020, CT-021; CT-027, CT-028; CT-033; CT-071; CT-082; CT-094; CT-110; CT-117 a CT-122; CT-124, CT-125; CT-201 | 20 |
| RF03 | Consultar viagem | CT-120; CT-127 a CT-129; CT-191 | 5 |
| RF04 | Listar viagens | CT-130 a CT-150; CT-194, CT-195 | 23 |
| RF05 | Alterar status | CT-151 a CT-166; CT-168 a CT-173; CT-194; CT-196 | 24 |
| RF06 | Rotas de apoio | CT-188 a CT-191; CT-201 | 5 |
| RN01 | Placa | CT-062 a CT-071 | 10 |
| RN02 | CPF do motorista | CT-072 a CT-082; CT-199 | 12 |
| RN03 | Nome, origem e destino | CT-083 a CT-094; CT-197 | 13 |
| RN04 | Tipos de veículo e capacidade | CT-001 a CT-009; CT-029 a CT-033; CT-044 a CT-047 | 18 |
| RN05 | Distância | CT-010 a CT-021; CT-048 a CT-050; CT-198 | 16 |
| RN06 | Frete mínimo | CT-034 a CT-054; CT-058; CT-118 | 23 |
| RN07 | Pedágio e total | CT-055 a CT-058; CT-118 | 5 |
| RN08 | Data de partida | CT-095 a CT-110 | 16 |
| RN09 | Ciclo de vida | CT-151 a CT-167; CT-169 | 18 |
| RN10 | Disponibilidade do motorista | CT-174 a CT-181; CT-200 | 9 |
| RN11 | Carga perigosa | CT-111 a CT-116 | 6 |
| S2 | Seção 2: formato padrão de erro | CT-059; CT-128; CT-170; CT-182 a CT-186 | 8 |
| S5 | Seção 5: validação (422) | CT-122 a CT-126; CT-181; CT-187; CT-193 | 8 |

**Regras sem caso:** nenhuma. As 17 regras (RF01 a RF06 e RN01 a RN11) têm pelo menos um caso.

### Casos por técnica

| Técnica | Casos |
|---|---|
| partição de equivalência | 78 |
| valor-limite | 63 |
| tabela de decisão | 18 |
| transição de estados | 17 |
| funcional | 15 |
| palpite de erro | 10 |