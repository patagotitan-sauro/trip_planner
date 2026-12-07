"""Queries that feed the pure grouping rules in `servicos/despesas.py`.

The balance of a group of type and currency is never stored: it is the sum of its purchases
minus the expenses paid with them (RN-33, RN-34), so it always follows the expenses.
"""

from datetime import date
from decimal import Decimal

from django.db.models import F

from apps.viagens.models import Viagem
from servicos import despesas as regras

from .models import CompraDeMoeda, Despesa, FormaPagamento, SaqueDeMoeda, TipoCompra

# The rule module owns the pure types; the names keep the reading of the queries below short.
PLANEJADO = regras.PLANEJADO
ContaCorrente = regras.ContaCorrente
Movimento = regras.Movimento
consolidar_compras = regras.consolidar_compras
formatar_valor = regras.formatar_valor

# RN-33: the payment methods that spend foreign currency, and the purchase type they draw from.
FORMA_DA_COMPRA = {
    TipoCompra.CARTAO_PRE_PAGO: FormaPagamento.CARTAO_PRE_PAGO,
    TipoCompra.DINHEIRO: FormaPagamento.DINHEIRO,
}
TIPO_DA_FORMA = {forma: tipo for tipo, forma in FORMA_DA_COMPRA.items()}
FORMAS_DE_COMPRA = list(TIPO_DA_FORMA)


def movimentos_da_viagem(viagem: Viagem) -> list[Movimento]:
    """RN-34: the purchases (credits) and the debits of a trip.

    The debits are the expenses paid with the currency and the withdrawals of what was left
    (RN-43). An expense draws from the group of its currency and of the payment method it
    uses (prepaid card or cash), so the group is identified without a link to one purchase.
    """
    compras = viagem.compras_de_moeda.order_by(F("data").asc(nulls_last=True), "pk")
    movimentos = [
        Movimento(
            tipo=compra.tipo,
            rotulo=compra.get_tipo_display(),
            moeda=compra.moeda,
            data=compra.data,
            descricao=f"Compra de {formatar_valor(compra.valor)} {compra.moeda}",
            valor=compra.valor,
            compra=True,
            ordem=compra.pk,
        )
        for compra in compras
    ]
    despesas = viagem.despesas.filter(forma_pagamento__in=FORMAS_DE_COMPRA).order_by(
        F("data").asc(nulls_last=True), "pk"
    )
    movimentos.extend(
        Movimento(
            tipo=_tipo_da_forma(despesa.forma_pagamento),
            rotulo=_rotulo_da_forma(despesa.forma_pagamento),
            moeda=despesa.moeda,
            data=despesa.data,
            descricao=despesa.descricao,
            valor=despesa.valor_original,
            compra=False,
            planejado=despesa.situacao == PLANEJADO,
            ordem=despesa.pk,
        )
        for despesa in despesas
    )
    saques = viagem.saques_de_moeda.order_by(F("data").asc(nulls_last=True), "pk")
    movimentos.extend(
        Movimento(
            tipo=saque.tipo,
            rotulo=saque.get_tipo_display(),
            moeda=saque.moeda,
            data=saque.data,
            descricao=f"Saque de {formatar_valor(saque.valor)} {saque.moeda}",
            valor=saque.valor,
            compra=False,
            saque_id=saque.pk,
            ordem=saque.pk,
        )
        for saque in saques
    )
    return movimentos


def contas_da_viagem(viagem: Viagem) -> list[ContaCorrente]:
    """RN-34: the purchases of a trip consolidated by type and currency."""
    return consolidar_compras(movimentos_da_viagem(viagem))


def consumos_do_grupo(viagem: Viagem, chave: tuple[str, str]) -> list[object]:
    """RN-44: what consumed the group, from the oldest to the newest, with its units.

    Each item is the object itself (an expense or a withdrawal), so the allocation can be
    written back on it. The order is the one of the statement: by date, the undated last,
    and by id when the dates tie.
    """
    tipo, moeda = chave
    despesas = viagem.despesas.filter(moeda=moeda, forma_pagamento=FORMA_DA_COMPRA[tipo])
    itens: list[object] = list(despesas)
    itens.extend(viagem.saques_de_moeda.filter(tipo=tipo, moeda=moeda))
    return sorted(itens, key=lambda item: (item.data is None, item.data or date.min, item.pk))


def _unidades(item) -> Decimal:
    """The foreign-currency amount an item consumed: an expense or a withdrawal."""
    return item.valor_original if isinstance(item, Despesa) else item.valor


def media_do_grupo(viagem: Viagem, chave: tuple[str, str]) -> Decimal | None:
    """RN-44: the weighted average BRL per unit of a group, from the purchases.

    It is the rate an expense or a withdrawal of the group uses (RN-39), so the rate always
    matches what was really paid for the currency. `None` when the group has no purchases,
    which happens with an old expense whose currency is no longer bought.
    """
    tipo, moeda = chave
    compras = viagem.compras_de_moeda.filter(tipo=tipo, moeda=moeda)
    comprado = sum((compra.valor for compra in compras), Decimal(0))
    valor_brl = sum((compra.valor_brl for compra in compras), Decimal(0))
    if comprado <= 0:
        return None
    return regras.media_do_grupo(comprado, valor_brl)


