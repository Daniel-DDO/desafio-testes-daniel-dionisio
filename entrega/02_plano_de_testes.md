# Plano de testes — RotaCerta v1.3

## 1. Objetivo e escopo

**Objetivo:** Avaliar se a versão 1.3 da API RotaCerta cumpre a especificação e está pronta para produção. O resultado são evidências (testes automatizados, relatórios de defeitos), uma suíte de regressão reutilizável e uma recomendação de liberação.

**Abordagem geral:** Caixa-preta guiada pela especificação: os resultados esperados saem da especificação.

### 1.1 Dentro do escopo

| Área | O que entra |
|---|---|
| Cotação (RF01) | Cálculo de frete e pedágio para os 5 tipos de veículo (RN04, RN06, RN07); validação de entrada (RN04, RN05, praças de pedágio); garantia de que a cotação não cria nem altera dados |
| Agendamento (RF02) | Validação de placa, CPF, nome, origem, destino e data (RN01, RN02, RN03, RN08); carga perigosa × MOPP (RN11); normalização do que é devolvido; valores financeiros iguais aos da cotação; `id` e `criada_em` |
| Consulta e listagem (RF03, RF04) | 404; filtros por `status` e `placa`; paginação, `total_paginas`, ordenação com desempate |
| Ciclo de vida (RF05, RN09) | As 16 combinações de transição; 404 e 422 do PATCH |
| Disponibilidade do motorista (RN10) | Conflito por CPF e data, status ativos × finais, precedência 422 antes de 409 |
| Contrato transversal (Seções 2 e 5) | Formato `{"erros": [{"campo", "mensagem"}]}` em 404, 409 e 422; campo obrigatório ausente e tipo incompatível geram 422; nenhuma entrada inválida pode causar 5xx |
| Rotas de apoio (RF06) | `GET /health` e `POST /_teste/reset` (204), usados também como fixture |
| Tempo | Regras que dependem de "hoje" em `America/Recife`, com relógio congelado |

### 1.2 Fora do escopo (e por quê)

| Item | Motivo | Destino |
|---|---|---|
| Desempenho e carga | A especificação não define SLA e os dados ficam em memória. Seria inventar requisito | Citado como lacuna no relatório final |
| Segurança e autenticação | Nenhuma rota exige autenticação na especificação. O reset apaga tudo sem controle (AMB-11) | Risco R12; não vira defeito, pois a especificação prevê o reset |
| Concorrência e consistência entre requisições simultâneas | A especificação é omissa e `TestClient` não cobre isso de forma confiável | Não testado; listado em "o que ficou sem teste" (T8) |
| Persistência e reinício do servidor | A especificação diz que reiniciar apaga tudo | Não testado |
| Interface `/docs` (Swagger) | Apoio ao teste manual, não é requisito | Usada só para exploração |
| Comportamentos indefinidos nas premissas do 01 (por exemplo `"100"` em campo numérico, `tipo_veiculo` em minúsculas, placa inválida no filtro, `null` em opcionais) | Sem requisito, qualquer asserção seria opinião | Apenas exploratório; reportado como lacuna, não como defeito |
| Regra de negócio não pedida: mesma placa em duas viagens ativas no mesmo dia (AMB-18) | A especificação não proíbe | Lacuna no relatório final |

## 2. Análise de riscos

**Método.** Probabilidade (P) e Impacto (I) em escala 1 a 3 (1 = baixa, 2 = média, 3 = alta). Pontuação = P × I. **P1** = 6 ou 9, **P2** = 3 ou 4, **P3** = 1 ou 2.

- **Probabilidade** considera a complexidade da regra (quantidade de limites e combinações), o uso de aritmética delicada (decimal, arredondamento, fuso) e a clareza da especificação (ambiguidade aumenta o risco).
- **Impacto** considera dinheiro cobrado errado, viagem de carga perigosa mal liberada, agendamento duplicado e recusa de operação legítima.

