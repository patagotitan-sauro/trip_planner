# Telas do app

| Código | Tela | Status | Mockup |
|--------|------|--------|--------|
| T01 | Lista de viagens | Rascunho | [link](mockups/T01-lista_de_viagens.html) |
| T02 | Resumo da viagem | Rascunho | [link](mockups/T02-resumo_da_viagem.html) |
| T03 | Nova viagem | Rascunho | [link](mockups/T03-nova_viagem.html) |
| T04 | Nova despesa | Rascunho | [link](mockups/T04-nova_despesa.html) |
| T05 | Viagens em stand-by | Rascunho | — |
| T06 | Gastos da viagem | Rascunho | — |
| T07 | Extrato de moeda estrangeira | Rascunho | — |

---

## T01 · Lista de viagens

**Status:** rascunho
**Mockup:** [docs/mockups/t01-lista-viagens.html](mockups/T01-lista_de_viagens.html)

A tela Lista de viagens mostra todas as viagens do usuário, separadas por situação: as que estão em planejamento e as já concluídas, agrupadas por ano. As viagens em stand-by ficam na tela T05 · Viagens em stand-by.

### Cabeçalho

Título "Minhas viagens" e o botão Nova viagem.

### Conteúdo

**Seção Em planejamento:** cabeçalho com o título da seção e o total previsto, somado de todas as viagens da seção. Cada viagem aparece como uma linha com nome, data de início, data de fim, número de dias, tipo (nacional ou internacional) e total da viagem. Esta seção não inclui viagens em stand-by.

**Seção Concluídas por ano:** uma seção para cada ano com viagens concluídas, do ano mais recente para o mais antigo. Cada seção tem o título "Concluídas em [ano]" e o total gasto no ano, somado a partir das viagens concluídas daquele ano. Cada viagem aparece como uma linha com nome, data de início, data de fim, número de dias e total da viagem à direita.

A tabela tem as colunas **Viagem**, **Início**, **Fim**, **Dias** e **Total gasto**. O número de dias vem das datas, com as duas pontas incluídas (RN-42); em stand-by, vem do número de dias informado na viagem (RN-31).

### Ações

- **Nova viagem:** abre o formulário de criação de viagem.
- **Clicar em uma viagem:** abre a tela T02 · Resumo da viagem.

### Estados

- **Sem viagens em planejamento:** mostrar "Nenhuma viagem em planejamento ainda." no lugar dos cartões, sem a seção desaparecer.
- **Sem viagens concluídas:** não mostrar as seções de anos, pois não há o que listar.
- **Nenhuma viagem cadastrada:** mostrar um convite para criar a primeira viagem, com o botão Nova viagem.

### Regras da pagina

- Os totais são sempre somados a partir das viagens, nunca digitados à mão.
- Uma viagem concluída entra no total do ano em que foi concluída.
- Uma viagem em stand-by não entra no total da seção Em planejamento.

### Variações por tipo de viagem

Não há variação de layout. A única diferença é o tipo (nacional ou internacional) exibido em cada viagem.

### Pendências

- Confirmar os status da viagem nacional, já que a tela pressupõe Planejada, Em andamento e Concluída.
- Definir em qual ano uma viagem concluída entra no total quando a viagem atravessa dois anos.
- Definir se o badge de status aparece nos cartões de Em planejamento, já que todos têm o mesmo status.
- Definir se a seção do ano atual aparece vazia quando não há viagens concluídas nele, ou se só as seções com viagens são exibidas.
- Definir o código da tela de viagens em stand-by.

---

## T02 · Resumo da viagem

**Status:** rascunho
**Mockup:** [docs/mockups/t02-resumo-viagem.html](mockups/T02-resumo_da_viagem.html)

A tela Resumo mostra uma visão geral da viagem, com o que está planejado, o que já foi realizado e o total previsto.

### Cabeçalho

Nome da viagem, período, número de pessoas e um badge com o status atual. Os valores do badge dependem do tipo de viagem (veja Variações por tipo de viagem).

### Totais

Três cartões, nesta ordem:

