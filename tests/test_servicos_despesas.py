from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pytest

from servicos import despesas


def _calcular(valor, moeda="USD", cotacao="5"):
    return despesas.calcular_despesa(
        Decimal(valor), moeda, None if cotacao is None else Decimal(cotacao)
    )


def test_foreign_currency_is_converted_at_the_given_rate():
    resultado = _calcular("100.00", cotacao="5")

    assert resultado.cotacao == Decimal("5")
    assert resultado.valor_brl == Decimal("500.00")


def test_brl_expense_keeps_rate_one():
    resultado = _calcular("250.00", moeda="BRL", cotacao=None)

    assert resultado.cotacao == Decimal(1)
    assert resultado.valor_brl == Decimal("250.00")


def test_brl_expense_ignores_a_given_rate():
    assert _calcular("10.00", moeda="BRL", cotacao="99").valor_brl == Decimal("10.00")


def test_zero_amount_gives_zero():
    assert _calcular("0.00").valor_brl == Decimal("0.00")


def test_negative_amount_is_rejected():
    with pytest.raises(ValueError, match="negativo"):
        _calcular("-1.00")


def test_foreign_currency_without_rate_is_rejected():
    with pytest.raises(ValueError, match="cotação"):
        _calcular("10.00", cotacao=None)


def test_rate_with_eight_decimals_is_used_without_early_rounding():
    resultado = _calcular("100.00", cotacao="5.12345678")

    assert resultado.valor_brl == Decimal("512.35")
    assert resultado.cotacao == Decimal("5.12345678")


def test_currency_without_decimal_places_converts_and_rounds_to_cents():
    # 1000 JPY at 0.03512345 BRL per yen.
    assert _calcular("1000", moeda="JPY", cotacao="0.03512345").valor_brl == Decimal("35.12")


@pytest.mark.parametrize(
    ("moeda", "forma", "erro"),
    [
        ("BRL", "", False),
        ("BRL", "pix", False),
        ("USD", "cartao_credito", False),
        ("USD", "dinheiro", True),
        ("USD", "cartao_pre_pago", True),
        ("USD", "pix", True),
        ("USD", "cartao_debito", True),
        ("USD", "", True),
    ],
)
def test_payment_method_rules_by_currency(moeda, forma, erro):
    mensagem = despesas.validar_forma_de_pagamento(moeda, forma)

    assert (mensagem is not None) is erro


@dataclass
class DespesaFalsa:
    valor_brl: Decimal | None


def test_total_adds_converted_amounts():
    itens = [DespesaFalsa(Decimal("100.00")), DespesaFalsa(Decimal("0.01"))]

    assert despesas.total_em_brl(itens) == Decimal("100.01")


def test_total_of_nothing_is_zero():
    assert despesas.total_em_brl([]) == Decimal(0)


def test_total_rejects_an_expense_without_brl_amount():
    with pytest.raises(ValueError, match="sem valor em BRL"):
        despesas.total_em_brl([DespesaFalsa(None)])


def test_purchase_converts_the_foreign_amount_to_brl():
    resultado = despesas.calcular_compra(Decimal("1000.00"), "USD", Decimal("5.40"))

    assert resultado.cotacao == Decimal("5.40")
    assert resultado.valor_brl == Decimal("5400.00")


def test_purchase_keeps_the_rate_with_eight_decimals():
    resultado = despesas.calcular_compra(Decimal("100.00"), "USD", Decimal("5.12345678"))

    assert resultado.valor_brl == Decimal("512.35")


def test_purchase_in_reais_is_rejected():
    with pytest.raises(ValueError, match="moeda estrangeira"):
        despesas.calcular_compra(Decimal("100.00"), "BRL", Decimal("1"))


@pytest.mark.parametrize("valor", ["0.00", "-1.00"])
def test_purchase_needs_a_positive_amount(valor):
    with pytest.raises(ValueError, match="positivo"):
        despesas.calcular_compra(Decimal(valor), "USD", Decimal("5"))


def test_purchase_balance_is_what_is_left_after_the_linked_expenses():
    saldo = despesas.saldo_da_compra(Decimal("1000.00"), [Decimal("300.00"), Decimal("120.50")])

    assert saldo == Decimal("579.50")


def test_purchase_without_linked_expenses_keeps_its_full_amount():
    assert despesas.saldo_da_compra(Decimal("1000.00"), []) == Decimal("1000.00")


def test_using_more_than_the_balance_is_refused():
    mensagem = despesas.validar_uso_do_saldo(Decimal("400.00"), Decimal("300.00"))

    assert mensagem is not None
    assert "300,00" in mensagem


def test_using_exactly_the_balance_is_allowed():
    assert despesas.validar_uso_do_saldo(Decimal("300.00"), Decimal("300.00")) is None


def test_withdrawal_only_takes_foreign_currency():
    mensagem = despesas.validar_saque(Decimal("10.00"), "BRL", Decimal("100.00"))

    assert mensagem is not None
    assert "moeda estrangeira" in mensagem


