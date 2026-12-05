from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal
from typing import Protocol

from servicos.despesas import EFETIVO, PLANEJADO, ComValorEmBrl, total_em_brl


class ComSituacao(ComValorEmBrl, Protocol):
    situacao: str


def total_da_viagem(despesas: Sequence[ComValorEmBrl]) -> Decimal:
    """Sum of the expenses in BRL."""
    return total_em_brl(despesas)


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