1. **Total da viagem:** Já realizado + Planejado.
2. **Já realizado:** soma dos itens da coluna Realizados.
3. **Planejado:** soma dos itens da coluna Planejados.

Os valores são sempre somados a partir dos itens, nunca digitados à mão.

### Conteúdo

Duas colunas lado a lado: Efetivos à esquerda e Planejados à direita. Cada item mostra descrição e valor, e o cabeçalho de cada coluna mostra a quantidade de itens.

### Ações

Os botões ficam no topo da tela, logo abaixo do cabeçalho, em dois parágrafos:

- **Primeiro parágrafo:** Editar viagem, Voltar e Acrescentar atividade.
- **Segundo parágrafo:** as ações de mudança de situação (Mover para stand-by, Concluir viagem, Reabrir viagem, Voltar ao planejamento) e, quando a viagem pode ser excluída, Excluir viagem.

- **Acrescentar atividade:** abre o formulário de nova atividade do roteiro.
- **Editar item:** em cada item.
- **Excluir item:** em cada item.

### Roteiro

- Seção após os botões Adicionar gasto e Editar viagem, com a lista do roteiro da viagem. - Cada entrada mostra a data à esquerda e a descrição ao lado, em ordem cronológica.

- Cada entrada tem data e descrição. O roteiro é exibido somente leitura nesta tela.

### Ordem das seções

Na página da viagem, a seção **Gastos** vem primeiro, seguida de **Moeda estrangeira**, **Destinos** e **Roteiro**.

### Gastos

- A seção abre com os três totais: total da viagem, efetivos e planejados.
- Em seguida vêm duas colunas, **Efetivos** e **Planejados**. Cada uma lista as **categorias** com gasto naquela situação, com o total da categoria, em ordem decrescente de valor (RN-45). O total de uma categoria é sempre calculado a partir dos seus gastos.
- Uma categoria só com gastos planejados aparece apenas na coluna Planejados, e o contrário também.
- Os gastos individuais não aparecem nesta página: eles ficam na tela de gastos, aberta pelo botão **Ver gastos**.

### Moeda estrangeira

- Seção após Gastos, com o resumo das compras de moeda estrangeira da viagem (cartão pré-pago ou dinheiro) (RN-32).
- A tabela mostra uma linha por grupo de tipo e moeda, com a média do grupo e o total comprado, gasto, sacado e o saldo, em unidades e em reais (RN-34, RN-43, RN-44).
- O botão **Nova compra** abre o formulário de compra de moeda.
- O botão **Ver extrato** abre a tela de extrato da moeda estrangeira.
- A compra não entra no total da viagem: o total conta os gastos pagos com ela.
- As compras individuais não aparecem nesta página: elas ficam na tela de extrato.

### Tela de extrato da moeda estrangeira

- Tela separada da página da viagem, aberta pelo botão **Ver extrato** (RF-24).
- Agrupa as compras por tipo (cartão pré-pago ou dinheiro) e moeda (RN-34).
- Cada grupo mostra a **média do grupo** (R$ por unidade da moeda) e o total comprado, gasto, sacado e o saldo, em unidades e em reais; a soma do gasto com o sacado e com a sobra é sempre igual ao comprado (RN-44).
- A lista das compras com as ações **Editar** e **Excluir** e a conta corrente com data, descrição, entradas, saídas e saldo.
- Os gastos planejados e os saques aparecem marcados na conta corrente; cada saque tem a ação **Excluir**.
- Uma compra só pode ser excluída enquanto o grupo continuar cobrindo os gastos pagos com ele.
- Um grupo com saldo positivo tem o botão **Sacar o saldo** (RN-43).
- O botão **Nova compra** e o botão **Voltar à viagem** ficam no topo da tela.

### Conclusão da viagem

- A tela de confirmação da mudança de situação (RF-08) lista, ao concluir, os grupos de moeda estrangeira que ainda têm saldo positivo, com o valor de cada um (RN-43).
- Cada grupo traz duas ações: **Novo gasto**, que abre o formulário de gasto com o grupo e a moeda já escolhidos, e **Sacar o saldo**, que abre o formulário do saque.
- Enquanto houver saldo, o botão **Confirmar** fica desabilitado e um POST direto é recusado: a viagem não pode ser concluída com moeda estrangeira sobrando.
- O saque informa valor e data (opcional), não pede cotação (RN-43) e não pode passar do saldo do grupo. O valor em reais dele é rateado pela média do grupo (RN-44) e não entra no total da viagem.

