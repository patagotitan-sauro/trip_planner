import re
from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.despesas.models import Categoria, CompraDeMoeda, Despesa, TipoCompra
from apps.viagens.models import EstadoViagem, Viagem


@pytest.fixture
def viagem(db):
    return Viagem.objects.create(
        nome="Argentina",
        estado=EstadoViagem.PLANEJAMENTO,
        data_inicio=date(2027, 3, 10),
        data_fim=date(2027, 3, 20),
    )


@pytest.fixture
def categoria(db):
    return Categoria.objects.get_or_create(nome="Hospedagem")[0]


def _compra(viagem, **extra):
    dados = {
        "tipo": TipoCompra.CARTAO_PRE_PAGO,
        "moeda": "USD",
        "valor": "1000,00",
        "cotacao": "5,40",
    }
    dados.update(extra)
    return dados


def _criar_compra(client, viagem, dados):
    return client.post(reverse("despesas:criar_compra", args=[viagem.pk]), dados)


def _despesa(categoria, **extra):
    dados = {
        "descricao": "Hotel",
        "categoria": categoria.pk,
        "moeda": "USD",
        "valor_original": "300,00",
        "cotacao": "5,40",
        "forma_pagamento": "cartao_credito",
    }
    dados.update(extra)
    return dados


def _pagar_com_grupo(client, viagem, categoria, chave="cartao_pre_pago|USD", **extra):
    """RN-34: pays an expense with the group of type and currency, not with one purchase.

    RN-38: the currency of the expense must match the currency of the group.
    """
    dados = {
        "grupo_de_moeda": chave,
        "moeda": chave.partition("|")[2],
        "cotacao": "",
        "forma_pagamento": "",
    }
    dados.update(extra)
    return client.post(reverse("despesas:criar", args=[viagem.pk]), _despesa(categoria, **dados))


def test_purchase_form_is_reachable_from_the_trip_page(logado, viagem):
    html = logado.get(reverse("viagens:detalhe", args=[viagem.pk])).content.decode()

    assert reverse("despesas:criar_compra", args=[viagem.pk]) in html
    assert "Moeda estrangeira" in html


def test_purchase_is_saved_with_its_brl_amount(logado, viagem):
    response = _criar_compra(logado, viagem, _compra(viagem))

    assert response.status_code == 302
    assert response.url == reverse("viagens:detalhe", args=[viagem.pk])
    compra = CompraDeMoeda.objects.get()
    assert compra.viagem == viagem
    assert compra.valor == Decimal("1000.00")
    assert compra.cotacao == Decimal("5.40000000")
    assert compra.valor_brl == Decimal("5400.00")


def test_purchase_in_reais_is_refused(logado, viagem):
    response = _criar_compra(logado, viagem, _compra(viagem, moeda="BRL"))

    assert response.status_code == 200
    assert "moeda estrangeira" in response.content.decode()
    assert not CompraDeMoeda.objects.exists()


def test_purchase_needs_a_positive_amount_and_rate(logado, viagem):
    sem_valor = _criar_compra(logado, viagem, _compra(viagem, valor="0"))
    sem_cotacao = _criar_compra(logado, viagem, _compra(viagem, cotacao="0"))

    assert "precisa ser positivo" in sem_valor.content.decode()
    assert "precisa ser positiva" in sem_cotacao.content.decode()
    assert not CompraDeMoeda.objects.exists()


def test_purchase_currency_comes_from_a_closed_list(logado, viagem):
    """RN-32: the purchase currency is picked from the list, with the codes spelled out."""
    html = logado.get(reverse("despesas:criar_compra", args=[viagem.pk])).content.decode()

    assert 'value="USD"' in html
    assert "USD — Dólar americano" in html
    assert 'value="UYU"' in html


def test_purchase_with_a_currency_outside_the_list_is_refused(logado, viagem):
    response = _criar_compra(logado, viagem, _compra(viagem, moeda="JPY"))

    assert response.status_code == 200
    assert "Faça uma escolha válida" in response.content.decode()
    assert not CompraDeMoeda.objects.exists()


def test_purchase_with_reais_is_refused(logado, viagem):
    """RN-32: a purchase is always foreign currency, so BRL is not in the list."""
    html = logado.get(reverse("despesas:criar_compra", args=[viagem.pk])).content.decode()

    assert 'value="BRL"' not in html


