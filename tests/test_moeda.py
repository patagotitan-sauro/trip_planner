from decimal import Decimal

import pytest

from servicos.moeda import (
    MOEDAS_SUGERIDAS,
    converter_para_brl,
    cotacao_brl,
    moedas_para_escolha,
    rotulo_da_moeda,
    valor_em_brl,
)


def test_converter_multiplies_by_the_brl_rate_per_unit() -> None:
    assert converter_para_brl(Decimal("100"), Decimal("5.12345678")) == Decimal("512.35")


def test_converter_rejects_a_non_positive_rate() -> None:
    with pytest.raises(ValueError, match="positiva"):
        converter_para_brl(Decimal("10"), Decimal("0"))


def test_cotacao_is_brl_per_unit_of_foreign_currency() -> None:
    assert cotacao_brl(Decimal("3.4")) == Decimal("0.29411765")


def test_value_in_brl_divides_by_rate() -> None:
    assert valor_em_brl(Decimal("340"), Decimal("3.4")) == Decimal("100.00")


def test_value_in_brl_rounds_half_up_to_cents() -> None:
    assert valor_em_brl(Decimal("0.125"), Decimal("1")) == Decimal("0.13")


def test_rate_must_be_positive() -> None:
    with pytest.raises(ValueError, match="positiva"):
        valor_em_brl(Decimal("10"), Decimal("0"))
    with pytest.raises(ValueError, match="positiva"):
        cotacao_brl(Decimal("-1"))


def test_suggested_currencies_start_with_the_owner_order() -> None:
    # The first seven come from the owner's order (RN-36); the southern neighbours were added
    # later, at the end, so the original order does not change.
    assert [codigo for codigo, _ in MOEDAS_SUGERIDAS] == [
        "USD",
        "EUR",
        "ARS",
        "ZAR",
        "BRL",
        "MXN",
        "GBP",
        "UYU",
        "CLP",
        "PEN",
    ]


def test_currency_choices_keep_the_suggested_order() -> None:
    escolhas = moedas_para_escolha()

    assert [codigo for codigo, _ in escolhas] == [codigo for codigo, _ in MOEDAS_SUGERIDAS]


def test_currency_choices_add_the_currencies_in_use_after_the_suggested_ones() -> None:
    escolhas = moedas_para_escolha(["JPY", "USD", "CHF"])

    assert [codigo for codigo, _ in escolhas] == [
        "USD",
        "EUR",
        "ARS",
        "ZAR",
        "BRL",
        "MXN",
        "GBP",
        "UYU",
        "CLP",
        "PEN",
        "CHF",
        "JPY",
    ]


def test_currency_choices_ignore_an_empty_code() -> None:
    assert [codigo for codigo, _ in moedas_para_escolha([""])] == [
        codigo for codigo, _ in MOEDAS_SUGERIDAS
    ]


def test_currency_label_names_the_suggested_currencies() -> None:
    assert rotulo_da_moeda("USD") == "USD — Dólar americano"
    assert rotulo_da_moeda("BRL") == "BRL — Real"


def test_currency_label_of_an_unknown_currency_is_the_code() -> None:
    assert rotulo_da_moeda("JPY") == "JPY"