| ID | Risco | P | I | Prioridade | Como será tratado |
|---|---|---|---|---|---|
| R01 | **Cálculo de frete e pedágio errado** (RN04, RN06, RN07): arredondamento "meio para cima", ordem das operações (acréscimo de 20% só sobre a distância, desconto de 10% sobre o frete completo), limiar de 1.000 km, eixos de cada um dos 5 tipos. Muitas combinações e dinheiro envolvido (AMB-15, AMB-16) | 3 | 3 | **P1 (9)** | Oráculo independente com `Decimal` e `ROUND_HALF_UP`. Tabela de decisão (perigosa × distância ≥ 1000). Todos os 5 tipos × com e sem perigosa × abaixo e acima de 1000 km. Valor-limite 999.9 / 1000 / 1000.1. Casos de empate exato (por exemplo VUC, 1007.5 km: 2,10 × 1007,5 + 80 = 2195,75; − 10% = 1976,175 → `1976.18`). Pedágio para os 5 tipos |
| R02 | **Limites numéricos mal implementados** (peso ≤ carga máxima do tipo, distância 1 a 3.000 com 1 casa decimal, praças 0 a 50). Erro de "maior ou igual" é clássico e rejeita carga legítima ou aceita carga acima da capacidade (AMB-04, AMB-14) | 3 | 2 | **P1 (6)** | Valor-limite por tipo: 0, 1, máximo−1, máximo, máximo+1 (5 tipos). Distância: 0.9, 1, 3000, 3000.1, 100.25. Praças: −1, 0, 50, 51. Em cotação **e** em agendamento |
| R03 | **Janela de data e fuso** (RN08): limites hoje e hoje+90, e "hoje" em Recife enquanto o relógio é UTC. Entre 00:00 e 02:59 UTC as datas divergem (AMB-01) | 3 | 2 | **P1 (6)** | Relógio congelado via `monkeypatch` em `app.relogio.agora_utc`. Valor-limite: ontem, hoje, hoje+90, hoje+91. Instantes de virada (02:30 UTC e 03:30 UTC). Nenhum teste usa a data real |
| R04 | **Transições de status incorretas** (RN09): cancelar viagem em trânsito, sair de estado final, mesmo status | 2 | 3 | **P1 (6)** | Teste de transição de estados: as 16 combinações (3 aceitas, 13 com 409) e um ciclo completo. 404 e 422 do PATCH |
| R05 | **Agendamento duplicado do motorista** (RN10): comparação por CPF normalizado, status ativos × finais, data. Falha gera conflito operacional | 2 | 3 | **P1 (6)** | Tabela de decisão (mesmo CPF × mesma data × status da viagem existente). CPF com e sem pontuação. Libera após cancelar e entregar. Bloqueia com `EM_TRANSITO`. 422 antes de 409 |
| R06 | **Carga perigosa liberada sem MOPP** (RN11), inclusive com `motorista_mopp` omitido (padrão `false`) | 2 | 3 | **P1 (6)** | Tabela de decisão (perigosa × MOPP verdadeiro, falso, omitido). Checa o campo no erro (AMB-02) |
| R07 | **Falsos positivos por ambiguidade** da especificação (risco do próprio trabalho) | 3 | 2 | **P1 (6)** | Cada teste só afirma o que a especificação define. Casos indefinidos ficam no exploratório. Premissas do 01 documentadas e testes que dependem delas identificados por docstring (`Premissa: AMB-xx`) |
| R08 | **Testes instáveis por dependência de data e hora** (risco do próprio trabalho) | 2 | 3 | **P1 (6)** | Fixture de relógio congelado em todo teste de data; datas relativas ao relógio congelado. Rodar a suíte duas vezes e em instantes diferentes para conferir |
| R09 | **Listagem e paginação erradas** (RF04): `total_paginas` (0 itens, múltiplo exato, não múltiplo), ordenação com empate de data, filtro por placa normalizada, filtros combinados, `pagina` além do total | 2 | 2 | **P2 (4)** | Partição de equivalência e valor-limite: `tamanho` 0/1/50/51, `pagina` 0/1. Massa de dados controlada (23 itens, por exemplo) |
| R10 | **Validação de placa e CPF falha** (RN01, RN02): hífen, minúsculas, espaços, Mercosul, dígito verificador com resto 10, 11 dígitos iguais, zeros à esquerda | 2 | 2 | **P2 (4)** | Partição de equivalência. Gerador de CPF próprio como oráculo (não reutiliza o código do sistema). Armazenamento normalizado conferido na resposta |
| R11 | **Contrato de erro inconsistente** (Seções 2 e 5): formato diferente do padrão em 404, 409 e 422; vários campos inválidos listados como um só; entrada malformada causando 500 | 2 | 2 | **P2 (4)** | Teste transversal do formato. POST com vários campos inválidos (uma entrada por campo). Entradas malformadas (JSON inválido, tipo errado, campo ausente): resposta 422, nunca 5xx |
| R12 | **Rota de reset exposta em produção** sem autenticação (RF06, AMB-11) | 1 | 3 | **P2 (3)** | Smoke test do 204 e do efeito (apaga viagens). A exposição em produção vai ao relatório final como risco, não como defeito |
| R13 | **Dados devolvidos no agendamento incorretos** (RF02): placa e CPF normalizados, `status` = `AGENDADA`, valores iguais aos da cotação, `id` sequencial, `criada_em` | 2 | 2 | **P2 (4)** | Partição de equivalência. Compara a resposta do POST com o GET e com a cotação equivalente. `id` só em termos relativos (AMB-07) |
| R14 | Concorrência e estado em memória | 1 | 2 | P3 (2) | Aceito, fora do escopo (1.2) |
| R15 | Desempenho e carga | 1 | 1 | P3 (1) | Aceito, fora do escopo (1.2) |

