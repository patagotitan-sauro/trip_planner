from dataclasses import dataclass
from decimal import Decimal

import pytest

from servicos.despesas import EFETIVO, PLANEJADO
from servicos.planejamento import total_por_situacao
from servicos.viagens import (
    motivo_de_bloqueio_da_conclusao,
    validar_numero_de_pessoas,
)


@dataclass
class DespesaFalsa:
    situacao: str
    valor_brl: Decimal | None


def test_totals_are_kept_apart_by_situation():
    despesas = [
        DespesaFalsa(EFETIVO, Decimal("100.00")),
        DespesaFalsa(PLANEJADO, Decimal("40.50")),
        DespesaFalsa(PLANEJADO, Decimal("9.50")),
    ]

    assert total_por_situacao(despesas) == {
        EFETIVO: Decimal("100.00"),
        PLANEJADO: Decimal("50.00"),
    }


def test_situation_totals_are_zero_when_there_are_no_expenses():
    assert total_por_situacao([]) == {EFETIVO: Decimal(0), PLANEJADO: Decimal(0)}


def test_trip_with_planned_expenses_cannot_be_completed():
    assert motivo_de_bloqueio_da_conclusao(1) is not None


def test_trip_without_planned_expenses_can_be_completed():
    assert motivo_de_bloqueio_da_conclusao(0) is None


@pytest.mark.parametrize("numero", [1, 2, 3, 4])
def test_number_of_people_accepts_one_to_four(numero):
    assert validar_numero_de_pessoas(numero) is None


@pytest.mark.parametrize("numero", [0, 5, -1])
def test_number_of_people_rejects_values_outside_one_to_four(numero):
    assert validar_numero_de_pessoas(numero) is not None


def test_number_of_people_is_required():
    assert validar_numero_de_pessoas(None) is not None
