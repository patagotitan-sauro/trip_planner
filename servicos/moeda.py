from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")
CASAS_COTACAO = Decimal("0.00000001")
MOEDA_CASA = "BRL"

# RN-36: the currencies offered first in the expense form, in this order.
MOEDAS_SUGERIDAS: tuple[tuple[str, str], ...] = (
    ("USD", "Dólar americano"),
    ("EUR", "Euro"),
    ("ARS", "Peso argentino"),
    ("ZAR", "Rand sul-africano"),
    ("BRL", "Real"),
    ("MXN", "Peso mexicano"),
    ("GBP", "Libra esterlina"),
    ("UYU", "Peso uruguaio"),
    ("CLP", "Peso chileno"),
    ("PEN", "Sol peruano"),
)


def moedas_para_escolha(em_uso: Iterable[str] = ()) -> list[tuple[str, str]]:
    """RN-36: the suggested currencies first, then any other currency already in use.

    Keeping the currencies in use in the list means an old expense never loses its currency
    when it is edited.
    """
    conhecidas = {codigo for codigo, _ in MOEDAS_SUGERIDAS}
    extras = sorted({codigo for codigo in em_uso if codigo and codigo not in conhecidas})
    return list(MOEDAS_SUGERIDAS) + [(codigo, codigo) for codigo in extras]


def rotulo_da_moeda(codigo: str) -> str:
    """The label of a currency in the form: "USD — Dólar americano"."""
    for codigo_conhecido, nome in MOEDAS_SUGERIDAS:
        if codigo_conhecido == codigo:
            return f"{codigo} — {nome}"
    return codigo


def converter_para_brl(valor: Decimal, cotacao: Decimal) -> Decimal:
    """RN-08: `cotacao` is BRL per unit of the foreign currency."""
    _exige_taxa_positiva(cotacao)
    return (valor * cotacao).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def cotacao_brl(unidades_por_real: Decimal) -> Decimal:
    """Converte unidades da moeda por 1 BRL (taxa antiga) em BRL por unidade (cotação)."""
    _exige_taxa_positiva(unidades_por_real)
    return (Decimal(1) / unidades_por_real).quantize(CASAS_COTACAO, rounding=ROUND_HALF_UP)


def valor_em_brl(valor: Decimal, unidades_por_real: Decimal) -> Decimal:
    _exige_taxa_positiva(unidades_por_real)
    return (valor / unidades_por_real).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _exige_taxa_positiva(taxa: Decimal) -> None:
    if taxa <= 0:
        raise ValueError("A taxa de câmbio precisa ser positiva.")