**Priorização decorrente.** O esforço de automação (T4) é distribuído assim: **P1 ≈ 60%**, **P2 ≈ 30%**, **P3 ≈ 10%** (exploratório e itens de apoio). Os testes são escritos nessa ordem, de P1 para P3. Se o tempo acabar, o que fica sem teste são os itens de menor prioridade, e isso é registrado no relatório final.

## 3. Abordagem

### 3.1 Níveis e tipos de teste

- **Nível único relevante: sistema, via API.** O sistema é pequeno (cerca de 400 linhas), sem integrações externas e sem banco. Os testes chamam a API em processo com `TestClient` do FastAPI. Não há servidor rodando.
- **Testes unitários isolados** dos módulos internos não são escritos. As regras são exercitadas pela API. A cobertura de linhas e de ramos de `app/` (pytest-cov) mostra o que a suíte não alcançou.
- **Tipos:** funcional, negativo (entradas inválidas), valor-limite, contrato (formato de erro) e regressão (suíte executável). Não funcionais: ver 1.2.

### 3.2 Técnicas de projeto de casos

| Técnica | Onde será aplicada |
|---|---|
| **Partição de equivalência** | `tipo_veiculo` (5 válidos, 1 desconhecido, ausente); placa (antiga, Mercosul, minúscula, com hífen, espaços, inválidas); CPF (com e sem pontuação, inválidos); nome, origem e destino; tipos de dado inválidos; filtros de listagem |
| **Análise de valor-limite** | Peso (por tipo), distância (1, 3000 e 1000 para o desconto), praças (0 e 50), nome (0, 1, 100, 101), data (hoje e hoje+90), `tamanho` (1 e 50), `pagina` (1) |
| **Tabela de decisão** | Frete (perigosa × distância ≥ 1000); RN11 (perigosa × MOPP); RN10 (mesmo CPF × mesma data × status da viagem existente) |
| **Teste de transição de estados** | RN09: as 16 combinações e um ciclo completo |
| **Teste com oráculo independente** | Frete, pedágio e total calculados na suíte com `Decimal`, a partir das tabelas da especificação (copiadas para o teste, sem importar `app.config`); CPFs gerados por função própria |
| **Adivinhação de erros (exploratório)** | Unicode, espaços estranhos, notação científica, `null`, campos extras, números grandes, ids malformados |

### 3.3 Automatizado × manual e exploratório

- **Automatizado (cerca de 85% do esforço):** tudo que tem resultado esperado determinístico na especificação. Tudo roda com o comando `pytest` na raiz. Convenção de defeitos: `@pytest.mark.xfail(reason="DEF-NN: ...")`, com `xfail_strict = true`.
- **Manual / exploratório (cerca de 30 minutos, com tempo fixo):** três roteiros curtos.
  1. Entradas estranhas e tipos de dado (premissas AMB-03, AMB-05, AMB-14).
  2. Fluxos de ponta a ponta no `/docs`: cotar, agendar, consultar, mudar status, listar.
  3. Comportamentos que a especificação não define (AMB-06, AMB-09, AMB-12, AMB-13). Os achados viram pergunta ao time, não defeito.