### Roteiro

- A data de uma atividade deve estar dentro do período da viagem (RN-30). Fora do stand-by, o campo Data só aceita datas entre a data de início e a data de fim, inclusive.
- Em stand-by a viagem não tem datas, então a atividade é identificada pelo dia numerado (RN-18) e o campo Dia é uma lista com os dias informados para a viagem (RN-31).
- Cada atividade tem a ação **Novo gasto**, que abre o formulário de gasto com a atividade já escolhida e volta para esta página ao salvar ou cancelar (RF-21).

### Estados

- **Coluna sem itens:** mostrar "Nenhum gasto efetivo ainda." ou "Nenhum gasto planejado ainda.", sem a coluna desaparecer.
- **Coluna com itens:** a mensagem de coluna vazia não aparece.

### Regras da pagina

- Um item está em apenas uma coluna: planejado ou realizado.
- Ao marcar um gasto planejado como realizado, ele passa para a coluna Realizados, dentro do grupo da sua categoria, e os totais são recalculados.
- Os subtotais de categoria são somados a partir dos itens do grupo, nunca digitados à mão.


### Variações por tipo de viagem

#### Viagem nacional

- **Moeda:** sempre BRL. Não há campo de moeda base nem conversão.
- **Status:** Planejada, Em andamento ou Concluída. *(a confirmar)*

#### Viagem internacional

- **Moeda:** Sempre BRL. Cada despesa pode ser registrada em outra moeda e convertida para a base, mas o total e os valores apresentados nesse relatório deve ser em BRL.
- **Status:** Em planejamento, Concluída ou Em stand-by.

### Pendências

- Definir como marcar um gasto como realizado: botão em cada item, checkbox ou formulário.
- Definir se o IOF aparece como item separado ou dentro do valor da despesa.
- Definir como converter despesas de outras moedas para a moeda base, incluindo a fonte da taxa de câmbio (manual ou automática).
- Decidir se a conversão é feita no momento do registro ou recalculada quando a taxa mudar.
- Confirmar os status da viagem nacional.
- Confirmar se uma viagem pode ser concluída com itens planejados em aberto.
- Definir o que acontece com um item excluído depois de já ter sido marcado como realizado.

---
## T03 · Nova viagem

**Status:** rascunho
**Mockup:** [docs/mockups/t03-nova-viagem.html](mockups/T03-nova_viagem.html)

A tela Nova viagem permite criar uma viagem com os dados gerais. Ela é aberta pelo botão Nova viagem, na tela T01, e ao ser salva leva o usuário para a tela T02 · Resumo da viagem.

### Cabeçalho

Título "Nova viagem" e o botão Cancelar, que volta para a tela T01 sem salvar.

### Campos

- **Nome:** texto livre, obrigatório (ex.: "Lisboa e Porto").
- **País:** obrigatório. Define o tipo da viagem: Brasil resulta em viagem nacional; qualquer outro país resulta em viagem internacional.
- **Cidade:** texto livre, obrigatório (ex.: "Lisboa").
- **Tipo:** calculado a partir do país. Não é editável pelo usuário e aparece como informação somente leitura no formulário.
- **Moeda base:** aparece somente quando o tipo é Internacional, obrigatória nesse caso. Para viagens nacionais a moeda é sempre BRL e o campo não aparece.
- **Data de início:** obrigatória, exceto em stand-by.
- **Data de fim:** obrigatória, exceto em stand-by, e não pode ser anterior à data de início.
- **Número de dias:** aparece somente quando a situação é Stand-by, obrigatório nesse caso, de 1 a 90 (RN-31). Fora do stand-by a duração vem das datas.
- **Número de pessoas:** obrigatório, mínimo de 1.

### Conteúdo

