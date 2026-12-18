# Declaração de uso de IA

**Autor:** Daniel Dionísio de Oliveira

| Ferramenta (e modelo) | Tarefas em que usei | Como usei |
|---|---|---|
| Claude (Anthropic), modelo Claude Sonnet 5.5, pelo claude.ai |  T1 a T4 (análise, plano, casos de teste, automação), T5 (defeitos), T6 (revisão dos testes de IA), T7 (CI e README), T8 (relatório final e esta declaração) | Dei o enunciado e o modelo de cada tarefa e o assistente produziu os rascunhos. Para T5 e T6 ele abriu o pacote do desafio num ambiente próprio, subiu a API, executou as requisições e os testes e anotou os resultados. Em tudo fiz a leitura, testes manuais via terminal, correções e avaliei cada resposta. |

## Principais pedidos (prompts)
1. "Tenho que desenvolver casos de teste para essa aplicação, cobrindo o que foi feito a partir dos arquivos `01_analise_especifficacao.md` e o `02_plano_de_testes.md`, seguindo o padrão de projeto, conforme solicitado no T3.
2. "Preciso fazer a T5 (relatórios de defeitos), no modelo de `RELATORIO_DEFEITO.md`, estou no Windows" (com o log do `pytest`, 240 passed e 50 xfailed, e o enunciado da tarefa).
3. "Precisa adaptar para rodar: coloque no formato de Windows, como mandei no exemplo (`curl -i ... -d "{\"...\"}"`), só essa mudança em cada teste."
4. T7: "Crie uma pipeline do GitHub Actions que, a cada push, instale, rode a suíte com cobertura de `app` e publique os resultados; e escreva o README com como rodar localmente."
5. T8: o enunciado e o modelo do relatório final, com a declaração de uso de IA.

## O que conferi, corrigi ou descartei
- **Defeitos (T5):** os 17 defeitos foram reproduzidos com `curl` contra a API real antes de entrar no relatório. As contas esperadas (por exemplo, 332,00 e 2.628,00) foram recalculadas a partir das regras da especificação, e não copiadas da resposta do sistema. As linhas de código citadas como "causa provável" foram conferidas no `app/`.
- **Reprodução refeita:** a primeira tentativa de reproduzir o DEF-12 criou só 4 viagens, porque as datas usadas já tinham passado, e o resultado não valia. O assistente refez com datas futuras (11 viagens: `total_paginas` = 1 com a página 2 existindo).
- **Afirmações removidas:** frases que não tinham sido verificadas foram tiradas do relatório (um "efeito simétrico" no DEF-09 e a afirmação de que o limite efetivo seria hoje + 89). O percentual de CPFs afetados pelo DEF-07 (cerca de 17%) é cálculo de probabilidade, não medição, e está marcado como estimativa.
- **DEF-09:** só aparece entre 21h e 23h59 em Recife; foi reproduzido com o relógio congelado dos testes (`pytest --runxfail`), e o relatório informa isso.
- **Revisão dos testes de IA (T6):** apliquei as correções de DEF-02 e DEF-15 numa cópia do projeto e rodei os testes gerados: dois falharam (`848.00` contra `900.00`; `409` contra `200`), o que provou que eles travavam o defeito. Descobri que o CPF do teste de peso máximo é válido, mas é recusado pelo DEF-07, então o teste passava por motivo errado. As versões corrigidas rodam na suíte (257 passed, 54 xfailed).
- **Pipeline (T7):** os passos do workflow foram executados localmente numa cópia (resultado e cobertura de 99% conferidos) e o YAML foi validado.
- **Relatório final (T8):** os números (17 defeitos por severidade, 257/54 testes, 99% de linhas e 100% dos ramos, 201 casos, 18 ambiguidades, 15 riscos) foram contados nos arquivos e nas execuções, não estimados. A recomendação de NO-GO é minha, decorrente desses dados.

## Reflexão: onde a IA ajudou e onde atrapalhou
**Ajudou:** na identificação dos problemas e a velocidade de reproduzir os 17 defeitos com requisições reais e coletar evidências; em montar a prova por mutação de que dois testes de IA travavam defeitos; e em redigir a pipeline e os documentos no formato pedido.

**Atrapalhou ou exigiu cuidado:** os primeiros rascunhos incluíam detalhes não verificados (uma data que invalidou a reprodução do DEF-12, uma frase sem prova, um número de linha errado). Os testes gerados por IA do desafio mostram o risco principal: eles pegaram o valor da resposta do sistema como se fosse o esperado, e por isso passavam com os defeitos. A lição que apliquei foi tratar toda saída da IA como hipótese: reproduzir, recalcular pela especificação e só então aceitar.