def test_an_old_purchase_keeps_its_currency_when_edited(logado, viagem):
    """An old purchase with a currency outside the list is not silently changed on save."""
    compra = CompraDeMoeda.objects.create(
        viagem=viagem,
        tipo=TipoCompra.DINHEIRO,
        moeda="JPY",
        valor=Decimal("100.00"),
        cotacao=Decimal("0.04"),
        valor_brl=Decimal("4.00"),
    )

    html = logado.get(
        reverse("despesas:editar_compra", args=[viagem.pk, compra.pk])
    ).content.decode()

    assert 'value="JPY" selected' in html


def test_an_old_purchase_is_still_saved_with_its_own_currency(logado, viagem):
    compra = CompraDeMoeda.objects.create(
        viagem=viagem,
        tipo=TipoCompra.DINHEIRO,
        moeda="JPY",
        valor=Decimal("100.00"),
        cotacao=Decimal("0.04"),
        valor_brl=Decimal("4.00"),
    )

    logado.post(
        reverse("despesas:editar_compra", args=[viagem.pk, compra.pk]),
        {
            "tipo": TipoCompra.DINHEIRO,
            "moeda": "JPY",
            "valor": "200,00",
            "cotacao": "0,04",
            "data": "",
        },
    )

    compra.refresh_from_db()
    assert compra.moeda == "JPY"
    assert compra.valor == Decimal("200.00")


def test_purchase_does_not_enter_the_trip_total(logado, viagem):
    _criar_compra(logado, viagem, _compra(viagem))

    html = logado.get(reverse("viagens:detalhe", args=[viagem.pk])).content.decode()
    total = re.search(r"Total da viagem</small>\s*<h3>R\$ ([\d.,]+)</h3>", html)

    assert total is not None
    assert total.group(1) == "0,00"


def test_expense_paid_with_the_group_takes_its_currency_and_rate(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))

    _pagar_com_grupo(logado, viagem, categoria)

    despesa = Despesa.objects.get()
    assert despesa.moeda == "USD"
    assert despesa.cotacao == Decimal("5.40000000")
    assert despesa.valor_brl == Decimal("1620.00")
    assert despesa.forma_pagamento == "cartao_pre_pago"


def test_expense_paid_with_a_cash_group_is_recorded_as_cash(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem, tipo=TipoCompra.DINHEIRO))

    _pagar_com_grupo(logado, viagem, categoria, chave="dinheiro|USD")

    assert Despesa.objects.get().forma_pagamento == "dinheiro"


def test_expense_paid_with_the_group_enters_the_trip_total(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria)

    html = logado.get(reverse("viagens:detalhe", args=[viagem.pk])).content.decode()

    assert "R$ 1.620,00" in html


def test_expense_cannot_spend_more_than_the_group_balance(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem, valor="100,00"))

    response = _pagar_com_grupo(logado, viagem, categoria, valor_original="300,00")

    assert response.status_code == 200
    assert "passa do saldo de moeda estrangeira" in response.content.decode()
    assert not Despesa.objects.exists()


def test_group_balance_drops_after_an_expense_paid_with_it(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria)

    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert "Saldo: <strong>700,00 USD</strong>" in html


def test_a_fully_used_group_is_not_offered_for_new_expenses(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem, valor="300,00"))
    _pagar_com_grupo(logado, viagem, categoria)

    html = logado.get(reverse("despesas:criar", args=[viagem.pk])).content.decode()

    assert "Cartão pré-pago · USD" not in html


def test_editing_an_expense_keeps_its_own_group_selectable(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem, valor="300,00"))
    _pagar_com_grupo(logado, viagem, categoria)
    despesa = Despesa.objects.get()

    html = logado.get(reverse("despesas:editar", args=[viagem.pk, despesa.pk])).content.decode()

    assert 'value="cartao_pre_pago|USD" selected' in html


def test_group_of_another_trip_is_not_offered(logado, viagem):
    outra = Viagem.objects.create(nome="Outra", estado=EstadoViagem.STAND_BY)
    _criar_compra(logado, outra, _compra(outra))

    html = logado.get(reverse("despesas:criar", args=[viagem.pk])).content.decode()

    assert "Cartão pré-pago · USD" not in html


def test_group_of_another_trip_is_refused_on_save(logado, viagem, categoria):
    outra = Viagem.objects.create(nome="Outra", estado=EstadoViagem.STAND_BY)
    _criar_compra(logado, outra, _compra(outra))

    response = _pagar_com_grupo(logado, viagem, categoria)

    assert response.status_code == 200
    assert "não é uma das escolhas disponíveis" in response.content.decode()
    assert not Despesa.objects.exists()


