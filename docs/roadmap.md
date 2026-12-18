# Roadmap: trip planner (one phase per chat)

How to use: start each new chat with "Read docs/roadmap.md and AGENTS.md, then do the next open phase." Mark each phase [x] when its commits are done and `make check` passes. Update this file in the same chat.

Rules for every phase (from AGENTS.md):
- Business rules first in `servicos/` (pure Python, unit tests), then models and migrations, then thin views and pt-BR templates.
- Schema changes: outline the plan and wait for confirmation before creating files.
- Small commits, one concern each, imperative messages in English.
- End with `make check`, and say how to check the change in the browser.

## Done
- [x] Data layer: viagens and despesas models, IOF and conversion rules, classification, one-time import, backup and restore scripts.

## Scope change: only expenses (no planned/realized, no IOF, no budget)
Done out of sequence at the owner's request; it supersedes the items below that mention planned costs, IOF, the budget or cancelable costs. Those items stay as history.
- [x] Spec updated (`docs/especificacao.md`): one kind of record, "gasto"; RN-09 to RN-12, RN-15, RN-19, RN-20, RF-11, RF-15 and RF-18 removed (numbers are not reused); RN-13, RN-14, RN-16, RN-17, RN-22, RN-23 and the screen requirements reworded.
- [x] Rules in `servicos/`: no IOF, no `PLANEJADA`/`REALIZADA`, no budget remaining, no cancelable rules, no reservation of a balance. `total_da_viagem` counts each balance purchase once (RN-14).
- [x] Schema (confirmed): `Despesa` lost `situacao`, `taxa_iof`, `valor_iof`, `cancelavel`, `data_limite_cancelamento` and their constraints; `Viagem` lost `orcamento`, `aliquota_iof_credito` and `aliquota_iof_pre_pago_dinheiro`. Migrations `despesas` 0009 (data), `despesas` 0010 and `viagens` 0003. The data migration rebuilds each balance without IOF; a planned reservation on an open balance became a real use, on a closed balance it was deleted (the closing already held it).
- [x] Screens: one "Novo gasto" entry, one list with a single total, the trip total in every trip table, the planning page with the total spent per year; the budget, IOF rates and cancelable sections are gone.

## Phase 0: Confirm (no code)
- [x] Write the RF-xx screen requirements in docs/especificacao.md (section 7; owner to review).
- [x] `contas` app: option A, login only; balances in `saldos`.
- [x] Japão: stand-by, country only (no city), as the import already does.
- [x] Trip names: keep the old destination text.

## Phase 1: Access (new app `contas`)
- [x] Login with Django auth; accounts created only by the admin.
- [x] Every view requires login (`LoginRequiredMiddleware`).
- [x] Base template in pt-BR (Pico CSS) and a placeholder home page.
- [x] Test: each URL without login redirects to login.
- Depends on: Phase 0.

## Phase 2: Trips (`viagens`)
- [x] List trips by state (stand-by, planning, completed grouped by year), with a national/international filter.
- [x] Create and edit a trip: name, dates, optional budget.
- [x] Destinations: country (default Brasil) and city, both required; the first one is asked when creating the trip, more come from an "Acrescentar novo destino" button on the trip page.
- [x] Itinerary by date, or by numbered day in stand-by (RN-18, RN-24): add, edit and remove activities on the trip page.
- [x] Use `classificar_viagem` (RN-02) for the national or international label.
- [x] Delete planning and stand-by trips, after a confirmation page (RF-09). Completed trips cannot be deleted.
- [x] Change a trip's state (RF-08): stand-by to planning (asks the dates), planning to stand-by, complete, reopen; each with a confirmation page. The itinerary is converted between dates and day numbers.
- Deferred by the owner: IOF rates in the trip form (RN-12) go to Phase 3.
- Depends on: Phase 1.

## Phase 3: Expenses (`despesas`)
- [x] Rules in `servicos/despesas.py`: IOF per RN-09 to RN-11, reusing `servicos/moeda.py`. Cash and prepaid purchases (RN-13) are in Phase 4.
- [x] Create, edit and delete expenses per trip: category, currency, amount, planned or actual, optional activity link (RN-24, RN-25). IOF and BRL value are computed and stored on save; the trip's current IOF rates only apply to new or changed entries (RN-12).
- [x] List the expenses of a trip, planned and realized separately, with totals in BRL (IOF included and shown apart).
- [x] Each credit-card expense keeps its own rate (RN-08).
- [x] Tests: IOF amounts, rounding, 8-decimal rates.
- [x] IOF rates per trip in the trip form (RN-12), as percentages; blank keeps the current rate. Schema added in its own commit.
- Depends on: Phase 2. The rules can be written during Phase 2.