@pytest.mark.parametrize("valor", ["0.00", "-1.00"])
def test_withdrawal_needs_a_positive_amount(valor):
    mensagem = despesas.validar_saque(Decimal(valor), "USD", Decimal("100.00"))

    assert mensagem is not None
    assert "positivo" in mensagem


def test_withdrawing_more_than_the_balance_is_refused():
    mensagem = despesas.validar_saque(Decimal("200.00"), "USD", Decimal("194.56"))

    assert mensagem is not None
    assert "194,56" in mensagem


def test_withdrawing_exactly_the_balance_is_allowed():
    assert despesas.validar_saque(Decimal("194.56"), "USD", Decimal("194.56")) is None


def test_only_groups_with_a_positive_balance_need_allocating():
    contas = despesas.consolidar_compras(
        [
            _compra("1000.00", tipo="cartao_pre_pago", moeda="USD", ordem=1),
            _gasto("1000.00", tipo="cartao_pre_pago", moeda="USD", ordem=2),
            _compra("500.00", tipo="dinheiro", moeda="USD", ordem=3),
        ]
    )

    sobrando = despesas.saldos_a_alocar(contas)

    assert [(conta.tipo, conta.moeda) for conta in sobrando] == [("dinheiro", "USD")]
    assert sobrando[0].saldo == Decimal("500.00")


def test_a_group_left_negative_does_not_need_allocating():
    contas = despesas.consolidar_compras(
        [_compra("100.00", moeda="ZAR"), _gasto("600.00", moeda="ZAR")]
    )

    assert despesas.saldos_a_alocar(contas) == []


def _compra(valor, *, tipo="cartao_pre_pago", moeda="USD", data=None, ordem=0):
    return despesas.Movimento(
        tipo=tipo,
        rotulo="Cartão pré-pago",
        moeda=moeda,
        data=data,
        descricao="Compra",
        valor=Decimal(valor),
        compra=True,
        ordem=ordem,
    )


def _gasto(valor, *, tipo="cartao_pre_pago", moeda="USD", data=None, ordem=0, planejado=False):
    return despesas.Movimento(
        tipo=tipo,
        rotulo="Cartão pré-pago",
        moeda=moeda,
        data=data,
        descricao="Hotel",
        valor=Decimal(valor),
        compra=False,
        planejado=planejado,
        ordem=ordem,
    )


def _saque(valor, *, tipo="cartao_pre_pago", moeda="USD", data=None, ordem=0):
    return despesas.Movimento(
        tipo=tipo,
        rotulo="Cartão pré-pago",
        moeda=moeda,
        data=data,
        descricao="Saque",
        valor=Decimal(valor),
        compra=False,
        saque_id=ordem,
        ordem=ordem,
    )


def test_statement_runs_the_balance_from_the_purchases_and_expenses():
    linhas = despesas.extrato_da_conta_corrente(
        [
            _compra("1000.00", data=date(2027, 3, 1), ordem=1),
            _gasto("300.00", data=date(2027, 3, 5), ordem=2),
            _gasto("120.50", data=date(2027, 3, 9), ordem=3),
        ]
    )

    assert [linha.saldo for linha in linhas] == [
        Decimal("1000.00"),
        Decimal("700.00"),
        Decimal("579.50"),
    ]
    assert linhas[0].entrada == Decimal("1000.00")
    assert linhas[0].saida == Decimal("0")
    assert linhas[1].entrada == Decimal("0")
    assert linhas[1].saida == Decimal("300.00")


def test_statement_orders_by_date_and_puts_undated_movements_last():
    linhas = despesas.extrato_da_conta_corrente(
        [
            _gasto("10.00", data=None, ordem=1),
            _compra("100.00", data=date(2027, 3, 5), ordem=2),
            _gasto("20.00", data=date(2027, 3, 1), ordem=3),
        ]
    )

    assert [linha.data for linha in linhas] == [date(2027, 3, 1), date(2027, 3, 5), None]
    assert linhas[-1].saldo == Decimal("70.00")


def test_statement_keeps_the_given_order_when_dates_tie():
    linhas = despesas.extrato_da_conta_corrente(
        [
            _compra("100.00", data=date(2027, 3, 1), ordem=1),
            _gasto("30.00", data=date(2027, 3, 1), ordem=2),
        ]
    )

    assert [linha.descricao for linha in linhas] == ["Compra", "Hotel"]
    assert linhas[-1].saldo == Decimal("70.00")


def test_statement_marks_planned_expenses():
    linhas = despesas.extrato_da_conta_corrente([_gasto("30.00", planejado=True)])

    assert linhas[0].planejado is True
    assert linhas[0].saldo == Decimal("-30.00")


