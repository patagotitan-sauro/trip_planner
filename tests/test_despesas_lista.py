from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.despesas.models import Categoria, Despesa
from apps.viagens.models import AtividadeRoteiro, EstadoViagem, Viagem


@pytest.fixture
def viagem(db):
    return Viagem.objects.create(nome="Sul", estado=EstadoViagem.STAND_BY)


@pytest.fixture
def categoria(db):
    return Categoria.objects.create(nome="Teste de categoria")


def _despesa(viagem, categoria, **extra):
    dados = {
        "viagem": viagem,
        "categoria": categoria,
        "descricao": "Item",
        "valor_original": Decimal("100.00"),
        "moeda": "BRL",
        "cotacao": Decimal(1),
        "valor_brl": Decimal("100.00"),
    }
    dados.update(extra)
    return Despesa.objects.create(**dados)


def _html(client, viagem):
    return client.get(reverse("despesas:lista", args=[viagem.pk])).content.decode()


def test_empty_list_says_there_is_nothing_yet(logado, viagem):
    html = _html(logado, viagem)

    assert "Nenhum gasto ainda." in html


def test_list_shows_the_expenses_with_their_total(logado, viagem, categoria):
    _despesa(viagem, categoria, descricao="Hotel")
    _despesa(
        viagem,
        categoria,
        descricao="Jantar",
        valor_original=Decimal("50.00"),
        valor_brl=Decimal("50.00"),
    )

    html = _html(logado, viagem)

    assert "Hotel" in html
    assert "Jantar" in html
    assert "Total: R$ 150,00" in html


def test_list_groups_the_expenses_by_category_with_a_total_each(logado, viagem, categoria):
    hospedagem = Categoria.objects.get_or_create(nome="Hospedagem")[0]
    _despesa(viagem, categoria, descricao="Passagem")
    _despesa(viagem, hospedagem, descricao="Hotel", valor_brl=Decimal("400.00"))
    _despesa(viagem, hospedagem, descricao="Pousada", valor_brl=Decimal("100.00"))

    html = _html(logado, viagem)

    assert "<h3>Hospedagem</h3>" in html
    assert "<h3>Teste de categoria</h3>" in html
    assert "R$ 500,00" in html
    assert "R$ 100,00" in html
    assert "Total: R$ 600,00" in html


def test_category_total_appears_next_to_the_category_name(logado, viagem, categoria):
    _despesa(viagem, categoria, descricao="Passagem", valor_brl=Decimal("250.00"))

    html = _html(logado, viagem)

    assert "<h3>Teste de categoria</h3>" in html
    assert '<span class="total-categoria">R$ 250,00</span>' in html


def test_categories_go_from_the_largest_total_to_the_smallest(logado, viagem, categoria):
    hospedagem = Categoria.objects.get_or_create(nome="Hospedagem")[0]
    _despesa(viagem, categoria, descricao="Passagem", valor_brl=Decimal("100.00"))
    _despesa(viagem, hospedagem, descricao="Hotel", valor_brl=Decimal("900.00"))

    html = _html(logado, viagem)

    assert html.index("<h3>Hospedagem</h3>") < html.index("<h3>Teste de categoria</h3>")


def test_each_category_keeps_only_its_own_expenses(logado, viagem, categoria):
    hospedagem = Categoria.objects.get_or_create(nome="Hospedagem")[0]
    _despesa(viagem, categoria, descricao="Passagem")
    _despesa(viagem, hospedagem, descricao="Hotel")

    html = _html(logado, viagem)

    secao_hospedagem = html[html.index("<h3>Hospedagem</h3>") : html.index("<h3>Teste")]
    assert "Hotel" in secao_hospedagem
    assert "Passagem" not in secao_hospedagem


def test_list_has_no_iof_and_no_planned_split(logado, viagem, categoria):
    _despesa(viagem, categoria, moeda="USD", cotacao=Decimal("5"), valor_brl=Decimal("500.00"))

    html = _html(logado, viagem)

    assert "IOF" not in html
    assert "Custos planejados" not in html
    assert "Despesas realizadas" not in html


def test_row_shows_original_amount_currency_rate_and_category(logado, viagem, categoria):
    _despesa(
        viagem,
        categoria,
        moeda="USD",
        valor_original=Decimal("1234.50"),
        cotacao=Decimal("5.12345678"),
        valor_brl=Decimal("6325.25"),
        forma_pagamento="cartao_credito",
        data=date(2027, 3, 12),
    )

    html = _html(logado, viagem)

    assert "1.234,50 USD" in html
    assert "cotação 5,1235" in html
    assert "Teste de categoria" in html
    assert "12/03/2027" in html
    assert "6.325,25" in html


def test_brl_row_does_not_show_a_rate(logado, viagem, categoria):
    _despesa(viagem, categoria)

    assert "cotação" not in _html(logado, viagem)


def test_rows_are_sorted_by_date_with_undated_ones_last(logado, viagem, categoria):
    _despesa(viagem, categoria, descricao="Sem data")
    _despesa(viagem, categoria, descricao="Depois", data=date(2027, 3, 20))
    _despesa(viagem, categoria, descricao="Antes", data=date(2027, 3, 1))

    html = _html(logado, viagem)

    assert html.index("Antes") < html.index("Depois") < html.index("Sem data")


def test_row_shows_the_linked_activity(logado, viagem, categoria):
    atividade = AtividadeRoteiro.objects.create(viagem=viagem, dia=1, atividade="Visita ao templo")
    _despesa(viagem, categoria, atividade=atividade)

    assert "Atividade: Visita ao templo" in _html(logado, viagem)


def test_only_the_expenses_of_this_trip_are_listed(logado, viagem, categoria):
    outra = Viagem.objects.create(nome="Outra", estado=EstadoViagem.STAND_BY)
    _despesa(outra, categoria, descricao="De outra viagem")

    assert "De outra viagem" not in _html(logado, viagem)


def test_rows_link_to_edit_and_delete(logado, viagem, categoria):
    despesa = _despesa(viagem, categoria)

    html = _html(logado, viagem)

    assert reverse("despesas:editar", args=[viagem.pk, despesa.pk]) in html
    assert reverse("despesas:excluir", args=[viagem.pk, despesa.pk]) in html


def test_list_of_unknown_trip_returns_404(logado):
    assert logado.get(reverse("despesas:lista", args=[999])).status_code == 404


def test_trip_page_links_to_the_expense_list(logado, viagem):
    html = logado.get(reverse("viagens:detalhe", args=[viagem.pk])).content.decode()

    assert reverse("despesas:lista", args=[viagem.pk]) in html


def test_deleting_an_expense_goes_back_to_the_list(logado, viagem, categoria):
    despesa = _despesa(viagem, categoria)

    response = logado.post(reverse("despesas:excluir", args=[viagem.pk, despesa.pk]))

    assert response.url == reverse("despesas:lista", args=[viagem.pk])
