from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from servicos import planejamento


@dataclass
class DespesaFalsa:
    valor_brl: Decimal | None


def test_total_sums_the_expenses():
    despesas = [DespesaFalsa(Decimal("100.00")), DespesaFalsa(Decimal("50.50"))]

    assert planejamento.total_da_viagem(despesas) == Decimal("150.50")


def test_total_without_expenses_is_zero():
    assert planejamento.total_da_viagem([]) == Decimal(0)


def test_totals_per_year_sum_by_end_year_newest_first():
    itens = [
        (date(2025, 1, 10), Decimal("100.00")),
        (date(2026, 3, 1), Decimal("50.00")),
        (date(2025, 12, 31), Decimal("25.50")),
    ]

    totais = planejamento.totais_por_ano(itens)

    assert list(totais) == [2026, 2025]
    assert totais == {2026: Decimal("50.00"), 2025: Decimal("125.50")}


def test_totals_per_year_without_trips_is_empty():
    assert planejamento.totais_por_ano([]) == {}
