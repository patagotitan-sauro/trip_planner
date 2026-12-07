from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol

from servicos.despesas import EFETIVO, PLANEJADO, ComValorEmBrl, total_em_brl


class ComSituacao(ComValorEmBrl, Protocol):
    situacao: str


@dataclass(frozen=True)
class TotalPorCategoria:
    """RN-35: one expense category with the sum of its expenses in BRL."""

    categoria: str
    total: Decimal


@dataclass(frozen=True)
class CategoriaComSituacoes:
    """RN-45: one category of a trip, with the total of each situation and of the whole."""

    categoria: str
    total: Decimal
    efetivo: Decimal
    planejado: Decimal


def totais_por_categoria_e_situacao(
    itens: Iterable[tuple[str, str, Decimal]],
) -> list[CategoriaComSituacoes]:
    """RN-45: the trip expenses grouped by category and split by situation.

    The categories come from the largest total to the smallest, and the total of a category is
    always computed from its expenses, never typed by hand. A category with only planned
    expenses shows zero as its effective total, and the other way round.
    """
    por_categoria: dict[str, dict[str, Decimal]] = {}
    for categoria, situacao, valor_brl in itens:
        totais = por_categoria.setdefault(categoria, {EFETIVO: Decimal(0), PLANEJADO: Decimal(0)})
        totais[situacao] = totais.get(situacao, Decimal(0)) + valor_brl
    grupos = [
        CategoriaComSituacoes(
            categoria=categoria,
            total=totais.get(EFETIVO, Decimal(0)) + totais.get(PLANEJADO, Decimal(0)),
            efetivo=totais.get(EFETIVO, Decimal(0)),
            planejado=totais.get(PLANEJADO, Decimal(0)),
        )
        for categoria, totais in por_categoria.items()
    ]
    return sorted(grupos, key=lambda grupo: (-grupo.total, grupo.categoria))


def total_da_viagem(despesas: Sequence[ComValorEmBrl]) -> Decimal:
    """Sum of the expenses in BRL."""
    return total_em_brl(despesas)


def totais_por_categoria(itens: Iterable[tuple[str, Decimal]]) -> list[TotalPorCategoria]:
    """RN-35: sums the BRL values of each category, from the largest total to the smallest.

    The total of a category is always computed from its expenses, never typed by hand.
    """
    por_categoria: dict[str, Decimal] = {}
    for categoria, valor_brl in itens:
        por_categoria[categoria] = por_categoria.get(categoria, Decimal(0)) + valor_brl
    return [
        TotalPorCategoria(categoria=categoria, total=total)
        for categoria, total in sorted(por_categoria.items(), key=lambda item: (-item[1], item[0]))
    ]


def total_por_situacao(despesas: Iterable[ComSituacao]) -> dict[str, Decimal]:
    """RN-26: effective and planned totals in BRL, kept apart for the trip screen."""
    grupos: dict[str, list[ComSituacao]] = {EFETIVO: [], PLANEJADO: []}
    for despesa in despesas:
        grupos[despesa.situacao].append(despesa)
    return {situacao: total_em_brl(itens) for situacao, itens in grupos.items()}


def totais_por_ano(itens: Iterable[tuple[date, Decimal]]) -> dict[int, Decimal]:
    """RN-23: sums per year of the trip's end date (`data` is that end date), newest year first."""
    por_ano: dict[int, Decimal] = {}
    for data_fim, total in itens:
        por_ano[data_fim.year] = por_ano.get(data_fim.year, Decimal(0)) + total
    return dict(sorted(por_ano.items(), reverse=True))