def test_consolidation_groups_by_type_and_currency():
    contas = despesas.consolidar_compras(
        [
            _compra("1000.00", tipo="cartao_pre_pago", moeda="USD", ordem=1),
            _gasto("300.00", tipo="cartao_pre_pago", moeda="USD", ordem=2),
            _compra("500.00", tipo="dinheiro", moeda="USD", ordem=3),
            _compra("200.00", tipo="dinheiro", moeda="EUR", ordem=4),
        ]
    )

    por_chave = {(conta.tipo, conta.moeda): conta for conta in contas}
    assert set(por_chave) == {("cartao_pre_pago", "USD"), ("dinheiro", "USD"), ("dinheiro", "EUR")}
    cartao = por_chave[("cartao_pre_pago", "USD")]
    assert cartao.comprado == Decimal("1000.00")
    assert cartao.gasto == Decimal("300.00")
    assert cartao.saldo == Decimal("700.00")
    assert len(cartao.linhas) == 2
    assert por_chave[("dinheiro", "EUR")].saldo == Decimal("200.00")


def test_consolidation_of_nothing_is_empty():
    assert despesas.consolidar_compras([]) == []


def test_withdrawal_shows_as_an_exit_in_the_statement_and_leaves_the_group():
    contas = despesas.consolidar_compras(
        [
            _compra("1000.00", data=date(2027, 3, 1), ordem=1),
            _gasto("800.00", data=date(2027, 3, 5), ordem=2),
            _saque("194.56", data=date(2027, 3, 9), ordem=3),
        ]
    )

    conta = contas[0]
    assert conta.comprado == Decimal("1000.00")
    assert conta.gasto == Decimal("800.00")
    assert conta.sacado == Decimal("194.56")
    assert conta.saldo == Decimal("5.44")
    saida = conta.linhas[-1]
    assert saida.saida == Decimal("194.56")
    assert saida.entrada == Decimal("0")
    assert saida.saque_id == 3


def test_withdrawal_is_not_counted_as_a_spent_amount():
    contas = despesas.consolidar_compras([_compra("100.00"), _saque("100.00", ordem=1)])

    assert contas[0].gasto == Decimal(0)


def test_group_average_is_the_weighted_rate_of_the_purchases():
    assert despesas.media_do_grupo(Decimal("850.00"), Decimal("4591.70")) == Decimal("5.40200000")


def test_group_without_purchases_has_no_average():
    with pytest.raises(ValueError, match="não tem moeda"):
        despesas.media_do_grupo(Decimal(0), Decimal("10.00"))


def test_allocation_gives_each_expense_its_units_at_the_average():
    consumido, restante = despesas.rateio_do_grupo(
        Decimal("850.00"), Decimal("4591.70"), [("gasto", Decimal("800.00"))]
    )

    assert consumido == Decimal("4321.60")
    assert restante == Decimal("270.10")


def test_allocation_keeps_the_value_of_the_units_left_in_the_group():
    """RN-44: what is left is worth its units; the money never disappears."""
    consumido, restante = despesas.rateio_do_grupo(
        Decimal("2500.00"), Decimal("13921.45"), [("gasto", Decimal("2450.00"))]
    )

    assert consumido + restante == Decimal("13921.45")
    assert restante == Decimal("278.43")


def test_allocation_of_a_group_with_nothing_spent_is_all_left():
    consumido, restante = despesas.rateio_do_grupo(Decimal("15000.00"), Decimal("4893.60"), [])

    assert consumido == Decimal(0)
    assert restante == Decimal("4893.60")


def test_allocation_of_a_negative_balance_follows_the_same_rule():
    consumido, restante = despesas.rateio_do_grupo(
        Decimal("100.00"), Decimal("500.00"), [("gasto", Decimal("150.00"))]
    )

    assert consumido == Decimal("750.00")
    assert restante == Decimal("-250.00")
    assert consumido + restante == Decimal("500.00")


def test_allocation_gives_the_leftover_cents_to_the_oldest_movements():
    linhas = despesas.realocar_grupo(
        Decimal("300.00"),
        Decimal("1000.00"),
        [(f"g{i}", Decimal("7.00")) for i in range(13)],
    )

    assert [linha.valor_brl for linha in linhas[:4]] == [Decimal("23.34")] * 4
    assert sum((linha.valor_brl for linha in linhas), Decimal(0)) == Decimal("303.33")


def test_allocation_of_a_consumed_total_rounds_once():
    """RN-44: the rounding happens on the whole consumption, not on each movement."""
    consumido, restante = despesas.rateio_do_grupo(
        Decimal("3.00"),
        Decimal("10.00"),
        [("a", Decimal("1.00")), ("b", Decimal("1.00")), ("c", Decimal("1.00"))],
    )

    assert consumido == Decimal("10.00")
    assert restante == Decimal(0)


def test_allocation_keeps_the_order_of_the_movements():
    linhas = despesas.realocar_grupo(
        Decimal("100.00"),
        Decimal("100.00"),
        [("primeiro", Decimal("10.00")), ("segundo", Decimal("10.00"))],
    )

    assert [linha.referencia for linha in linhas] == ["primeiro", "segundo"]
