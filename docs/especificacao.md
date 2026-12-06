# Especificação

Primeira versão, enxuta. As regras de negócio (`RN-xx`) da primeira versão estão na seção 5. Os requisitos de tela (`RF-xx`) estão na seção 7. Os números de RN e RF removidos não são reaproveitados.

## 1. Objetivo e escopo

Aplicação web para uma família estudar viagens possíveis e decidir qual fazer, gerenciar os gastos da viagem escolhida e manter o histórico das viagens concluídas com seus custos.

Na primeira versão:

- Viagens, com nome, número de pessoas e datas de início e fim (exceto em stand-by).
- Destinos de cada viagem, com país e cidade.
- Roteiro dia a dia, com atividades ligadas a gastos.
- Gastos por categoria, efetivos (já pagos) ou planejados (ainda não efetivados).
- Viagens possíveis e planejadas, em estudo antes de decidir. A comparação é avaliação subjetiva do usuário.
- Viagens em stand-by (adiadas ou congeladas), sem datas, com o número de dias informado, editáveis com gastos e roteiro por dia numerado, que podem voltar ao planejamento.
- Viagens em planejamento, com os gastos somados ao longo da pesquisa.
- Viagens concluídas, agrupadas por ano, com os gastos.
- Resumo de gastos por ano, das viagens em planejamento e das concluídas.
- Classificação da viagem como nacional ou internacional (rótulo e filtro).
- Gastos em qualquer moeda, com cotação sugerida por API e editável pelo usuário.

Fora da primeira versão:

- Divisão de despesas entre participantes.
- Checklists de reservas.
- Gráficos e relatórios.
- Orçamento (total ou por categoria).
- IOF, calculado ou estimado.
- Spread cambial do banco ou da operadora.

## 2. Usuários e acesso

- Um único espaço compartilhado da família.
- As contas são criadas pelo administrador. Não há cadastro por conta própria.
- Todo membro autenticado vê e edita todas as viagens. Não há papéis por viagem.

## 3. Moeda

- A viagem é gerida e apresentada em BRL.
- Um gasto pode ser lançado em qualquer moeda. A cotação é sugerida por API e pode ser alterada pelo usuário.
- O valor em BRL é gravado no momento do lançamento. Mudanças posteriores de cotação não alteram relatórios passados.

## 4. Glossário

| Termo | Significado |
|---|---|
| Viagem | Plano com nome, destinos, roteiro e gastos. Tem data de início e data de fim, exceto em stand-by. |
| Viagem possível | Viagem em planejamento, ainda não escolhida, com data de início e fim, usada para comparar opções. |
| Stand-by | Viagem adiada ou congelada, sem datas de início e fim e fora das telas de planejamento. Informa quantos dias teria e pode ser editada com gastos e roteiro em dias numerados (dia 1, dia 2 e assim por diante). |
| Destino | Local visitado em uma viagem, com país e cidade. |
| Dia do roteiro | Um dia da viagem com suas atividades. |
| Categoria | Tipo de gasto (por exemplo, hospedagem, transporte, alimentação). |
| Gasto | Valor lançado em uma viagem, antes, durante ou depois dela, com categoria, moeda e valor. Pode ser efetivo ou planejado. |
| Gasto efetivo | Gasto já pago. |
| Gasto planejado | Gasto previsto, ainda não efetivado. |
| Número de pessoas | Quantas pessoas fazem a viagem, de 1 a 4. |
| Cotação | Taxa para converter uma moeda em BRL. Sugerida por API e editável pelo usuário. |
| País | Código ISO 3166-1 alfa-2 de um destino (por exemplo, BR, US). |
| Moeda | Código ISO 4217 de um gasto (por exemplo, BRL, USD, EUR). |
| Viagem internacional | Viagem com pelo menos um destino fora do Brasil. As demais são nacionais. |
| Forma de pagamento | Cartão de crédito, cartão de débito, cartão pré-pago, dinheiro ou Pix. |
| Cartão pré-pago | Forma de pagamento com cartão carregado antes de gastar. |

## 5. Regras de negócio

Os números das regras não são reaproveitados. As regras RN-09 a RN-12, RN-15, RN-19 e RN-20 (IOF, orçamento e custo cancelável) deixaram de existir com a mudança de escopo. As regras RN-13, RN-14, RN-16, RN-17, RN-22 e RN-28 (saldos de cartão pré-pago e dinheiro) deixaram de existir com a remoção da funcionalidade de saldos.