## Phase 4: Balances (`saldos`) — removed
The balances feature was built and later removed at the owner's request (see the out-of-sequence section below). The items stay as history.
- [x] Rules in `servicos/saldos.py`: average cost, purchase, use at average cost, available amount, closing category (RN-14, RN-17, RN-22). Balance payment accepted in `servicos/despesas.py`.
- [x] Schema (confirmed): `Saldo` per trip, type and currency; `Despesa.saldo` and `movimento_saldo`; the two "Outros gastos..." categories. Accounting: the purchase or load is a realized cost titled "Compra de moeda estrangeira não alocada" until it is used or reserved, expenses paid with a balance count at the average cost, the leftover is posted at closing (RN-14).
- [x] Register prepaid card and cash purchases (RF-13, RN-13): form, balances list on the trip page, IOF at the trip's rate.
- [x] Allocate balances to planned costs or expenses (RF-14, RF-15, RN-14, RN-16, RN-17): the expense form asks whether to pay with the balance; a planned cost reserves it.
- [x] When completing a trip, show the unallocated balances and close them into the "Outros gastos..." categories after confirmation (RF-16, RN-14); the completion screen already exists (RF-08). Everything left in a balance is closed, including amounts still reserved by planned costs.
- Decided for this phase: expenses linked to a balance (purchases, uses, closings) cannot be edited or deleted until the RN-21 backlog item; reopening a trip does not reopen closed balances. Purchases became editable and deletable afterwards (see the backlog).
- Depends on: Phase 3.

## Phase 5: Planning and history
- [x] Rules in `servicos/planejamento.py`: totals per year, budget remaining, deadline order and validation, trip total that counts each purchase once, as unallocated balance or as allocated spending (RN-06, RN-14, RN-19, RN-20, RN-23).
- [x] Planned totals per year (RN-23, RF-17): the "Planejamento" page (new app `planejamento`, no models) lists trips in planning by end-date year, with the planned total of each trip and of each year. Stand-by trips are left out.
- [x] Budget remaining (RN-19, RF-17): budget minus planned costs only, shown on the planning page, the trip page and the trip card for trips with a budget (not completed ones); over budget is flagged.
- [x] Cancelable expenses with a deadline (RN-20, RF-10, RF-18): `Despesa.cancelavel` and `data_limite_cancelamento` (schema confirmed, migration 0007), the checkbox and date in the expense form, and the list ordered by deadline on the planning page, with expired deadlines marked. Marking a cost as an expense clears the mark.
- [x] History totals for completed trips (RN-06, RN-23, RF-19): realized total on each completed trip and per year on the trips list (follows the national/international filter).
- Depends on: Phase 3.

