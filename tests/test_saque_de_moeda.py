import re
from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.despesas.compras import contas_da_viagem
from apps.despesas.models import CompraDeMoeda, SaqueDeMoeda, TipoCompra
from apps.planejamento.totais import total_gasto
from apps.viagens.models import EstadoViagem, Viagem


@pytest.fixture
def viagem(db):
    return Viagem.objects.create(
        nome="Argentina",
        estado=EstadoViagem.PLANEJAMENTO,
        data_inicio=date(2027, 3, 10),
        data_fim=date(2027, 3, 20),
    )


def _compra(viagem, valor="1000,00", tipo=TipoCompra.CARTAO_PRE_PAGO, moeda="USD", cotacao="5.40"):
    unidades = Decimal(valor.replace(",", "."))
    taxa = Decimal(cotacao.replace(",", "."))
    return CompraDeMoeda.objects.create(
        viagem=viagem,
        tipo=tipo,
        moeda=moeda,
        valor=unidades,
        cotacao=taxa,
        valor_brl=(unidades * taxa).quantize(Decimal("0.01")),
    )


def _url_saque(viagem, tipo=TipoCompra.CARTAO_PRE_PAGO, moeda="USD"):
    return reverse("despesas:sacar", args=[viagem.pk, tipo, moeda])


def _dados_do_saque(valor="200,00", data=""):
    return {"valor": valor, "data": data}


def test_withdrawal_screen_shows_the_group_balance(logado, viagem):
    _compra(viagem, "1000,00")

    html = logado.get(_url_saque(viagem)).content.decode()

    assert "Saldo disponível em" in html
    assert "USD" in html


def test_withdrawal_above_the_balance_is_refused(logado, viagem):
    _compra(viagem, "1000,00")

    response = logado.post(_url_saque(viagem), _dados_do_saque("2000,00"))

    assert response.status_code == 200
    assert "passa do saldo" in response.content.decode()
    assert not SaqueDeMoeda.objects.exists()


@pytest.mark.parametrize("valor", ["0", "-1,00"])
def test_withdrawal_needs_a_positive_amount(logado, viagem, valor):
    _compra(viagem, "1000,00")

    response = logado.post(_url_saque(viagem), _dados_do_saque(valor))

    assert "precisa ser positivo" in response.content.decode()
    assert not SaqueDeMoeda.objects.exists()


def test_withdrawal_takes_the_rate_from_the_group_average(logado, viagem):
    """RN-44: the withdrawal uses the same allocation as an expense, the group average."""
    _compra(viagem, "1000,00", cotacao="5,40")

    response = logado.post(_url_saque(viagem), _dados_do_saque("194,56"), follow=True)

    saque = SaqueDeMoeda.objects.get()
    assert response.status_code == 200
    assert saque.viagem == viagem
    assert saque.tipo == TipoCompra.CARTAO_PRE_PAGO
    assert saque.moeda == "USD"
    assert saque.valor == Decimal("194.56")
    assert saque.cotacao == Decimal("5.40000000")
    assert saque.valor_brl == Decimal("1050.62")


def test_withdrawal_form_does_not_ask_for_the_rate(logado, viagem):
    """RN-44: the rate comes from the group, so the form never asks for it."""
    _compra(viagem, "1000,00")

    html = logado.get(_url_saque(viagem)).content.decode()

    assert "Valor sacado" in html
    assert "Data" in html
    assert 'name="cotacao"' not in html


def test_withdrawal_reduces_the_group_balance(logado, viagem):
    _compra(viagem, "1000,00")

    logado.post(_url_saque(viagem), _dados_do_saque("1000,00"))

    conta = contas_da_viagem(viagem)[0]
    assert conta.sacado == Decimal("1000.00")
    assert conta.saldo == Decimal(0)


def test_withdrawal_does_not_count_as_a_trip_expense(logado, viagem):
    _compra(viagem, "1000,00")

    logado.post(_url_saque(viagem), _dados_do_saque("1000,00"), follow=True)

    assert viagem.despesas.count() == 0
    assert total_gasto(viagem) == Decimal(0)


def test_statement_marks_the_withdrawal_and_offers_to_delete_it(logado, viagem):
    _compra(viagem, "1000,00")
    logado.post(_url_saque(viagem), _dados_do_saque("194,56"), follow=True)
    saque = SaqueDeMoeda.objects.get()

    html = logado.get(reverse("despesas:extrato", args=[viagem.pk])).content.decode()

    assert "<mark>Saque</mark>" in html
    assert reverse("despesas:excluir_saque", args=[viagem.pk, saque.pk]) in html


def test_withdrawal_can_be_deleted_and_the_balance_comes_back(logado, viagem):
    _compra(viagem, "1000,00")
    logado.post(_url_saque(viagem), _dados_do_saque("194,56"))
    saque = SaqueDeMoeda.objects.get()

    response = logado.post(reverse("despesas:excluir_saque", args=[viagem.pk, saque.pk]))

    assert response.status_code == 302
    assert not SaqueDeMoeda.objects.exists()
    assert contas_da_viagem(viagem)[0].saldo == Decimal("1000.00")


def test_an_unknown_group_is_refused(logado, viagem):
    response = logado.get(
        reverse("despesas:sacar", args=[viagem.pk, "cartao_credito", "USD"]), follow=True
    )

    assert "Grupo de moeda estrangeira inválido" in response.content.decode()


def _campo_oculto(html, nome):
    padrao = r'<label[^>]*hidden[^>]*>\s*[^<]*<[^>]*name="' + nome + '"'
    return re.search(padrao, html) is not None


def test_completion_sends_the_group_to_the_new_expense_screen(logado, viagem):
    _compra(viagem, "1000,00")

    html = logado.get(
        reverse("despesas:criar", args=[viagem.pk]), {"grupo_moeda": "cartao_pre_pago|USD"}
    ).content.decode()

    assert 'value="USD" selected' in html
    assert 'value="cartao_pre_pago" selected' in html
    assert 'value="cartao_pre_pago|USD" selected' in html
    assert not _campo_oculto(html, "grupo_de_moeda")
    assert _campo_oculto(html, "cotacao")


def test_a_normal_new_expense_does_not_show_the_group_field(logado, viagem):
    html = logado.get(reverse("despesas:criar", args=[viagem.pk])).content.decode()

    assert _campo_oculto(html, "grupo_de_moeda")
    assert _campo_oculto(html, "cotacao")


def test_a_group_of_another_trip_is_not_preselected(logado, viagem):
    html = logado.get(
        reverse("despesas:criar", args=[viagem.pk]), {"grupo_moeda": "cartao_pre_pago|USD"}
    ).content.decode()

    assert 'value="cartao_pre_pago|USD" selected' not in html
    assert 'value="BRL" selected' in html