**Viagem e destinos**

- RN-01: cada destino tem um país, informado pelo código ISO 3166-1 alfa-2, e uma cidade dentro desse país. Ao cadastrar um destino, o país (padrão: Brasil) e a cidade são sempre informados. Destinos importados do banco antigo podem estar sem cidade.
- RN-02: uma viagem é internacional se pelo menos um destino tem país diferente de BR; as demais são nacionais. Viagens com destinos mistos são internacionais. A classificação é derivada dos destinos, serve como rótulo e filtro e não restringe moedas.
- RN-03: toda viagem tem data de início e data de fim, exceto a viagem em stand-by, que pode não ter datas. A data de fim não pode ser anterior à data de início. A data de fim não conclui nem fecha a viagem: isso exige confirmação do usuário.
- RN-04: gastos podem ter data anterior à data de início da viagem.
- RN-05: viagens possíveis podem ser criadas em quantidade para estudo. A comparação entre elas é avaliação subjetiva do usuário; o sistema não define critérios.
- RN-06: viagem concluída fica no histórico, com seus custos totais.

**Moeda e cotação**

- RN-07: cada gasto tem uma moeda ISO 4217. A moeda sugerida é a moeda do país do destino.
- RN-08: a cotação é sugerida por API externa e pode ser alterada pelo usuário. A cotação usada é gravada no lançamento. No cartão de crédito, cada gasto tem a sua própria cotação.

**Viagem, gastos e planejamento**

- RN-18: a viagem está em um de três estados: stand-by, em planejamento ou concluída. A viagem em stand-by não tem data obrigatória, não aparece nas telas de planejamento e pode ser editada com gastos e roteiro em dias numerados (dia 1, dia 2 e assim por diante). Ela volta ao planejamento quando o usuário a inclui nele. As mudanças de estado permitidas são: stand-by para em planejamento; em planejamento para stand-by ou para concluída; concluída para em planejamento (reabrir). Uma viagem em stand-by só é concluída depois de voltar ao planejamento. Ao ir para stand-by, as datas da viagem são apagadas e a data de cada atividade vira o número do dia (dia 1 é a data de início); atividades anteriores à data de início mantêm a data. Ao voltar ao planejamento, o usuário informa as datas de início e fim, e o dia N de cada atividade vira a data de início mais N − 1 dias.
- RN-21: qualquer membro autenticado pode excluir dados lançados por outro membro.
- RN-23: a página de viagens concluídas é agrupada por ano e mostra o total gasto de cada ano. A página de planejamento mostra o total gasto por ano nas viagens em planejamento. Esses totais somam gastos efetivos e planejados. O ano de uma viagem é o ano da data de fim. Viagens em stand-by ficam fora desses totais.
- RN-24: uma atividade do roteiro pode ter vários gastos ligados a ela, para lançar os valores diretamente na atividade. Cada gasto pode ser ligado a no máximo uma atividade, ou a nenhuma.
- RN-25: cada gasto tem uma categoria.
- RN-26: cada gasto tem uma situação: efetivo (já pago) ou planejado (previsto, ainda não efetivado). Efetivar um gasto planejado pode corrigir valor, moeda e cotação; o valor em BRL é recalculado e gravado de novo.
- RN-27: uma viagem não pode ser concluída enquanto tiver gasto planejado. Antes de concluir, cada gasto planejado precisa ser efetivado ou excluído.
- RN-29: toda viagem tem um número de pessoas, de 1 a 4. Ao criar a viagem, o padrão é 2. O número pode ser alterado depois, na edição da viagem.
- RN-30: a data de uma atividade do roteiro deve estar dentro do período da viagem (entre a data de início e a data de fim, inclusive). Fora do stand-by, o formulário de atividade só oferece datas desse período. Em stand-by a viagem não tem datas, então a atividade continua usando o dia numerado (RN-18).
- RN-31: a viagem em stand-by informa quantos dias teria, de 1 a 90. O roteiro em stand-by só oferece esses dias numerados, e o dia da atividade não pode passar do total. Fora do stand-by o total de dias vem das datas (início e fim, inclusive) e não é informado à mão. Ao mover uma viagem para stand-by, o total de dias é calculado a partir das datas antes de apagá-las; ao voltar ao planejamento, o total informado é descartado, porque as datas passam a definir a duração.

