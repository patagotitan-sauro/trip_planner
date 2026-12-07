from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.despesas.models import Categoria, Despesa
from apps.viagens.models import EstadoViagem, Viagem


@pytest.fixture
def planejada(db):
    return Viagem.objects.create(
        nome="Sul",
        estado=EstadoViagem.PLANEJAMENTO,
        data_inicio=date(2027, 3, 10),
        data_fim=date(2027, 3, 20),
        numero_de_pessoas=3,
    )


def _gasto(viagem, valor, situacao, descricao):
    return Despesa.objects.create(
        viagem=viagem,
        categoria=Categoria.objects.create(nome=f"{descricao}-cat"),
        descricao=descricao,
        valor_original=Decimal(valor),
        moeda="BRL",
        cotacao=Decimal(1),
        valor_brl=Decimal(valor),
        situacao=situacao,
    )


def test_trip_list_shows_the_planned_total_as_effective_plus_planned(logado, planejada):
    _gasto(planejada, "100.00", "efetivo", "Voo")
    _gasto(planejada, "50.00", "planejado", "Hotel")

    html = logado.get(reverse("viagens:inicio")).content.decode()

    assert "Total previsto: <strong>R$ 150" in html


def test_trip_page_shows_people_count_and_the_three_totals(logado, planejada):
    _gasto(planejada, "100.00", "efetivo", "Voo")
    _gasto(planejada, "50.00", "planejado", "Hotel")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert "3 pessoas" in html
    assert "R$ 150" in html
    assert "R$ 100" in html
    assert "R$ 50" in html


def test_trip_page_lists_effective_and_planned_expenses_in_their_own_column(logado, planejada):
    """RN-45: the page groups the expenses by category, not by one line per expense."""
    _gasto(planejada, "100.00", "efetivo", "Voo")
    _gasto(planejada, "50.00", "planejado", "Hotel")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert "Nenhum gasto planejado ainda" not in html
    assert "Nenhum gasto efetivo ainda" not in html
    assert "Voo-cat" in html and "Hotel-cat" in html


def test_trip_page_says_when_a_column_is_empty(logado, planejada):
    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert "Nenhum gasto planejado ainda" in html
    assert "Nenhum gasto efetivo ainda" in html


def test_trip_page_shows_the_effective_column_before_the_planned_one(logado, planejada):
    _gasto(planejada, "100.00", "efetivo", "Voo")
    _gasto(planejada, "50.00", "planejado", "Hotel")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert html.index("<strong>Efetivos</strong>") < html.index("<strong>Planejados</strong>")
    assert html.index("Voo-cat") < html.index("Hotel-cat")


def test_trip_page_shows_expenses_before_destinations_and_itinerary(logado, planejada):
    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert html.index("<h2>Gastos</h2>") < html.index("Destinos")
    assert html.index("<h2>Gastos</h2>") < html.index("<h2>Roteiro</h2>")


def _gasto_em(viagem, valor, situacao, categoria):
    from apps.despesas.models import Categoria as _Categoria

    return Despesa.objects.create(
        viagem=viagem,
        categoria=_Categoria.objects.get_or_create(nome=categoria)[0],
        descricao=f"Gasto {categoria}",
        valor_original=Decimal(valor),
        moeda="BRL",
        cotacao=Decimal(1),
        valor_brl=Decimal(valor),
        situacao=situacao,
    )


def test_trip_page_groups_the_effective_expenses_by_category_from_the_largest_to_the_smallest(
    logado, planejada
):
    """RN-45: the effective column lists the categories, largest total first."""
    _gasto_em(planejada, "100.00", "efetivo", "Hospedagem")
    _gasto_em(planejada, "300.00", "efetivo", "Alimentação")
    _gasto_em(planejada, "40.00", "efetivo", "Hospedagem")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()
    efetivos = html.split("<strong>Efetivos</strong>")[1].split("</article>")[0]

    assert efetivos.index("Alimentação") < efetivos.index("Hospedagem")
    assert efetivos.count("Hospedagem") == 1
    assert "R$ 140" in efetivos


def test_trip_page_groups_the_planned_expenses_by_category(logado, planejada):
    _gasto_em(planejada, "100.00", "planejado", "Hospedagem")
    _gasto_em(planejada, "40.00", "planejado", "Hospedagem")
    _gasto_em(planejada, "900.00", "planejado", "Transporte")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()
    planejados = html.split("<strong>Planejados</strong>")[1].split("</article>")[0]

    assert planejados.index("Transporte") < planejados.index("Hospedagem")
    assert "R$ 140" in planejados


def test_trip_page_puts_each_category_total_in_the_column_of_its_situation(logado, planejada):
    _gasto_em(planejada, "100.00", "efetivo", "Hospedagem")
    _gasto_em(planejada, "40.00", "planejado", "Transporte")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()
    efetivos = html.split("<strong>Efetivos</strong>")[1].split("</article>")[0]
    planejados = html.split("<strong>Planejados</strong>")[1].split("</article>")[0]

    assert "Hospedagem" in efetivos and "Transporte" not in efetivos
    assert "Transporte" in planejados and "Hospedagem" not in planejados


def test_trip_page_has_no_expense_table(logado, planejada):
    """RN-45: the page aggregates by category; the item tables stay in the expense report."""
    _gasto_em(planejada, "100.00", "efetivo", "Hospedagem")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert "<th>Categoria</th>" not in html
