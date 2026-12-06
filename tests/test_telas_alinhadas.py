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
    _gasto(planejada, "100.00", "efetivo", "Voo")
    _gasto(planejada, "50.00", "planejado", "Hotel")

    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert "Nenhum gasto planejado ainda" not in html
    assert "Nenhum gasto efetivo ainda" not in html
    assert "Hotel" in html and "Voo" in html


def test_trip_page_says_when_a_column_is_empty(logado, planejada):
    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert "Nenhum gasto planejado ainda" in html
    assert "Nenhum gasto efetivo ainda" in html


def test_trip_page_shows_expenses_before_destinations_and_itinerary(logado, planejada):
    html = logado.get(reverse("viagens:detalhe", args=[planejada.pk])).content.decode()

    assert html.index("<h2>Gastos</h2>") < html.index("Destinos")
    assert html.index("<h2>Gastos</h2>") < html.index("<h2>Roteiro</h2>")
