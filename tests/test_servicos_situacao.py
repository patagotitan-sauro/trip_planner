from decimal import Decimal

import pytest

from servicos.despesas import EFETIVO, PLANEJADO, pode_efetivar
from servicos.saldos import EstadoDoSaldo, cabe_na_reserva, disponivel


def _estado(valor):
    return EstadoDoSaldo(Decimal(valor), Decimal(valor))


def test_only_a_planned_expense_can_be_made_effective():
    assert pode_efetivar(PLANEJADO) is True
    assert pode_efetivar(EFETIVO) is False


def test_reservations_reduce_what_is_available():
    assert disponivel(_estado("100"), Decimal("30")) == Decimal("70")


def test_available_never_goes_below_zero():
    assert disponivel(_estado("100"), Decimal("150")) == Decimal(0)


def test_planned_expense_fits_when_the_balance_covers_it():
    assert cabe_na_reserva(_estado("100"), Decimal("30"), Decimal("70")) is True


def test_planned_expense_does_not_fit_beyond_the_available_amount():
    assert cabe_na_reserva(_estado("100"), Decimal("30"), Decimal("70.01")) is False


def test_correction_that_raises_the_reserve_is_checked_against_others():
    # Editing a planned expense from 40 to 80 while another one reserves 30 out of 100.
    assert cabe_na_reserva(_estado("100"), Decimal("30"), Decimal("80")) is False
    assert cabe_na_reserva(_estado("100"), Decimal("30"), Decimal("70")) is True


def test_negative_reserve_is_rejected():

    with pytest.raises(ValueError):
        cabe_na_reserva(_estado("100"), Decimal(0), Decimal("-1"))