def realocar_grupo(viagem: Viagem, chave: tuple[str, str]) -> Decimal:
    """RN-44: writes the allocated BRL value on the group, from the group average.

    It runs whenever a purchase, an expense or a withdrawal of the group changes, so the
    stored value always follows the rule: the group's BRL value is split over what was
    consumed, by the average, and the rest stays with the balance. A group without purchases
    keeps whatever is stored, so an old expense never loses its value.
    """
    tipo, moeda = chave
    compras = viagem.compras_de_moeda.filter(tipo=tipo, moeda=moeda)
    comprado = sum((compra.valor for compra in compras), Decimal(0))
    valor_brl = sum((compra.valor_brl for compra in compras), Decimal(0))
    itens = consumos_do_grupo(viagem, chave)
    if comprado <= 0:
        # No average to use: the stored amounts stay as they are.
        return sum((item.valor_brl or Decimal(0) for item in itens), Decimal(0))
    linhas = regras.realocar_grupo(comprado, valor_brl, [(item, _unidades(item)) for item in itens])
    alterados: dict[tuple[str, int], Decimal] = {}
    for linha in linhas:
        item = linha.referencia
        if item.valor_brl != linha.valor_brl:
            item.valor_brl = linha.valor_brl
            alterados[(item._meta.model_name, item.pk)] = linha.valor_brl
    modelos = {"despesa": Despesa, "saquedemoeda": SaqueDeMoeda, "comprademoeda": CompraDeMoeda}
    for (modelo, pk), valor in alterados.items():
        alvo = modelos[modelo].objects.get(pk=pk)
        alvo.valor_brl = valor
        alvo.save(update_fields=["valor_brl"])
    return valor_brl - sum((linha.valor_brl for linha in linhas), Decimal(0))


def realocar_grupos_da_viagem(viagem: Viagem) -> None:
    """RN-44: realigns every group of a trip; used after a group disappears (RN-39)."""
    for conta in contas_da_viagem(viagem):
        realocar_grupo(viagem, (conta.tipo, conta.moeda))


def resumo_do_grupo(viagem: Viagem, conta: ContaCorrente) -> dict[str, Decimal | None]:
    """RN-44: the BRL closing of a group: bought, spent, withdrawn and left.

    The four numbers are read from the allocated amounts stored on each movement, and the
    three last ones always add up to the first: the group's money never disappears.
    """
    chave = (conta.tipo, conta.moeda)
    compras = viagem.compras_de_moeda.filter(tipo=conta.tipo, moeda=conta.moeda)
    comprado_brl = sum((compra.valor_brl for compra in compras), Decimal(0))
    gasto_brl = Decimal(0)
    sacado_brl = Decimal(0)
    for item in consumos_do_grupo(viagem, chave):
        if item.valor_brl is None:
            continue
        if isinstance(item, Despesa):
            gasto_brl += item.valor_brl
        else:
            sacado_brl += item.valor_brl
    return {
        "media": media_do_grupo(viagem, chave),
        "comprado_brl": comprado_brl,
        "gasto_brl": gasto_brl,
        "sacado_brl": sacado_brl,
        "sobra_brl": comprado_brl - gasto_brl - sacado_brl,
    }


def grupos_com_saldo(
    viagem: Viagem,
    *,
    moeda: str | None = None,
    incluir: tuple[str, str] | None = None,
) -> list[tuple[str, str]]:
    """RN-38: the (type, currency) groups of a trip that still have something to spend.

    Only the groups of `moeda` are offered, so the balance always matches the currency the
    user chose for the expense. A group with no balance left stays in the list when it is the
    group of the expense being edited, so changing that expense does not silently move it.
    """
    chaves = []
    for conta in contas_da_viagem(viagem):
        chave = (conta.tipo, conta.moeda)
        if moeda is not None and conta.moeda != moeda:
            continue
        if chave == incluir or conta.saldo > 0:
            chaves.append(chave)
    return chaves


def grupo_da_despesa(viagem: Viagem, moeda: str, forma_pagamento: str) -> tuple[str, str] | None:
    """The (type, currency) group an expense in foreign currency draws from, if it exists."""
    tipo = TIPO_DA_FORMA.get(forma_pagamento)
    if tipo is None:
        return None
    if not viagem.compras_de_moeda.filter(tipo=tipo, moeda=moeda).exists():
        return None
    return tipo, moeda


def saldo_do_grupo(
    viagem: Viagem,
    chave: tuple[str, str],
    *,
    excluir: Despesa | None = None,
) -> Decimal:
    """RN-33: what is left of a group, ignoring one expense (the one being edited).

    RN-43: the withdrawals of the group are debits too, so they reduce the balance.
    """
    tipo, moeda = chave
    compras = viagem.compras_de_moeda.filter(tipo=tipo, moeda=moeda)
    despesas = viagem.despesas.filter(moeda=moeda, forma_pagamento=FORMA_DA_COMPRA[tipo])
    if excluir is not None and excluir.pk:
        despesas = despesas.exclude(pk=excluir.pk)
    saques = viagem.saques_de_moeda.filter(tipo=tipo, moeda=moeda)
    return (
        sum((compra.valor for compra in compras), Decimal(0))
        - sum((despesa.valor_original for despesa in despesas), Decimal(0))
        - sum((saque.valor for saque in saques), Decimal(0))
    )


def rotulo_do_grupo(chave: tuple[str, str]) -> str:
    """The label used in the statement and in the expense form: "Cartão pré-pago · USD"."""
    tipo, moeda = chave
    return f"{_rotulo_da_forma(FORMA_DA_COMPRA[tipo])} · {moeda}"


def _tipo_da_forma(forma_pagamento: str) -> str:
    return TIPO_DA_FORMA[forma_pagamento]


def _rotulo_da_forma(forma_pagamento: str) -> str:
    return str(FormaPagamento(forma_pagamento).label)
