# Relatório de testes — RotaCerta v1.3

**Para:** gerente de produto · **Data:** 18/12/2026 · **Autor:** Daniel Dionísio de Oliveira

## Resumo
A versão 1.3 **não está pronta para produção**. Encontrei **17 defeitos reais**, todos reproduzidos na API em execução: 5 de severidade alta, 10 média e 2 baixa. Os mais graves afetam dinheiro (frete de carga perigosa e pedágio do BITREM cobrados errado), conformidade (carga perigosa aceita sem motorista com curso MOPP) e operação (motorista com duas viagens ativas na mesma data; CPFs válidos recusados). **Recomendo não liberar** até corrigir os 5 defeitos de severidade alta, o que parece barato: as causas estão localizadas em uma ou poucas linhas de código.

## O que foi testado e como
- **Análise da especificação:** 18 ambiguidades e lacunas registradas, cada uma com a pergunta ao time e a premissa adotada.
- **Plano baseado em risco:** 15 riscos priorizados; os de maior prioridade (valores monetários, regras de CPF/placa, data e fuso, ciclo de status, disponibilidade do motorista) têm valores-limite testados.
- **201 casos de teste** documentados e **311 testes automatizados** (pytest, sem depender de data real, com relógio congelado e oráculo de cálculo independente do sistema): 257 passam e 54 são "falhas esperadas" (`xfail`), cada uma ligada a um defeito.
- Revisão de 8 testes gerados por IA: nenhum estava correto como entregue; dois afirmavam o comportamento defeituoso do sistema. Corrigidos em `tests/`.
- Pipeline no GitHub Actions (Python 3.11 e 3.12): roda os testes a cada push, mede cobertura e publica log, resumo e relatórios.

## Defeitos encontrados por severidade
| Severidade | Quantidade | IDs |
|---|---|---|
| Crítica | 0 | — |
| Alta | 5 | DEF-02, DEF-05, DEF-07, DEF-11, DEF-14 |
| Média | 10 | DEF-01, DEF-03, DEF-06, DEF-08, DEF-09, DEF-10, DEF-12, DEF-13, DEF-15, DEF-16 |
| Baixa | 2 | DEF-04, DEF-17 |

**Os de severidade alta, em linguagem de negócio:**
- **DEF-02:** toda carga perigosa é cobrada a mais (o acréscimo de 20% incide também sobre carga e descarga; ex.: R$ 348,00 em vez de R$ 332,00).
- **DEF-05:** todo pedágio de BITREM é cobrado a menos (6 eixos em vez de 7: R$ 44,40 em vez de R$ 51,80 por praça).
- **DEF-07:** CPFs válidos com dígito verificador 0 são recusados, e o motorista não pode ser agendado (estimativa por cálculo: cerca de 17% dos CPFs válidos).
- **DEF-11:** carga perigosa é aceita bastando omitir o campo do curso MOPP.
- **DEF-14:** motorista com viagem em trânsito pode ser agendado de novo na mesma data.

Os demais: erros em limites (peso máximo, 1.000 km, 90 dias), validações (placa em minúsculas, CPF com dígitos repetidos), paginação, transição de status, erro 500 em status inexistente e formato do 404. Detalhes, passos de reprodução e severidade justificada estão em `entrega/04_defeitos.md`.

## Cobertura alcançada e o que ficou sem teste
**Cobertura de `app/`: 99% das linhas e 100% dos ramos medidos** (única linha não executada: a leitura do relógio real, substituída pelo relógio congelado nos testes). A pipeline reprova abaixo de 90%.

Cobertura alta **não** prova ausência de defeitos: com 99% ainda há 17 defeitos, e a suíte os detecta porque os valores esperados vêm da especificação, não do código.

**Ficou sem teste (decisão do plano):**
- Segurança e autenticação, concorrência entre requisições simultâneas, desempenho e carga, e persistência (a especificação diz que reiniciar apaga tudo).
- Comportamentos que a especificação não define, como `"100"` em campo numérico, `tipo_veiculo` em minúsculas, placa inválida no filtro, `null` em campos opcionais e campos extras no corpo. Não viraram teste automatizado, para evitar falsos positivos; dependem de decisão do produto.

## Riscos remanescentes
1. **Rota de reset exposta:** `POST /api/v1/_teste/reset` apaga todas as viagens sem autenticação. Se for publicada, qualquer pessoa pode apagar a base. Não é defeito (está na especificação), mas deve ser desativada ou protegida em produção.
2. **Premissas não confirmadas:** os testes seguem 18 interpretações da especificação (por exemplo, fuso de Recife como UTC-3 fixo). Se o negócio decidir diferente, alguns testes precisam mudar.
3. **Correções mexem em código financeiro:** o cálculo de frete e pedágio usa ponto flutuante (origem do DEF-04). Ao corrigir DEF-02, 03 e 05, convém migrar o cálculo para `Decimal` e re-testar todos os valores.
4. **Concorrência não testada:** o repositório em memória com bloqueio apenas na escrita nunca foi exercitado com requisições simultâneas.
5. **Distância absurdamente grande causa erro 500:** uma cotação com `distancia_km` enorme (por exemplo, `1e30`) devolve 500 em vez de 422 (RN05 e Seção 5 da especificação). A causa provável é a verificação de casas decimais em `app/regras.py`, que falha com números muito grandes.

## Recomendação sobre a liberação
**Não liberar a v1.3 no estado atual (NO-GO). Liberar após a correção e o re-teste dos 5 defeitos de severidade alta.**

**Justificativa:** esses cinco defeitos afetam o faturamento de todas as cargas perigosas e de todos os BITREM, abrem uma brecha em regra de segurança (MOPP), permitem alocar o mesmo motorista duas vezes e impedem agendar uma parcela relevante dos motoristas. Cada um ocorre em fluxos comuns, não em casos raros, e há risco de cobrança incorreta a clientes.

**Condições de saída:** (1) corrigir DEF-02, 05, 07, 11 e 14; (2) rodar a suíte: os testes `xfail` desses defeitos passam a acusar "XPASS" (a configuração é estrita), basta remover a marcação; (3) nenhum teste com falha e cobertura ≥ 90%.

**Recomendação adicional:** incluir na mesma entrega os defeitos médios DEF-01, 03, 12, 15 e 16, que também têm correção pequena. Os demais podem ir em uma versão 1.3.1, com prazo definido.