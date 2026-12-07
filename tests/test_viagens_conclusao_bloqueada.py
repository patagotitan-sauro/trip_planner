from datetime import date
from decimal import Decimal

from django.urls import reverse

from apps.despesas.models import Categoria, CompraDeMoeda, Despesa, TipoCompra
from apps.viagens.models import EstadoViagem, Viagem


def _planejada_com_gasto_planejado():
    viagem = Viagem.objects.create(
        nome="Sul",
        estado=EstadoViagem.PLANEJAMENTO,
        data_inicio=date(2027, 3, 10),
        data_fim=date(2027, 3, 20),
    )
    Despesa.objects.create(
        viagem=viagem,
        categoria=Categoria.objects.get_or_create(nome="Hospedagem")[0],
        descricao="Hotel",
        valor_original=Decimal("300.00"),
        moeda="BRL",
        cotacao=Decimal(1),
        valor_brl=Decimal("300.00"),
        situacao="planejado",
    )
    return viagem


def _url(viagem):
    return reverse("viagens:mudar_estado", args=[viagem.pk, "concluida"])


def test_direct_post_cannot_complete_a_trip_with_planned_expenses(logado):
    viagem = _planejada_com_gasto_planejado()

    response = logado.post(_url(viagem))

    assert response.status_code == 302
    viagem.refresh_from_db()
    assert viagem.estado == EstadoViagem.PLANEJAMENTO


def test_asking_to_complete_with_planned_expenses_shows_the_reason_on_the_trip(logado):
    viagem = _planejada_com_gasto_planejado()

    response = logado.get(_url(viagem), follow=True)

    assert response.redirect_chain == [(reverse("viagens:detalhe", args=[viagem.pk]), 302)]
    assert "Efetive ou exclua os gastos planejados" in response.content.decode()


def test_trip_can_be_completed_once_it_has_no_planned_expenses(logado):
    viagem = _planejada_com_gasto_planejado()
    viagem.despesas.update(situacao="efetivo")

    response = logado.post(_url(viagem))

    assert response.status_code == 302
    viagem.refresh_from_db()
    assert viagem.estado == EstadoViagem.CONCLUIDA


def _viagem_sem_planejados_com_saldo():
    viagem = _planejada_com_gasto_planejado()
    viagem.despesas.update(situacao="efetivo")
    CompraDeMoeda.objects.create(
        viagem=viagem,
        tipo=TipoCompra.CARTAO_PRE_PAGO,
        moeda="USD",
        valor=Decimal("1000.00"),
        cotacao=Decimal("5.40"),
        valor_brl=Decimal("5400.00"),
    )
    return viagem


def test_screen_with_leftover_currency_lists_the_group_and_the_choices(logado):
    viagem = _viagem_sem_planejados_com_saldo()

    html = logado.get(_url(viagem)).content.decode()

    assert "gaste ou saque o saldo de moeda estrangeira" in html
    assert "Novo gasto" in html
    assert "Sacar o saldo" in html
    assert reverse("despesas:sacar", args=[viagem.pk, TipoCompra.CARTAO_PRE_PAGO, "USD"]) in html
    assert f"{reverse('despesas:criar', args=[viagem.pk])}?grupo_moeda=cartao_pre_pago|USD" in html


def test_direct_post_cannot_complete_a_trip_with_leftover_currency(logado):
    viagem = _viagem_sem_planejados_com_saldo()

    response = logado.post(_url(viagem))

    assert response.status_code == 302
    viagem.refresh_from_db()
    assert viagem.estado == EstadoViagem.PLANEJAMENTO


def test_trip_can_be_completed_after_the_currency_is_withdrawn(logado):
    viagem = _viagem_sem_planejados_com_saldo()
    logado.post(
        reverse("despesas:sacar", args=[viagem.pk, TipoCompra.CARTAO_PRE_PAGO, "USD"]),
        {"valor": "1000,00"},
    )

    response = logado.post(_url(viagem))

    assert response.status_code == 302
    viagem.refresh_from_db()
    assert viagem.estado == EstadoViagem.CONCLUIDA


def test_a_group_with_nothing_left_does_not_block_the_completion(logado):
    viagem = _viagem_sem_planejados_com_saldo()
    Despesa.objects.create(
        viagem=viagem,
        categoria=Categoria.objects.get_or_create(nome="Hospedagem")[0],
        descricao="Jantar",
        valor_original=Decimal("1000.00"),
        moeda="USD",
        cotacao=Decimal("5.40"),
        valor_brl=Decimal("5400.00"),
        forma_pagamento="cartao_pre_pago",
    )

    response = logado.post(_url(viagem))

    assert response.status_code == 302
    viagem.refresh_from_db()
    assert viagem.estado == EstadoViagem.CONCLUIDA
