from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.despesas.models import Categoria, Despesa
from apps.viagens.models import EstadoViagem, Viagem


@pytest.fixture
def viagem(db):
    return Viagem.objects.create(
        nome="Sul",
        estado=EstadoViagem.PLANEJAMENTO,
        data_inicio=date(2027, 3, 10),
        data_fim=date(2027, 3, 20),
    )


def _gasto(viagem, situacao):
    return Despesa.objects.create(
        viagem=viagem,
        categoria=Categoria.objects.create(nome=f"Cat {situacao}"),
        descricao="Hotel",
        valor_original=Decimal("300.00"),
        moeda="BRL",
        cotacao=Decimal(1),
        valor_brl=Decimal("300.00"),
        situacao=situacao,
    )


def _url(viagem, despesa):
    return reverse("despesas:efetivar", args=[viagem.pk, despesa.pk])


def test_list_offers_effective_action_only_for_planned_expenses(logado, viagem):
    planejado = _gasto(viagem, "planejado")
    efetivo = _gasto(viagem, "efetivo")

    html = logado.get(reverse("despesas:lista", args=[viagem.pk])).content.decode()

    assert _url(viagem, planejado) in html
    assert _url(viagem, efetivo) not in html


def test_efetivar_turns_a_planned_expense_effective(logado, viagem):
    despesa = _gasto(viagem, "planejado")

    response = logado.post(_url(viagem, despesa))

    assert response.status_code == 302
    despesa.refresh_from_db()
    assert despesa.situacao == "efetivo"


def test_efetivar_an_effective_expense_changes_nothing(logado, viagem):
    despesa = _gasto(viagem, "efetivo")

    logado.post(_url(viagem, despesa))

    despesa.refresh_from_db()
    assert despesa.situacao == "efetivo"


def test_efetivar_needs_post(logado, viagem):
    despesa = _gasto(viagem, "planejado")

    assert logado.get(_url(viagem, despesa)).status_code == 405