def test_group_list_carries_every_group_of_the_trip_for_the_browser_to_filter(logado, viagem):
    """RN-38: the server sends all the groups, so the browser can filter them by currency."""
    _criar_compra(logado, viagem, _compra(viagem, moeda="USD"))
    _criar_compra(logado, viagem, _compra(viagem, moeda="EUR"))

    html = logado.get(reverse("despesas:criar", args=[viagem.pk])).content.decode()

    assert "Cartão pré-pago · USD" in html
    assert "Cartão pré-pago · EUR" in html


def test_group_of_another_currency_is_refused_on_save(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem, moeda="EUR"))

    response = _pagar_com_grupo(logado, viagem, categoria, chave="cartao_pre_pago|EUR", moeda="USD")

    assert response.status_code == 200
    assert "mesma moeda do gasto" in response.content.decode()
    assert not Despesa.objects.exists()


def test_editing_an_expense_keeps_its_own_group_selected(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem, moeda="USD"))
    _criar_compra(logado, viagem, _compra(viagem, moeda="EUR"))
    _pagar_com_grupo(logado, viagem, categoria)
    despesa = Despesa.objects.get()

    html = logado.get(reverse("despesas:editar", args=[viagem.pk, despesa.pk])).content.decode()

    assert '<option value="cartao_pre_pago|USD" selected>' in html


def test_purchase_can_be_edited(logado, viagem):
    _criar_compra(logado, viagem, _compra(viagem))
    compra = CompraDeMoeda.objects.get()

    logado.post(
        reverse("despesas:editar_compra", args=[viagem.pk, compra.pk]),
        _compra(viagem, valor="2000,00"),
    )

    compra.refresh_from_db()
    assert compra.valor == Decimal("2000.00")
    assert compra.valor_brl == Decimal("10800.00")


def test_purchase_without_expenses_can_be_deleted(logado, viagem):
    _criar_compra(logado, viagem, _compra(viagem))
    compra = CompraDeMoeda.objects.get()
    url = reverse("despesas:excluir_compra", args=[viagem.pk, compra.pk])

    pagina = logado.get(url)
    assert pagina.status_code == 200
    assert "1.000,00 USD" in pagina.content.decode()

    resposta = logado.post(url)

    assert resposta.status_code == 302
    assert not CompraDeMoeda.objects.exists()


def test_purchase_can_be_deleted_while_the_group_still_covers_the_expenses(
    logado, viagem, categoria
):
    _criar_compra(logado, viagem, _compra(viagem, valor="1000,00"))
    _criar_compra(logado, viagem, _compra(viagem, valor="500,00"))
    _pagar_com_grupo(logado, viagem, categoria)
    compra = CompraDeMoeda.objects.get(valor=Decimal("500.00"))

    resposta = logado.post(reverse("despesas:excluir_compra", args=[viagem.pk, compra.pk]))

    assert resposta.status_code == 302
    assert list(CompraDeMoeda.objects.values_list("valor", flat=True)) == [Decimal("1000.00")]


def test_purchase_cannot_be_deleted_when_it_would_leave_a_negative_balance(
    logado, viagem, categoria
):
    _criar_compra(logado, viagem, _compra(viagem, valor="300,00"))
    _pagar_com_grupo(logado, viagem, categoria)
    compra = CompraDeMoeda.objects.get()

    resposta = logado.post(reverse("despesas:excluir_compra", args=[viagem.pk, compra.pk]))

    assert resposta.status_code == 302
    assert CompraDeMoeda.objects.exists()


def test_cannot_reach_a_purchase_through_another_trip(logado, viagem):
    _criar_compra(logado, viagem, _compra(viagem))
    compra = CompraDeMoeda.objects.get()
    outra = Viagem.objects.create(nome="Outra", estado=EstadoViagem.STAND_BY)

    response = logado.get(reverse("despesas:editar_compra", args=[outra.pk, compra.pk]))

    assert response.status_code == 404


def test_expense_list_shows_the_currency_and_the_category(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria)

    html = logado.get(reverse("despesas:lista", args=[viagem.pk])).content.decode()

    assert "300,00 USD" in html
    assert "<h3>Hospedagem</h3>" in html


def test_statement_screen_is_reachable_from_the_trip_page(logado, viagem):
    html = logado.get(reverse("viagens:detalhe", args=[viagem.pk])).content.decode()

    assert reverse("despesas:extrato", args=[viagem.pk]) in html
    assert "Ver extrato" in html