Formulário em uma única coluna, na ordem: Nome, País, Cidade, Tipo (somente leitura), Moeda base (quando aplicável), datas e número de pessoas. Os campos de data ficam lado a lado em telas largas e empilhados em telas estreitas.

Ao escolher um país diferente de Brasil, o tipo passa a ser Internacional e o campo Moeda base aparece. Ao escolher Brasil, o tipo passa a ser Nacional e o campo some.

### Ações

- **Salvar:** valida os campos e cria a viagem. Depois de salvar, abre a T02 · Resumo da viagem da nova viagem.
- **Cancelar:** volta para a T01 sem criar nada. Se houver campos preenchidos, pedir confirmação antes de descartar.

### Estados

- **Campos obrigatórios vazios ao salvar:** mostrar a mensagem de erro logo abaixo de cada campo, sem limpar os demais.
- **Data de fim anterior à data de início:** mostrar "A data de fim não pode ser anterior à data de início." abaixo do campo Data de fim.
- **Número de pessoas menor que 1:** mostrar "Informe pelo menos 1 pessoa." abaixo do campo.

### Regras da pagina

- A viagem é criada com status inicial Em planejamento, para os dois tipos.
- O tipo é derivado do país: Brasil gera viagem nacional e qualquer outro país gera viagem internacional.
- A viagem criada aparece na seção Em planejamento da T01.

### Pendências

- Definir a fonte da lista de países e cidades: texto livre, lista fixa ou busca em um serviço externo.
- Definir se a viagem pode ter mais de uma cidade ou mais de um país.
- Definir se o país pode ser alterado depois de a viagem ter itens cadastrados, já que isso muda o tipo e a moeda.
- Definir se a moeda base é sugerida a partir do país escolhido.
- Definir se as datas de viagem influenciam os itens, por exemplo se um gasto fora do período deve gerar aviso.
- Definir se a tela tem um campo de descrição ou observações.
- Definir se a viagem pode ser criada com status diferente de Em planejamento, por exemplo já em stand-by.

## T04 · Nova despesa

**Status:** rascunho
**Mockup:** [docs/mockups/t04-nova-despesa.html](mockups/T04-nova_despesa.html)

A tela Nova despesa registra um gasto dentro de uma viagem. É aberta pela ação Adicionar gasto na T02 · Resumo da viagem e, ao ser salva, volta para a T02.

### Cabeçalho

Título "Nova despesa" e o botão Cancelar, que volta para a T02 sem salvar.

### Campos

- **Descrição:** texto livre, obrigatório, até 100 caracteres (ex.: "Jantar no Mercado").
- **Categoria:** obrigatória. Lista das categorias cadastradas. Categorias padrão: Transporte, Hospedagem, Alimentação, Passeios e Lazer, Compras, Taxas e Serviços e Outros, além de Seguro.
- **Valor:** obrigatório, numérico, maior que zero. Na moeda escolhida abaixo.
- **Moeda:** obrigatória, lista fechada com BRL como padrão. As primeiras opções são USD, EUR, ARS, ZAR, BRL, MXN e GBP, seguidas de UYU, CLP e PEN; depois vêm as demais moedas já usadas na viagem (RN-36).
- **Cotação:** o campo não aparece quando o gasto vai sair de um grupo de moeda estrangeira (moeda estrangeira com cartão pré-pago ou dinheiro e grupo existente): o valor em reais é rateado pela média do grupo (RN-44). Fora disso a cotação é pedida e o botão **Sugerir cotação** segue a mesma regra.
- **Cotação:** aparece depois da Forma de pagamento, somente quando a moeda escolhida é diferente de BRL e o gasto não está sendo pago com o saldo de moeda estrangeira. Obrigatória nesse caso (RN-37, RN-39).
- **Valor em BRL:** calculado a partir de Valor e Cotação. Somente leitura. *(a confirmar, ver pendências)*
- **Situação:** Realizada ou Planejada. *(a confirmar, ver pendências)*
- **Data:** opcional. Em uma despesa planejada, pode ficar em branco.
- **Forma de pagamento:** opcional, lista fechada (`FormaPagamento`). Não aparece quando a Situação é Planejado, porque um gasto planejado ainda não tem forma de pagamento (RN-41).
- **Pago com moeda estrangeira:** aparece somente quando a moeda é estrangeira, a forma de pagamento é cartão pré-pago ou dinheiro e a Situação é Efetivo (RN-37, RN-41). Lista apenas os grupos de tipo e moeda da viagem que têm a mesma moeda escolhida para o gasto e ainda têm saldo (RN-38). Ao escolher um, o gasto assume a moeda do grupo, a forma de pagamento segue o tipo dele e a cotação vem da compra mais recente do grupo, sem pedir o campo (RN-39); o valor não pode passar do saldo do grupo (RN-33, RN-34).