## Phase 6: Exchange-rate API (`servicos/integracoes/`)
- [x] Protocol (interface) plus a Frankfurter client: `servicos/integracoes/cotacao.py` (`ProvedorDeCotacao`, `CotacaoSugerida`, `CotacaoIndisponivel`), `servicos/integracoes/frankfurter.py` (standard library only, https only, 5 s timeout) and the rule in `servicos/cotacao.py` (the expense date's rate; the latest when there is no date or it is in the future).
- [x] The form suggests the rate; the user can edit it (RN-08): a "Sugerir cotação" button on the expense form and on the balance purchase form reloads the form with the rate filled in; nothing is saved until the user saves. No JavaScript.
- [x] Tests mock the network; no real calls in tests (an autouse fixture blocks `urlopen`).
- Not done: suggesting the currency from the destination country (RN-07); no rate cache.

## Out of sequence: planned expenses, balance reservation and people count
Done at the owner's request, before Phase 7; it extends the expense scope (RN-26 to RN-29).
- [x] Spec: planned and effective expenses (RN-26), completion blocked by planned expenses (RN-27), reservation of balances by planned expenses (RN-28), number of people 1 to 4, default 2 (RN-29).
- [x] Rules in `servicos/` (situation, available balance, completion block, people count, totals by situation) with unit tests.
- [x] Schema: `Despesa.situacao` (default effective) and `Viagem.numero_de_pessoas` (default 2, 1 to 4); migrations `despesas/0011` and `viagens/0004`.
- [x] Completion blocked while the trip has planned expenses (RN-27).
- [x] Planned expense paid with a balance reserves it in the balance's currency; making it effective spends it (RN-28).
- [x] People count on the trip form; "Efetivar" action for planned expenses (RF-20).
- [x] Screens T01 (planned total in the trip list), T02 (people count, three totals, effective and planned columns) and T05 (stand-by page) aligned with the mockups, with tests. Visual check in the browser still to do (needs a login).

## Out of sequence: remove the balances feature
Done at the owner's request, before Phase 7; it supersedes Phase 4 and the balance parts of RN-26/RN-28.
- [x] Data (option B′): migration `despesas/0013` deletes the purchase/load rows (a conversion, not a cost) and the `Saldo` rows; the uses and closings stay as plain expenses, so every trip total is unchanged. A backup was taken first (`make backup`).
- [x] Schema: `despesas/0014` drops `Despesa.saldo`, `Despesa.movimento_saldo` and the `despesa_saldo_e_movimento_juntos` constraint; `saldos/0002` deletes the `Saldo` model. `apps/saldos/` stays as a migration-only shell (no models, views, forms, service or templates) so the historical migrations that reference `saldos.Saldo` stay loadable.
- [x] Services: `servicos/saldos.py` removed; `servicos/despesas.py` (`com_saldo`) and `servicos/planejamento.py` (`nao_alocado_por_saldo`, `ComMovimento`, the purchase exclusion) simplified; the trip total is now a plain sum of expenses.
- [x] Screens: the balances block and links removed from the trip page, the state-change page, the expense form and the expense list; `encerrar_saldos` removed from the trip completion.
- [x] Spec: RN-13, RN-14, RN-16, RN-17, RN-22 and RN-28 removed (numbers not reused); RF-13, RF-14 and RF-16 removed; the balance parts of RF-04, RF-08 and RF-20 dropped; the glossary drops "Saldo".
- [x] Docs: `AGENTS.md`, `docs/project-files.md`, `docs/telas-do-app.md`, `README.md`.

## Out of sequence: itinerary dates and the stand-by day count
Done at the owner's request, before Phase 7.
- [x] RN-30: an activity date must fall inside the trip period; the activity form limits the date field to it and the rule is checked on the server.
- [x] RN-31: a stand-by trip declares its number of days (1 to 90); the itinerary day field is a list of those days and the day cannot exceed the total. Moving a trip to stand-by derives the count from the dates before clearing them; going back to planning discards it.
- [x] Schema: `Viagem.numero_de_dias` (nullable, 1 to 90), migration `viagens/0005`.
- [x] RF-21: each activity on the trip page has a "Novo gasto" action that opens the expense form with the activity selected and returns to the trip page.

## Out of sequence: foreign-currency purchases (simpler than the removed balances)
Done at the owner's request, before Phase 7; it replaces the removed balances feature with a simpler model.
- [x] RN-32: buying foreign currency (prepaid card or cash) is a money transfer, not a cost. The purchase does not enter the trip total; the expenses paid with it do. The purchase stores the foreign amount, the rate and the BRL amount, frozen on save.
- [x] RN-33: an expense can be paid with the foreign-currency balance of the same trip; it takes the group's currency and the payment method follows the group type. The group balance is the amount bought minus the expenses paid with it (effective or planned), always computed. An expense cannot pass the balance.
- [x] RN-34: purchases are consolidated by type (prepaid card or cash) and currency into groups. The expense chooses the group, not one purchase, so a single expense can consume more than one purchase of the group. The rate is typed by the user and defaults to the most recent purchase of the group. A purchase can only be deleted while the group still covers the expenses paid with it.
- [x] Rules in `servicos/despesas.py` (`calcular_compra`, `saldo_da_compra`, `validar_uso_do_saldo`, `consolidar_compras`, `extrato_da_conta_corrente`) with unit tests; the group queries live in `apps/despesas/compras.py`.
- [x] Schema: `CompraDeMoeda`, migration `despesas/0015`. Migration `despesas/0016` drops `Despesa.compra_de_moeda`: the group is derived from the currency and the payment method, so no link is stored. No data migration: existing data is re-entered by hand.
- [x] Screens: the "Moeda estrangeira" section on the trip page with the consolidated totals (RF-22), the optional "Pago com moeda estrangeira" field on the expense form (RF-23) and the separate statement screen (RF-24).
- [x] Cut from the old feature: average cost, planned-expense reservation, closing the balance on completion, hidden "não alocada" rows and stored `valor_restante`/`custo_restante`.

## Out of sequence: expenses grouped by category
Done at the owner's request, before Phase 7.
- [x] RN-35: the expense report groups the expenses by category, from the largest total to the smallest, with the total of each category in BRL next to its name, always computed from the expenses.
- [x] Rule in `servicos/planejamento.py` (`totais_por_categoria`) with unit tests; the grouping query lives in `apps/despesas/views.py`.
- [x] RF-25: the expense screen shows one table per category (date, description, original amount, BRL amount, situation, and the Efetivar/Editar/Excluir actions) with the category total next to the category name, plus the trip total at the end. The payment-method column was dropped from this screen.

## Out of sequence: currency list and conditional fields on the expense form
Done at the owner's request, before Phase 7.
- [x] RN-36: the expense currency is a closed list, with BRL as default and USD, EUR, ARS, ZAR, BRL, MXN and GBP first, followed by UYU, CLP and PEN, then the currencies already used in the trip. A currency outside the list is refused.
- [x] RN-32 (later): the purchase currency is the same closed list without BRL, with the ISO codes spelled out. The currency of the purchase being edited stays in the list, so an old purchase is not silently changed.
- [x] RN-37: the rate field only shows for a currency other than BRL, and the "Pago com moeda estrangeira" field only shows for a foreign currency paid with a prepaid card or cash. The same rule runs on the server, so a hidden field is not validated.
- [x] RN-38: the foreign-currency group offered on the expense form always has the same currency chosen for the expense; a group of another currency is neither offered nor accepted.
- [x] RN-39: the rate field comes after the payment method and is not asked when the expense is paid with the foreign-currency balance (the rate comes from the group). Clearing the balance brings the field back.
- [x] RN-40: the "Sugerir cotação" button and its help text only show when the rate is asked (foreign currency and no balance chosen).
- [x] RN-41: a planned expense has no payment method yet, so the form hides the payment method and the balance fields and stores an empty payment method. The rate is still asked for a foreign currency.
- [x] RN-42: the trip list shows how many days each trip lasts, from the dates (both ends included) or from the stand-by day count. RF-27.
- [x] Rules in `servicos/moeda.py` (`MOEDAS_SUGERIDAS`, `moedas_para_escolha`, `rotulo_da_moeda`) with unit tests; the visibility rule lives in `DespesaForm.campos_visiveis` and is mirrored by `static/js/despesa_formulario.js` for the browser. The currency filter of the group list lives in `apps/despesas/compras.py` (`grupos_com_saldo`).
- [x] RF-26: the currency dropdown and the conditional fields on the expense form.

## Out of sequence: leftover foreign currency on completion
Done at the owner's request, before Phase 7.
- [x] RN-43: a trip cannot be completed while any prepaid-card or cash group still holds a positive balance. The completion screen lists those groups and offers "Novo gasto" (the expense form opens with the group and the currency chosen) or "Sacar o saldo".
- [x] A withdrawal is a money transfer like the purchase: it does not enter the trip total, it is an exit in the group statement and it lowers the balance. It stores type, currency, amount and date; it stores no rate, because the rate would change nothing (the withdrawal is not a cost). It cannot pass the group balance. Deleting a withdrawal is blocked while it would leave the group negative.
- [x] Rules in `servicos/despesas.py` (`validar_saque`, `saldos_a_alocar`, `ContaCorrente.sacado`, `Movimento.saque_id`) with unit tests; the block rule lives in `servicos/viagens.py` (`motivo_de_bloqueio_por_saldo`).
- [x] Schema: `SaqueDeMoeda`, migration `despesas/0017`. Migration `despesas/0018` drops the rate and the BRL amount, which nothing read.
- [x] RF-28/RF-29: the completion screen with the leftover balances, the withdrawal form and the delete screen; the statement marks the withdrawal and offers to delete it; the trip page shows the withdrawn total per group.

## Out of sequence: allocating the foreign currency by the group average
Done at the owner's request, before Phase 7.
- [x] RN-44: the BRL value of a group is the total paid for its purchases, and it is allocated over what consumed the group, proportionally to the units: the average is the weighted rate of the purchases, each expense and each withdrawal is worth its units at that average, and the units left in the group keep the rest. Spent plus withdrawn plus left always equals the group's BRL value, so the leftover currency never loses value.
- [x] The rounding happens once, on the whole consumption: every movement gets its value rounded to cents and the leftover cents go to the oldest movements, one cent each.
- [x] RN-08/RN-39/RN-43: the rate of an expense paid with the balance and of a withdrawal is the group average, never typed; the form hides the rate field and the suggestion button when a group applies. A group without purchases (an old currency) keeps the typed rate.
- [x] Cash and prepaid card are always separate groups, even in the same currency.
- [x] Rules in `servicos/despesas.py` (`media_do_grupo`, `realocar_grupo`, `rateio_do_grupo`) with unit tests; the queries and the realignment live in `apps/despesas/compras.py` (`consumos_do_grupo`, `realocar_grupo`, `resumo_do_grupo`).
- [x] Schema: migration `despesas/0019` brings back `SaqueDeMoeda.cotacao` and `SaqueDeMoeda.valor_brl`, which migration `0018` had dropped before this rule existed.
- [x] The trip page and the statement show the group average and the BRL closing (bought, spent, withdrawn, left).

## Out of sequence: trip page expenses grouped by category
Done at the owner's request, before Phase 7.
- [x] RN-45: the trip page shows the expenses grouped by category, with the effective and the planned total of each one. The categories come in descending order of the category total, with a tie-break by name; each of the two columns lists only the categories with an expense in that situation, also in descending order.
- [x] Rule in `servicos/planejamento.py` (`totais_por_categoria_e_situacao`) with unit tests.
- [x] RF-30: the trip page replaces the one-line-per-expense lists with the two category columns (effective and planned), keeping the three trip totals at the top. The individual expenses stay in the expense report.

## Phase 7: Production
- [ ] `.env` on the main computer: DEBUG off, ALLOWED_HOSTS set.
- [x] Production-like Compose service running on Debian (confirmed by the successful server backup).
- [ ] Run `scripts/backup_from_debian.sh` from the development PC (one SSH password prompt) and verify the copied backup.
- [ ] Schedule the backup pull on the development PC.
- [ ] Restore tested once.
- [ ] CI runs `make check` on each push.
- [ ] The production container can reach `api.frankfurter.dev` over HTTPS (rate suggestion).

## Backlog (deferred, no phase yet)
- [x] Trip list UX (done out of sequence, branch `ux-improvements`): a compact table with one row per trip (name, start, end, total; newest first; "Editar" only for trips in planning); stand-by trips moved to their own page ("Viagens em stand-by", with the type filter) and a "Custo global" (realized plus planned, purchases and loads not counted twice, RN-14) on each planning or stand-by trip. The yearly totals (RN-23) are unchanged.
- [x] Change or delete a balance purchase or load (RN-21): from the expense list; amount, rate and date can change (type and currency cannot, and the IOF rate stays as recorded); allowed only while the balance is open and nothing was spent from it, and not below what planned costs reserve. Deleting the only purchase removes the balance.
- [x] Unallocated balance as a realized cost (RN-14): a purchase or load is a realized cost titled "Compra de moeda estrangeira não alocada"; a use or a planned reservation takes its BRL value out of that line, so the total (realized plus planned) counts each amount once. The expense list shows the unallocated amount. Existing purchase rows were renamed by migration `0008` (data only).
- [x] Delete expenses and other posted data, in the screens that create them (RN-21): every posted row now has a delete path guarded by its rules — trips, destinations, itinerary activities, expenses, foreign-currency purchases (`compras/<pk>/excluir/`) and withdrawals (`saques/<pk>/excluir/`).
- [x] Default expense categories (done out of sequence at the owner's request): migration `despesas/0012` seeds Transporte, Hospedagem, Alimentação, Passeios e Lazer, Compras, Taxas e Serviços e Outros (Seguro stays); the old "Passeios" is renamed to "Passeios e Lazer" only when that avoids a duplicate. The one-time import reuses an existing default instead of creating a duplicate.
- [x] Remove the balances feature (done out of sequence; see the section above).

## Out of scope for the first version (spec section 1)
Expense splitting, reservation checklists, charts and reports, per-category budgets, bank spread.