def test_statement_shows_the_running_balance_of_the_group(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria)

    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert "Cartão pré-pago · USD" in html
    assert "Comprado: <strong>1.000,00 USD</strong>" in html
    assert "Gasto: <strong>300,00 USD</strong>" in html
    assert "Saldo: <strong>700,00 USD</strong>" in html
    assert "1.000,00" in html
    assert "700,00" in html


def test_statement_lists_the_purchases_of_the_group_with_their_actions(logado, viagem):
    _criar_compra(logado, viagem, _compra(viagem))
    compra = CompraDeMoeda.objects.get()

    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert reverse("despesas:editar_compra", args=[viagem.pk, compra.pk]) in html
    assert reverse("despesas:excluir_compra", args=[viagem.pk, compra.pk]) in html


def test_statement_groups_by_type_and_currency(logado, viagem):
    _criar_compra(logado, viagem, _compra(viagem, tipo=TipoCompra.CARTAO_PRE_PAGO, moeda="USD"))
    _criar_compra(logado, viagem, _compra(viagem, tipo=TipoCompra.DINHEIRO, moeda="USD"))
    _criar_compra(logado, viagem, _compra(viagem, tipo=TipoCompra.DINHEIRO, moeda="EUR"))

    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert "Cartão pré-pago · USD" in html
    assert "Dinheiro · USD" in html
    assert "Dinheiro · EUR" in html


def test_statement_marks_a_planned_expense(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria, situacao="planejado")

    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert "Planejado" in html
    assert "Saldo: <strong>1.000,00 USD</strong>" in html


def test_statement_of_a_trip_without_purchases_is_empty(logado, viagem):
    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert "Nenhuma compra de moeda estrangeira ainda." in html


def test_trip_page_shows_only_the_consolidated_totals(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria)

    html = logado.get(reverse("viagens:detalhe", args=[viagem.pk])).content.decode()

    assert "Cartão pré-pago" in html
    assert "1.000,00" in html
    assert "300,00" in html
    assert "700,00" in html
    # The individual purchases moved to the statement screen.
    assert "1.000,00 USD (Cartão pré-pago)" not in html


def _resumo(viagem, chave):
    from apps.despesas.compras import contas_da_viagem, resumo_do_grupo

    conta = next(c for c in contas_da_viagem(viagem) if (c.tipo, c.moeda) == chave)
    return resumo_do_grupo(viagem, conta)


def test_the_allocated_value_of_an_expense_replaces_the_typed_rate(logado, viagem, categoria):
    """RN-44: the expense of a group is worth its units at the average, not at a typed rate."""
    _criar_compra(logado, viagem, _compra(viagem))  # 1000 USD por 5,40

    _pagar_com_grupo(logado, viagem, categoria, valor_original="400,00")

    gasto = Despesa.objects.get()
    assert gasto.cotacao == Decimal("5.40000000")
    assert gasto.valor_brl == Decimal("2160.00")


def test_the_typed_rate_is_ignored_when_the_expense_uses_a_group(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))

    _pagar_com_grupo(logado, viagem, categoria, valor_original="400,00", cotacao="99")

    assert Despesa.objects.get().valor_brl == Decimal("2160.00")


def test_the_average_of_two_purchases_weights_them_by_the_units(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _criar_compra(logado, viagem, _compra(viagem, valor="500,00", cotacao="6,00"))

    _pagar_com_grupo(logado, viagem, categoria, valor_original="1500,00")

    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["media"] == Decimal("5.60000000")
    assert resumo["gasto_brl"] == Decimal("8400.00")


def test_the_group_closes_when_the_expense_consumes_everything(logado, viagem, categoria):
    """RN-44: bought = spent + withdrawn + left, always."""
    _criar_compra(logado, viagem, _compra(viagem))

    _pagar_com_grupo(logado, viagem, categoria, valor_original="1000,00")

    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["comprado_brl"] == Decimal("5400.00")
    assert resumo["gasto_brl"] == Decimal("5400.00")
    assert resumo["sobra_brl"] == Decimal(0)


def test_the_group_closes_with_a_partial_expense(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))

    _pagar_com_grupo(logado, viagem, categoria, valor_original="400,00")

    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["gasto_brl"] == Decimal("2160.00")
    assert resumo["sobra_brl"] == Decimal("3240.00")
    assert resumo["gasto_brl"] + resumo["sobra_brl"] == resumo["comprado_brl"]


