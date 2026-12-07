from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Protocol

from servicos.moeda import CASAS_COTACAO, CENTAVO, MOEDA_CASA, converter_para_brl

EFETIVO = "efetivo"
PLANEJADO = "planejado"

CARTAO_CREDITO = "cartao_credito"
CARTAO_DEBITO = "cartao_debito"
CARTAO_PRE_PAGO = "cartao_pre_pago"
DINHEIRO = "dinheiro"
PIX = "pix"


@dataclass(frozen=True)
class ResultadoDaDespesa:
    cotacao: Decimal
    valor_brl: Decimal


@dataclass(frozen=True)
class ResultadoDaCompra:
    cotacao: Decimal
    valor_brl: Decimal


@dataclass(frozen=True)
class Movimento:
    """One line fed to the account statement: a purchase (credit) or a debit.

    A debit is either an expense paid with the currency or a withdrawal of what was left.
    """

    tipo: str
    rotulo: str
    moeda: str
    data: date | None
    descricao: str
    valor: Decimal
    compra: bool
    planejado: bool = False
    saque_id: int | None = None
    ordem: int = 0


@dataclass(frozen=True)
class LinhaDoExtrato:
    data: date | None
    descricao: str
    entrada: Decimal
    saida: Decimal
    saldo: Decimal
    planejado: bool
    saque_id: int | None = None


@dataclass(frozen=True)
class ContaCorrente:
    """RN-34: one purchase group (type and currency) with its running balance."""

    tipo: str
    rotulo: str
    moeda: str
    comprado: Decimal
    gasto: Decimal
    sacado: Decimal
    saldo: Decimal
    linhas: list[LinhaDoExtrato]


class ComValorEmBrl(Protocol):
    valor_brl: Decimal | None


def moeda_estrangeira(moeda: str) -> bool:
    return moeda != MOEDA_CASA


def calcular_compra(valor: Decimal, moeda: str, cotacao: Decimal) -> ResultadoDaCompra:
    """RN-32: buying foreign currency is a money transfer, not a cost.

    The BRL amount is frozen when the purchase is recorded, like an expense (RN-08).
    """
    if not moeda_estrangeira(moeda):
        raise ValueError("A compra precisa ser de moeda estrangeira.")
    if valor <= 0:
        raise ValueError("O valor da compra precisa ser positivo.")
    return ResultadoDaCompra(cotacao=cotacao, valor_brl=converter_para_brl(valor, cotacao))


def validar_saque(valor: Decimal, moeda: str, saldo: Decimal) -> str | None:
    """RN-43: a withdrawal only takes foreign currency and never more than the group holds."""
    if not moeda_estrangeira(moeda):
        return "O saque precisa ser de moeda estrangeira."
    if valor <= 0:
        return "O valor do saque precisa ser positivo."
    if valor > saldo:
        return f"O saque passa do saldo de moeda estrangeira (restam {formatar_valor(saldo)})."
    return None


def saldos_a_alocar(contas: Iterable[ContaCorrente]) -> list[ContaCorrente]:
    """RN-43: the groups that still hold foreign currency, so completion can ask about them."""
    return [conta for conta in contas if conta.saldo > 0]


def saldo_da_compra(valor: Decimal, usados: Iterable[Decimal]) -> Decimal:
    """RN-33: what is left of a purchase after the expenses paid with it.

    The balance is always computed, never stored, so it follows the linked expenses.
    """
    return valor - sum(usados, Decimal(0))


def validar_uso_do_saldo(valor: Decimal, saldo: Decimal) -> str | None:
    """RN-33: an expense paid with foreign currency cannot spend more than the group holds."""
    if valor > saldo:
        return f"O valor passa do saldo de moeda estrangeira (restam {formatar_valor(saldo)})."
    return None


# RN-44: the consumption of a group, from the oldest to the newest, that the cost is split on.
# The units come from the movements; the cents are distributed over this order.
@dataclass(frozen=True)
class LinhaDoRateio:
    """One movement that consumes units of a group, with the cents allocated to it."""

    referencia: object
    unidades: Decimal
    valor_brl: Decimal


def media_do_grupo(comprado: Decimal, valor_brl: Decimal) -> Decimal:
    """RN-44: the weighted average BRL per unit of a group, from its purchases.

    A group without units has no average; the money is missing, not zero.
    """
    if comprado <= 0:
        raise ValueError("O grupo não tem moeda estrangeira comprada para calcular a média.")
    return (valor_brl / comprado).quantize(CASAS_COTACAO, rounding=ROUND_HALF_UP)


def realocar_grupo(
    comprado: Decimal,
    valor_brl: Decimal,
    consumos: Iterable[tuple[object, Decimal]],
) -> list[LinhaDoRateio]:
    """RN-44: splits the BRL cost of the consumed units over the movements, by the average.

    Each movement pays its units at the group average; the sum is rounded to cents once, on
    the whole consumption, and the few cents of difference go to the oldest movements, one
    cent each. What the group still holds is not part of this split: it keeps the value of
    its units, which is the group's BRL value minus the consumption. The order of `consumos`
    is the order of the allocation, so the caller must pass the oldest movement first.
    """
    media = media_do_grupo(comprado, valor_brl)
    itens = list(consumos)
    consumo = sum((unidades for _, unidades in itens), Decimal(0))
    alvo = (consumo * media).quantize(CENTAVO, ROUND_HALF_UP)
    linhas = [
        LinhaDoRateio(referencia, unidades, (unidades * media).quantize(CENTAVO, ROUND_HALF_UP))
        for referencia, unidades in itens
    ]
    diferenca = alvo - sum((linha.valor_brl for linha in linhas), Decimal(0))
    if diferenca:
        passo = CENTAVO if diferenca > 0 else -CENTAVO
        for indice in range(abs(int(diferenca / CENTAVO))):
            posicao = indice % len(linhas)
            linhas[posicao] = LinhaDoRateio(
                linhas[posicao].referencia,
                linhas[posicao].unidades,
                linhas[posicao].valor_brl + passo,
            )
    return linhas