**Saldo (removido)**

- RN-13, RN-14, RN-16, RN-17, RN-22 e RN-28 foram removidas com a funcionalidade de saldos. Os números não são reaproveitados.

## 6. Decisões em aberto

- Nenhuma decisão em aberto no momento.

## 7. Requisitos funcionais

Cada requisito cita as regras de negócio em que se baseia. Todas as telas exigem usuário autenticado (RF-02).

**Acesso**

- RF-01: o usuário entra com nome de usuário e senha. As contas são criadas pelo administrador (seção 2).
- RF-02: qualquer tela, sem login, redireciona para a tela de login.
- RF-03: o usuário autenticado pode sair, encerrando a sessão.

**Viagens**

- RF-04: lista de viagens em planejamento e concluídas, estas agrupadas por ano, em tabelas com uma linha por viagem: nome, data de início, data de fim e total gasto em BRL, com o link "Editar" apenas nas viagens em planejamento (as concluídas e as em stand-by não têm; elas são editadas pela página da viagem). Dentro de cada tabela, a viagem que termina por último vem primeiro. As viagens em stand-by ficam em uma página própria, "Viagens em stand-by", acessível por um link na lista, com a mesma tabela e as mais recentemente criadas primeiro. As duas páginas podem ser filtradas por viagens nacionais ou internacionais (RN-02, RN-18, RN-23).
- RF-05: criar e editar viagem com nome, número de pessoas e datas de início e fim (opcionais em stand-by) (RN-29). Ao criar, o usuário informa também o primeiro destino, com país (padrão: Brasil) e cidade (RN-01, RN-03). A viagem em stand-by informa também o número de dias (RN-31).
- RF-06: acrescentar outros destinos de uma viagem pelo botão "Acrescentar novo destino", sempre com país (padrão: Brasil) e cidade, e remover destinos (RN-01).
- RF-07: montar o roteiro por data, ou por dia numerado em stand-by, com atividades em cada dia (RN-18, RN-24, RN-30, RN-31). Fora do stand-by, a data da atividade é escolhida dentro do período da viagem; em stand-by, o dia é escolhido entre os dias informados para a viagem.
- RF-08: mudar o estado da viagem pela página da viagem, com uma página de confirmação que explica o efeito: mover para stand-by, voltar ao planejamento (informando as datas), concluir e reabrir. A conclusão exige confirmação do usuário e não é permitida com gastos planejados (RN-03, RN-18, RN-27).
- RF-09: excluir uma viagem em planejamento ou em stand-by, somente após confirmação do usuário, que vê quantos destinos, atividades e despesas serão apagados com ela. Viagens concluídas ficam no histórico e não podem ser excluídas. Qualquer membro pode excluir, inclusive o que foi lançado por outro (RN-06, RN-21).

**Despesas**

- RF-10: lançar gasto com data (opcional), categoria, situação (efetivo ou planejado), moeda sugerida pelo país do destino, valor, forma de pagamento e cotação sugerida e editável. O gasto pode ser ligado a uma atividade (RN-04, RN-07, RN-08, RN-24, RN-25, RN-26).
- RF-12: listar os gastos de uma viagem, separando efetivos e planejados, com o total de cada grupo e o total em BRL (RN-23, RN-26).

**Saldos (removido)**

- RF-13, RF-14 e RF-16 foram removidos com a funcionalidade de saldos. Os números não são reaproveitados.

**Planejamento e histórico**

- RF-17: mostrar o total gasto por ano, nas viagens em planejamento (RN-23).
- RF-19: mostrar as viagens concluídas por ano, com o total gasto de cada viagem e de cada ano (RN-06, RN-23).
- RF-20: efetivar um gasto planejado, pela tela de resumo da viagem ou editando o gasto, podendo corrigir valor, moeda e cotação (RN-26).
- RF-21: lançar um gasto a partir de uma atividade do roteiro, pela ação "Novo gasto" em cada atividade da página da viagem. O formulário abre com a atividade já escolhida e, ao salvar ou cancelar, volta para a página da viagem (RN-24).