def test_two_groups_of_the_same_currency_are_allocated_separately(logado, viagem, categoria):
    """RN-44: cash and prepaid card are different groups, even in the same currency."""
    _criar_compra(logado, viagem, _compra(viagem))  # cartao, 1000 USD por 5,40
    _criar_compra(
        logado, viagem, _compra(viagem, tipo=TipoCompra.DINHEIRO, valor="1000,00", cotacao="5,00")
    )

    _pagar_com_grupo(logado, viagem, categoria, chave="dinheiro|USD", valor_original="500,00")

    dinheiro = _resumo(viagem, (TipoCompra.DINHEIRO, "USD"))
    cartao = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert dinheiro["media"] == Decimal("5.00000000")
    assert dinheiro["gasto_brl"] == Decimal("2500.00")
    assert cartao["gasto_brl"] == Decimal(0)
    assert cartao["sobra_brl"] == Decimal("5400.00")


def test_a_withdrawal_is_allocated_by_the_same_average(logado, viagem):
    """RN-44: the withdrawal comes out of the group at the group average."""
    _criar_compra(logado, viagem, _compra(viagem))

    logado.post(
        reverse("despesas:sacar", args=[viagem.pk, TipoCompra.CARTAO_PRE_PAGO, "USD"]),
        {"valor": "250,00"},
    )

    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["sacado_brl"] == Decimal("1350.00")
    assert resumo["sobra_brl"] == Decimal("4050.00")


def test_the_group_closes_with_an_expense_and_a_withdrawal(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria, valor_original="600,00")
    logado.post(
        reverse("despesas:sacar", args=[viagem.pk, TipoCompra.CARTAO_PRE_PAGO, "USD"]),
        {"valor": "400,00"},
    )

    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    soma = resumo["gasto_brl"] + resumo["sacado_brl"] + resumo["sobra_brl"]
    assert resumo["gasto_brl"] == Decimal("3240.00")
    assert resumo["sacado_brl"] == Decimal("2160.00")
    assert soma == resumo["comprado_brl"]


def test_editing_an_expense_realigns_the_group(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria, valor_original="400,00")
    gasto = Despesa.objects.get()

    logado.post(
        reverse("despesas:editar", args=[viagem.pk, gasto.pk]),
        _despesa(
            categoria,
            moeda="USD",
            valor_original="600,00",
            cotacao="",
            forma_pagamento="",
            grupo_de_moeda="cartao_pre_pago|USD",
        ),
    )

    gasto.refresh_from_db()
    assert gasto.valor_brl == Decimal("3240.00")
    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["sobra_brl"] == Decimal("2160.00")


def test_deleting_an_expense_realigns_the_group(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria, valor_original="400,00")
    gasto = Despesa.objects.get()

    logado.post(reverse("despesas:excluir", args=[viagem.pk, gasto.pk]))

    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["gasto_brl"] == Decimal(0)
    assert resumo["sobra_brl"] == Decimal("5400.00")


def test_a_second_purchase_reallocates_the_expenses_already_recorded(logado, viagem, categoria):
    """RN-44: a new purchase changes the average, so the old allocations follow it."""
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria, valor_original="500,00")

    _criar_compra(logado, viagem, _compra(viagem, valor="1000,00", cotacao="6,00"))

    gasto = Despesa.objects.get()
    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["media"] == Decimal("5.70000000")
    assert gasto.valor_brl == Decimal("2850.00")
    assert resumo["gasto_brl"] + resumo["sobra_brl"] == resumo["comprado_brl"]


def test_deleting_a_purchase_realigns_what_is_left(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _criar_compra(logado, viagem, _compra(viagem, valor="1000,00", cotacao="6,00"))
    _pagar_com_grupo(logado, viagem, categoria, valor_original="500,00")
    segunda = CompraDeMoeda.objects.order_by("-pk").first()

    logado.post(reverse("despesas:excluir_compra", args=[viagem.pk, segunda.pk]))

    resumo = _resumo(viagem, (TipoCompra.CARTAO_PRE_PAGO, "USD"))
    assert resumo["media"] == Decimal("5.40000000")
    assert Despesa.objects.get().valor_brl == Decimal("2700.00")
    assert resumo["gasto_brl"] + resumo["sobra_brl"] == resumo["comprado_brl"]


def test_the_statement_shows_the_brl_closing_of_the_group(logado, viagem, categoria):
    _criar_compra(logado, viagem, _compra(viagem))
    _pagar_com_grupo(logado, viagem, categoria, valor_original="400,00")

    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert "R$ 5.400,00" in html
    assert "R$ 2.160,00" in html
    assert "R$ 3.240,00" in html
    assert "Média do grupo" in html
