# Telas do app

| Código | Tela | Status | Mockup |
|--------|------|--------|--------|
| T01 | Lista de viagens | Rascunho | [link](mockups/T01-lista_de_viagens.html) |
| T02 | Resumo da viagem | Rascunho | [link](mockups/T02-resumo_da_viagem.html) |
| T03 | Nova viagem | Rascunho | [link](mockups/T03-nova_viagem.html) |
| T04 | Nova despesa | Rascunho | [link](mockups/T04-nova_despesa.html) |
| T05 | Viagens em stand-by | Rascunho | — |

---

## T01 · Lista de viagens

**Status:** rascunho
**Mockup:** [docs/mockups/t01-lista-viagens.html](mockups/T01-lista_de_viagens.html)

A tela Lista de viagens mostra todas as viagens do usuário, separadas por situação: as que estão em planejamento e as já concluídas, agrupadas por ano. As viagens em stand-by ficam na tela T05 · Viagens em stand-by.

### Cabeçalho

Título "Minhas viagens" e o botão Nova viagem.

### Conteúdo

**Seção Em planejamento:** cabeçalho com o título da seção e o total previsto, somado de todas as viagens da seção. Cada viagem aparece como um cartão com nome, período, tipo (nacional ou internacional) e total da viagem. Esta seção não inclui viagens em stand-by.

**Seção Concluídas por ano:** uma seção para cada ano com viagens concluídas, do ano mais recente para o mais antigo. Cada seção tem o título "Concluídas em [ano]" e o total gasto no ano, somado a partir das viagens concluídas daquele ano. Cada viagem aparece como uma linha com nome, período e tipo, além do total da viagem à direita.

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

Duas colunas lado a lado: Planejados à esquerda e Realizados à direita. Cada item mostra descrição e valor, e o cabeçalho de cada coluna mostra a quantidade de itens.

### Ações

- **Adicionar gasto:** na parte inferior da tela, abre o formulário de nova despesa.
- **Editar viagem:** na parte inferior da tela, abre a edição dos dados gerais da viagem.
- **Editar item:** em cada item.
- **Excluir item:** em cada item.

### Roteiro

- Seção após os botões Adicionar gasto e Editar viagem, com a lista do roteiro da viagem. - Cada entrada mostra a data à esquerda e a descrição ao lado, em ordem cronológica.

- Cada entrada tem data e descrição. O roteiro é exibido somente leitura nesta tela.

### Ordem das seções

Na página da viagem, a seção **Gastos** vem primeiro, seguida de **Destinos** e **Roteiro**.

### Roteiro

- A data de uma atividade deve estar dentro do período da viagem (RN-30). Fora do stand-by, o campo Data só aceita datas entre a data de início e a data de fim, inclusive.
- Em stand-by a viagem não tem datas, então a atividade é identificada pelo dia numerado (RN-18) e o campo Dia é uma lista com os dias informados para a viagem (RN-31).
- Cada atividade tem a ação **Novo gasto**, que abre o formulário de gasto com a atividade já escolhida e volta para esta página ao salvar ou cancelar (RF-21).

### Estados

- **Coluna sem itens:** mostrar "Nenhum gasto planejado ainda." ou "Nenhum gasto realizado ainda.", sem a coluna desaparecer.
- **Viagem sem nenhum item:** mostrar um convite para adicionar o primeiro gasto, com o botão Adicionar gasto.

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
- **Moeda:** obrigatória. Na viagem nacional é fixa em BRL e o campo fica somente leitura.
- **Cotação:** aparece somente na viagem internacional quando a moeda da despesa é diferente da moeda base. Obrigatória nesse caso.
- **Valor em BRL:** calculado a partir de Valor e Cotação. Somente leitura. *(a confirmar, ver pendências)*
- **Situação:** Realizada ou Planejada. *(a confirmar, ver pendências)*
- **Data:** opcional. Em uma despesa planejada, pode ficar em branco.
- **Forma de pagamento:** opcional, lista fechada (`FormaPagamento`).

### Conteúdo

Formulário em uma única coluna, na ordem: Descrição, Categoria, Valor e Moeda lado a lado, Cotação (quando aplicável), Valor em BRL, Situação, Data e Forma de pagamento.

Campos Valor e Moeda ficam lado a lado em telas largas e empilhados em telas estreitas.

### Ações

- **Salvar:** valida os campos e cria a despesa. Depois de salvar, volta para a T02 com a despesa na coluna correspondente à sua situação.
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

- **Moeda:** fixa em BRL, somente leitura.
- **Cotação:** não aparece.

#### Viagem internacional

- **Moeda:** escolhida pelo usuário, com padrão igual à moeda base da viagem.
- **Cotação:** aparece quando a moeda da despesa é diferente da moeda base.

### Pendências

- Definir o campo que separa despesa planejada de realizada no modelo, já que hoje não existe. A tela depende dessa decisão.
- Definir se Valor em BRL é calculado na tela ou se o usuário pode digitá-lo.
- Definir se a cotação é digitada pelo usuário ou buscada automaticamente.
- Definir se a moeda da despesa pode ser diferente da moeda base em viagem nacional.
- Definir se a despesa pode ser salva sem Data quando estiver como Realizada.