- **Reprodução de defeitos:** todo defeito é confirmado por `curl` ou por teste antes de ser relatado. Só entra no relatório o que foi reproduzido.

### 3.4 Organização da suíte (`tests/`)

| Arquivo | Conteúdo | Riscos |
|---|---|---|
| `conftest.py` | fixture `client` (já com reset), fixture de relógio congelado, construtor de payload válido | todos |
| módulo de oráculos | cálculo de frete e pedágio com `Decimal`, gerador de CPF válido, tabelas da RN04 | R01, R10 |
| `test_cotacao_calculo.py` | RN06, RN07: todos os tipos, empates, limiar de 1000 km | R01 |
| `test_cotacao_validacao.py` | RN04, RN05, praças, tipos de dado | R02, R11 |
| `test_viagem_criacao.py` | RF02, RN01 a RN03, RN11, dados devolvidos | R06, R10, R13 |
| `test_viagem_data.py` | RN08 com relógio congelado e virada UTC/Recife | R03, R08 |
| `test_viagem_motorista.py` | RN10 | R05 |
| `test_viagem_status.py` | RF05, RN09 | R04 |
| `test_listagem.py` | RF03, RF04 | R09 |
| `test_formato_erro.py` | Seções 2 e 5 | R11 |
| `test_apoio.py` | RF06 | R12 |
| testes corrigidos da T6 | versões revisadas dos testes de `revisao_ia/` | conforme o caso |

**Convenções.** Nome descritivo do comportamento esperado (como `test_peso_igual_a_carga_maxima_e_aceito`), reservado em `entrega/03_casos_de_teste.md`. Docstring com `Cobre: CT-nnn, RNxx` e, quando houver, `Premissa: AMB-xx`. Isso alimenta a coluna "Testes afetados" do `01` e a matriz de rastreabilidade da T3. Parametrização com `pytest.mark.parametrize` e `ids` legíveis. Nenhum teste depende de outro nem da ordem de execução.

## 4. Ambiente e dados de teste

**Ambiente.**
- Python 3.11 ou superior, com as versões fixadas em `requirements.txt` (FastAPI 0.115.6, pytest 8.3.4, pytest-cov 6.0.0, httpx 0.28.1).
- Execução local (ambiente virtual) e em integração contínua (GitHub Actions, Ubuntu, T7). Sem servidor, sem rede e sem banco: o repositório em memória é limpo antes e depois de cada teste.
- Ferramentas complementares, só se sobrar tempo e em pasta separada: `curl` e `/docs` para reprodução manual; Schemathesis como exploração opcional. Elas não substituem a suíte principal.

**Dados de teste.**
- 100% fictícios, conforme REGRAS.md, seção 8: placas inventadas, nomes genéricos, CPFs gerados por algoritmo (nunca reais).
- **Relógio:** um instante fixo escolhido para os testes (por exemplo, 15:00 UTC de uma data de referência). Todas as datas de partida são calculadas a partir dele. Instantes de virada (02:30 UTC e 03:30 UTC) em testes específicos de RN08.
- **Oráculo do frete:** tabela da RN04 copiada para a suíte. Resultados esperados com `Decimal` e `ROUND_HALF_UP`, escritos como texto com duas casas.
- **CPFs:** função própria de geração, incluindo casos de resto 10, zeros à esquerda, dígitos iguais e dígito verificador errado.
- **Massa de listagem:** conjunto pequeno e controlado criado pela API em cada teste (por exemplo 23 viagens, com datas repetidas para testar o desempate por `id`).
- **Isolamento:** reset por fixture em todos os testes; o `id` nunca é assumido em valor absoluto (AMB-07).

## 5. Critérios de entrada, de saída e de suspensão

**Entrada (para começar a automatizar).**
- Pacote extraído, ambiente instalado e `pytest` verde com os 3 testes de exemplo.
- Primeiro commit com o pacote original, antes de qualquer alteração.
- Especificação lida por inteiro e análise `01` com as premissas escritas.