### Conteúdo

Formulário em uma única coluna, na ordem: Descrição, Categoria, Valor e Moeda lado a lado, Valor em BRL, Situação, Data, Forma de pagamento, Pago com moeda estrangeira (quando aplicável) e Cotação (quando aplicável).

Campos Valor e Moeda ficam lado a lado em telas largas e empilhados em telas estreitas.

### Ações

- **Salvar:** valida os campos e cria a despesa. Depois de salvar, volta para a T02 com a despesa na coluna correspondente à sua situação.
- **Sugerir cotação:** aparece somente quando a cotação é pedida, ou seja, com moeda estrangeira e sem saldo escolhido (RN-40). Busca a cotação no Frankfurter e preenche o campo, sem salvar.
- **Cancelar:** volta para a T02 sem criar nada. Se houver campos preenchidos, pedir confirmação antes de descartar.

### Estados

- **Campos obrigatórios vazios ao salvar:** mostrar a mensagem de erro logo abaixo de cada campo, sem limpar os demais.
- **Valor igual a zero ou negativo:** mostrar "Informe um valor maior que zero."
- **Cotação ausente em moeda estrangeira:** mostrar "Informe a cotação para converter em BRL." abaixo do campo.
- **Descrição com mais de 100 caracteres:** mostrar o contador de caracteres e impedir o salvamento.

### Regras da página

- A despesa é criada na coluna Planejados ou Realizados, conforme a situação escolhida.
- Ao salvar, os totais da T02 são recalculados.
- Em viagem nacional, o campo Moeda é fixo em BRL e Cotação não aparece.
- Uma despesa pertence a uma única categoria.

### Variações por tipo de viagem

#### Viagem nacional

- **Moeda:** lista fechada, com BRL como padrão (RN-36).
- **Cotação:** não aparece enquanto a moeda for BRL (RN-37).

#### Viagem internacional

- **Moeda:** lista fechada, com BRL como padrão (RN-36).
- **Cotação:** aparece quando a moeda escolhida é diferente de BRL (RN-37).

### Pendências

- Definir o campo que separa despesa planejada de realizada no modelo, já que hoje não existe. A tela depende dessa decisão.
- Definir se Valor em BRL é calculado na tela ou se o usuário pode digitá-lo.
- Definir se a cotação é digitada pelo usuário ou buscada automaticamente.
- Definir se a moeda da despesa pode ser diferente da moeda base em viagem nacional.
- Definir se a despesa pode ser salva sem Data quando estiver como Realizada.

---

## T05 · Viagens em stand-by

**Status:** rascunho
**Mockup:** —

A tela Viagens em stand-by lista as viagens que ainda não têm datas, com o mesmo filtro de tipo da T01.

### Cabeçalho

Título "Viagens em stand-by" e o link "Voltar às viagens".

### Conteúdo

- O mesmo filtro de tipo (nacionais ou internacionais) da T01.
- Uma tabela com as colunas **Viagem**, **Início**, **Fim**, **Dias** e **Total gasto**.
- Como a viagem em stand-by não tem datas, as colunas Início e Fim mostram "—" e a coluna Dias mostra o número de dias informado na viagem (RN-31); sem esse número, mostra "—".

### Ações

- **Clicar em uma viagem:** abre a T02 · Resumo da viagem.
- **Voltar às viagens:** volta para a T01.

### Estados

- **Sem viagens em stand-by:** mostrar "Nenhuma viagem em stand-by para mostrar."

