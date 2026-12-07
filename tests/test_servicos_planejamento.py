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


def test_totals_per_category_sum_each_category():
    itens = [
        ("Hospedagem", Decimal("400.00")),
        ("Transporte", Decimal("100.00")),
        ("Hospedagem", Decimal("100.00")),
    ]

    totais = planejamento.totais_por_categoria(itens)

    assert totais == [
        planejamento.TotalPorCategoria(categoria="Hospedagem", total=Decimal("500.00")),
        planejamento.TotalPorCategoria(categoria="Transporte", total=Decimal("100.00")),
    ]


def test_totals_per_category_go_from_the_largest_to_the_smallest():
    itens = [
        ("Transporte", Decimal("100.00")),
        ("Alimentação", Decimal("900.00")),
        ("Compras", Decimal("400.00")),
    ]

    totais = planejamento.totais_por_categoria(itens)

    assert [total.categoria for total in totais] == ["Alimentação", "Compras", "Transporte"]


def test_totals_per_category_break_ties_by_name():
    itens = [("Transporte", Decimal("100.00")), ("Alimentação", Decimal("100.00"))]

    totais = planejamento.totais_por_categoria(itens)

    assert [total.categoria for total in totais] == ["Alimentação", "Transporte"]


def test_totals_per_category_without_expenses_is_empty():
    assert planejamento.totais_por_categoria([]) == []


def test_totals_per_category_and_situation_split_each_category():
    """RN-45: each category shows its effective and its planned total."""
    grupos = planejamento.totais_por_categoria_e_situacao(
        [
            ("Hotel", "efetivo", Decimal("100.00")),
            ("Hotel", "planejado", Decimal("50.00")),
            ("Voo", "efetivo", Decimal("20.00")),
        ]
    )

    por_nome = {grupo.categoria: grupo for grupo in grupos}
    assert por_nome["Hotel"].efetivo == Decimal("100.00")
    assert por_nome["Hotel"].planejado == Decimal("50.00")
    assert por_nome["Hotel"].total == Decimal("150.00")
    assert por_nome["Voo"].planejado == Decimal(0)
    assert por_nome["Voo"].total == Decimal("20.00")


def test_totals_per_category_and_situation_go_from_the_largest_to_the_smallest():
    grupos = planejamento.totais_por_categoria_e_situacao(
        [
            ("Voo", "efetivo", Decimal("20.00")),
            ("Hotel", "planejado", Decimal("500.00")),
            ("Jantar", "efetivo", Decimal("90.00")),
        ]
    )

    assert [grupo.categoria for grupo in grupos] == ["Hotel", "Jantar", "Voo"]


def test_totals_per_category_and_situation_compare_the_whole_category_not_one_situation():
    """RN-45: the order is the category total, not the effective or the planned one alone."""
    grupos = planejamento.totais_por_categoria_e_situacao(
        [
            ("Hotel", "efetivo", Decimal("10.00")),
            ("Hotel", "planejado", Decimal("90.00")),
            ("Voo", "efetivo", Decimal("80.00")),
        ]
    )

    assert [grupo.categoria for grupo in grupos] == ["Hotel", "Voo"]


def test_totals_per_category_and_situation_break_ties_by_name():
    grupos = planejamento.totais_por_categoria_e_situacao(
        [("Zebra", "efetivo", Decimal("10.00")), ("Alfa", "efetivo", Decimal("10.00"))]
    )

    assert [grupo.categoria for grupo in grupos] == ["Alfa", "Zebra"]


def test_totals_per_category_and_situation_without_expenses_is_empty():
    assert planejamento.totais_por_categoria_e_situacao([]) == []