**Saída.**
1. `pytest` na raiz termina **sem falhas e sem erros**, aceitando só `passed` e `xfailed`.
2. Todos os riscos P1 (R01 a R08) têm testes automatizados, incluindo todos os valores-limite listados.
3. Cada regra RF01 a RF06 e RN01 a RN11 tem pelo menos um caso na matriz de rastreabilidade (T3) e, quando automatizável, um teste. O que não for automatizado fica justificado.
4. Cada `xfail` cita um `DEF-NN` com relatório reproduzível. Defeito sem reprodução não é relatado.
5. Nenhum teste sem `xfail` afirma comportamento indefinido: falso positivo é critério de falha.
6. Cobertura de `app/` medida com `--cov=app --cov-branch`, usada como **indicador** (meta de referência: 90% de linhas). O que ficar abaixo é explicado no relatório final. Cobertura alta não substitui a análise de riscos.
7. Documentos 01 a 07, pipeline (T7) verde e `README.md` atualizados; `app/` e `revisao_ia/` sem alteração; tag `entrega-final` enviada.

**Suspensão e retomada.**

| Condição de suspensão | Ação |
|---|---|
| Ambiente quebrado (suíte não executa, dependência indisponível) | Parar a escrita de testes e corrigir o ambiente primeiro. Retoma quando `pytest` rodar |
| Defeito bloqueante (por exemplo 500 em toda rota) | Registrar o defeito, marcar como `xfail` e testar o restante |
| Teste instável (resultado muda entre execuções) | Suspender o teste e achar a causa (relógio, ordem, estado) antes de continuar |
| Mudança de especificação ou pacote | Reavaliar premissas (01) e riscos (este plano) |
| Faltam 30 minutos para o fim | Congelar novos testes; fechar relatório, `pytest` final, tag e formulário |

## 6. Cronograma (dentro das 10 horas) e métricas de acompanhamento

### 6.1 Cronograma


| Etapa | Tempo | Entrega / marco |
|---|---|---|
| Preparação (ambiente, primeiro commit, leitura da especificação e do código) | 0h15 | `pytest` verde; commit do pacote original |
| T1: análise da especificação | 0h45 | `01` com premissas (revisar a coluna "Testes afetados" ao final) |
| T2: plano de testes | 0h45 | este documento |
| T3 + T4, onda P1 (R01 a R08) | 2h30 | testes de cálculo, limites, data, status, RN10, RN11; primeiros `xfail`; **push** |
| T3 + T4, onda P2 (R09 a R13) | 1h30 | listagem, placa e CPF, formato de erro, dados devolvidos, reset; **push** |
| Exploratório (roteiros do 3.3) | 0h30 | achados convertidos em defeito (se reproduzidos) ou em pergunta ao time |
| T5: relatórios de defeitos | 1h15 | `04_defeitos.md`, escrito durante as ondas e consolidado aqui |
| T6: revisão dos testes de IA | 0h45 | `05_revisao_testes_ia.md` e versões corrigidas em `tests/` |
| T7: pipeline e README | 0h30 | `.github/workflows/testes.yml` verde; push |
| T8: relatório final e uso de IA | 0h30 | `06` e `07` |
| Reserva e verificação final | 0h30 | `pytest` final, conferência de `app/` e `revisao_ia/`, tag, formulário |
| **Total** | **10h00** | |

**Pushes:** pelo menos um a cada 2 horas e um ao fim de cada onda, com commits pequenos e mensagens descritivas.

### 6.2 Métricas de acompanhamento

| Métrica | Como medir | Meta |
|---|---|---|
| Resultado da suíte | `passed`, `xfailed`, `failed` e `error` na saída do `pytest` | 0 `failed`, 0 `error` |
| Cobertura de requisitos | Regras (17: RF01 a RF06 e RN01 a RN11) com pelo menos um teste automatizado, pela matriz de rastreabilidade | 100%, ou justificativa |
| Cobertura de riscos | Riscos P1 e P2 com testes escritos, em relação ao total | P1 100%; P2 ≥ 80% |
| Cobertura de código | `pytest --cov=app --cov-branch --cov-report=term-missing` | ≈ 90% (indicador) |
| Casos projetados × automatizados | Contagem na T3 | Acompanhar a diferença |
| Defeitos por severidade | Lista em `04_defeitos.md` | Todos reproduzidos |
| Defeitos relatados × reproduzidos | Verificação antes de relatar | 100% (zero falso positivo) |
| Estabilidade | Suíte executada 2 vezes seguidas, com instantes de relógio diferentes | Mesmo resultado |
| Ritmo | Etapa concluída × tempo planejado (6.1), verificado a cada push | Desvio > 20% numa etapa leva a cortar P3 |