### Regras da página

- As viagens em stand-by não entram nos totais por ano nem no total previsto da T01 (RN-23).
- O número de dias é o informado na viagem, de 1 a 90 (RN-31).

---

## T06 · Gastos da viagem

**Status:** rascunho
**Mockup:** —

A tela Gastos é o relatório de gastos de uma viagem. É aberta pela ação Gastos na T02 · Resumo da viagem e mostra os gastos agrupados por categoria (RN-35).

### Cabeçalho

Título "Gastos" e o nome da viagem. Os botões **Novo gasto** e **Voltar à viagem** ficam no topo.

### Conteúdo

- Uma seção por categoria, da categoria com o maior total para a de menor total, com o nome da categoria como título e o total dela em BRL ao lado.
- Cada seção tem uma tabela com as colunas **Data**, **Descrição**, **Valor original**, **Valor em R$** e **Situação**, além da coluna de ações.
- A descrição mostra a atividade do roteiro ligada ao gasto, quando existir.
- O valor original mostra a moeda e, em moeda estrangeira, a cotação usada.
- No fim da tela aparece o **Total** geral da viagem em BRL.

### Ações

- **Efetivar:** aparece somente nos gastos planejados; marca o gasto como efetivo (RF-20).
- **Editar:** abre o formulário do gasto.
- **Excluir:** abre a confirmação de exclusão.
- **Novo gasto:** abre o formulário de gasto.
- **Voltar à viagem:** volta para a T02.

### Estados

- **Viagem sem gastos:** mostrar "Nenhum gasto ainda." no lugar das seções.
- **Categoria sem gastos:** não aparece, pois as seções são montadas a partir dos gastos existentes.

### Regras da página

- O total de cada categoria e o total geral são sempre somados a partir dos gastos, nunca digitados à mão.
- Um gasto pertence a uma única categoria, então aparece em uma única seção.
- As categorias aparecem da que tem o maior total para a que tem o menor; empates ficam em ordem alfabética.

## T07 · Extrato de moeda estrangeira

**Status:** rascunho
**Mockup:** —

A tela Extrato de moeda estrangeira acompanha o saldo das compras de moeda estrangeira da viagem, separada da página da viagem (RF-24, RN-34).

### Cabeçalho

Título "Moeda estrangeira" e o nome da viagem. Os botões **Nova compra** e **Voltar à viagem** ficam no topo.

### Conteúdo

- Uma seção por grupo de tipo (cartão pré-pago ou dinheiro) e moeda, com o título "Tipo · Moeda".
- Cada seção mostra o total comprado, o total gasto, o total sacado e o saldo do grupo.
- A lista de compras do grupo, com data, valor, cotação e valor em reais, e as ações **Editar** e **Excluir**.
- A conta corrente do grupo, com data, descrição, entradas, saídas e saldo, marcando os gastos planejados e os saques. Cada saque tem a ação **Excluir**.
- Um grupo com saldo positivo tem o botão **Sacar o saldo** (RN-43).

### Formulário de compra de moeda (Nova compra / Editar)

- **Tipo:** cartão pré-pago ou dinheiro.
- **Moeda:** lista fechada com os códigos ISO escritos por extenso (por exemplo "USD — Dólar americano"), sem o BRL, porque a compra é sempre de moeda estrangeira (RN-32). Ao editar, a moeda já gravada continua na lista.
- **Valor comprado**, **Cotação** e **Data (opcional)**.
- O botão **Sugerir cotação** busca no Frankfurter a cotação do dia escolhido (ou a mais recente, sem data) e preenche o campo, que continua editável.

### Ações

- **Nova compra:** abre o formulário de compra de moeda.
- **Editar** e **Excluir:** agem sobre uma compra do grupo.
- **Voltar à viagem:** volta para a T02.

### Estados

- **Viagem sem compras:** mostrar "Nenhuma compra de moeda estrangeira ainda."

### Regras da página

- O saldo do grupo é sempre calculado a partir das compras e dos gastos pagos com ele, nunca gravado.
- Uma compra só pode ser excluída enquanto o grupo continuar cobrindo os gastos pagos com ele.