def rateio_do_grupo(
    comprado: Decimal,
    valor_brl: Decimal,
    consumos: Iterable[tuple[object, Decimal]],
) -> tuple[Decimal, Decimal]:
    """RN-44: the BRL cost of the consumed units and the BRL value of what is left.

    The two always add up to `valor_brl`, so the money of the group never disappears and
    never appears twice. What is left keeps the value of the units still in the group.
    """
    consumido, restante, _ = contas_do_rateio(comprado, valor_brl, consumos)
    return consumido, restante


def contas_do_rateio(
    comprado: Decimal,
    valor_brl: Decimal,
    consumos: Iterable[tuple[object, Decimal]],
) -> tuple[Decimal, Decimal, list[LinhaDoRateio]]:
    """RN-44: the same as `rateio_do_grupo`, returning also the line of each movement."""
    linhas = realocar_grupo(comprado, valor_brl, consumos)
    consumido = sum((linha.valor_brl for linha in linhas), Decimal(0))
    return consumido, valor_brl - consumido, linhas


def formatar_valor(valor: Decimal) -> str:
    """Formats an amount the Brazilian way (1.234,56), without Django."""
    inteiro, _, centavos = f"{valor:.2f}".partition(".")
    return f"{int(inteiro):,}".replace(",", ".") + "," + centavos


def extrato_da_conta_corrente(movimentos: Iterable[Movimento]) -> list[LinhaDoExtrato]:
    """RN-34: the running balance of one group, oldest first, purchases as entries.

    A movement without a date comes last, keeping the order it was given in.
    """
    ordenados = sorted(movimentos, key=lambda m: (m.data is None, m.data or date.min, m.ordem))
    saldo = Decimal(0)
    linhas = []
    for movimento in ordenados:
        entrada = movimento.valor if movimento.compra else Decimal(0)
        saida = Decimal(0) if movimento.compra else movimento.valor
        saldo += entrada - saida
        linhas.append(
            LinhaDoExtrato(
                data=movimento.data,
                descricao=movimento.descricao,
                entrada=entrada,
                saida=saida,
                saldo=saldo,
                planejado=movimento.planejado,
                saque_id=movimento.saque_id,
            )
        )
    return linhas


def consolidar_compras(movimentos: Iterable[Movimento]) -> list[ContaCorrente]:
    """RN-34: groups the purchases by type and currency, with bought, spent and left.

    Each group carries its own account statement, so the balance of a group is the sum of
    its purchases minus the expenses paid with them and minus what was withdrawn (RN-43).
    """
    grupos: dict[tuple[str, str], list[Movimento]] = {}
    for movimento in movimentos:
        grupos.setdefault((movimento.tipo, movimento.moeda), []).append(movimento)
    contas = []
    for (tipo, moeda), itens in sorted(grupos.items()):
        comprado = sum((m.valor for m in itens if m.compra), Decimal(0))
        gasto = sum((m.valor for m in itens if not m.compra and m.saque_id is None), Decimal(0))
        sacado = sum((m.valor for m in itens if m.saque_id is not None), Decimal(0))
        contas.append(
            ContaCorrente(
                tipo=tipo,
                rotulo=itens[0].rotulo,
                moeda=moeda,
                comprado=comprado,
                gasto=gasto,
                sacado=sacado,
                saldo=comprado - gasto - sacado,
                linhas=extrato_da_conta_corrente(itens),
            )
        )
    return contas


def calcular_despesa(valor: Decimal, moeda: str, cotacao: Decimal | None) -> ResultadoDaDespesa:
    """Converts to BRL, frozen when the expense is recorded (RN-08)."""
    if valor < 0:
        raise ValueError("O valor não pode ser negativo.")
    if moeda_estrangeira(moeda):
        if cotacao is None:
            raise ValueError("Informe a cotação da moeda estrangeira.")
        taxa_de_conversao = cotacao
    else:
        taxa_de_conversao = Decimal(1)
    return ResultadoDaDespesa(
        cotacao=taxa_de_conversao, valor_brl=converter_para_brl(valor, taxa_de_conversao)
    )


def validar_forma_de_pagamento(moeda: str, forma_pagamento: str) -> str | None:
    """RN-13: returns an error message, or None when the combination is allowed."""
    if not moeda_estrangeira(moeda):
        return None
    if not forma_pagamento:
        return "Informe a forma de pagamento para gastos em moeda estrangeira."
    if forma_pagamento in (CARTAO_DEBITO, PIX):
        return "Cartão de débito e Pix só valem em reais."
    if forma_pagamento != CARTAO_CREDITO:
        return "Gasto em moeda estrangeira só pode ser pago no cartão de crédito."
    return None


def pode_efetivar(situacao: str) -> bool:
    """RN-26: only a planned expense can be made effective."""
    return situacao == PLANEJADO


def total_em_brl(despesas: Iterable[ComValorEmBrl]) -> Decimal:
    """Sum of the converted amounts."""
    total = Decimal(0)
    for despesa in despesas:
        if despesa.valor_brl is None:
            raise ValueError("Despesa sem valor em BRL não pode entrar no total.")
        total += despesa.valor_brl
    return total
