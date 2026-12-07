from django.contrib import messages
from django.db.models import F
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.planejamento.totais import total_gasto
from apps.viagens.cotacao import pediu_sugestao, sugerir_no_formulario
from apps.viagens.models import AtividadeRoteiro, Viagem
from servicos.despesas import EFETIVO, pode_efetivar
from servicos.planejamento import totais_por_categoria

from .compras import (
    contas_da_viagem,
    grupo_da_despesa,
    grupos_com_saldo,
    realocar_grupo,
    realocar_grupos_da_viagem,
    resumo_do_grupo,
    saldo_do_grupo,
)
from .forms import CompraDeMoedaForm, DespesaForm, SaqueDeMoedaForm, _chave_do_texto
from .models import CompraDeMoeda, Despesa, SaqueDeMoeda, TipoCompra

# RF-21: a fixed token instead of a free URL, so the return target cannot be tampered with.
VOLTAR_PARA_A_VIAGEM = "viagem"


def lista(request: HttpRequest, viagem_pk: int) -> HttpResponse:
    viagem = get_object_or_404(Viagem, pk=viagem_pk)
    despesas = list(
        viagem.despesas.select_related("categoria", "atividade").order_by(
            F("data").asc(nulls_last=True), "id"
        )
    )
    contexto = {
        "viagem": viagem,
        "despesas": despesas,
        "total": total_gasto(viagem),
        "categorias": _por_categoria(despesas),
    }
    return render(request, "despesas/lista.html", contexto)


def _por_categoria(despesas: list[Despesa]) -> list[dict]:
    """RN-35: the expenses of the trip grouped by category, with the total of each one."""
    por_categoria: dict[str, list[Despesa]] = {}
    for despesa in despesas:
        por_categoria.setdefault(despesa.categoria.nome, []).append(despesa)
    return [
        {
            "categoria": total.categoria,
            "total": total.total,
            "despesas": por_categoria[total.categoria],
        }
        for total in totais_por_categoria(
            (despesa.categoria.nome, despesa.valor_brl) for despesa in despesas
        )
    ]


def _atividade_inicial(viagem: Viagem, request: HttpRequest) -> AtividadeRoteiro | None:
    """RF-21: the activity the expense is being added from, when it belongs to this trip."""
    pk = request.GET.get("atividade")
    if not pk:
        return None
    return viagem.atividades.filter(pk=pk).first()


def _grupo_inicial(viagem: Viagem, request: HttpRequest) -> tuple[str, str] | None:
    """RN-43: the balance the completion screen sent the user to spend."""
    chave = _chave_do_texto(request.GET.get("grupo_moeda"))
    if chave is None or chave not in grupos_com_saldo(viagem, incluir=chave):
        return None
    return chave


def _destino_de_volta(request: HttpRequest) -> str | None:
    voltar = request.POST.get("voltar") or request.GET.get("voltar")
    return voltar if voltar == VOLTAR_PARA_A_VIAGEM else None


def _formulario(
    request: HttpRequest,
    viagem: Viagem,
    despesa: Despesa | None,
    titulo: str,
    *,
    atividade: AtividadeRoteiro | None = None,
) -> HttpResponse:
    voltar = _destino_de_volta(request)
    if pediu_sugestao(request):
        form = DespesaForm(
            None, instance=despesa, viagem=viagem, initial=sugerir_no_formulario(request)
        )
    else:
        dados = request.POST if request.method == "POST" else None
        inicial = {"atividade": atividade.pk} if atividade else None
        inicio = _grupo_inicial(viagem, request)
        form = DespesaForm(
            dados, instance=despesa, viagem=viagem, initial=inicial, grupo_inicial=inicio
        )
    if form.is_valid():
        despesa = form.save()
        # RN-44: the group is re-allocated from the average, so the value of the expense and
        # of the balance always follows the purchases.
        chave = grupo_da_despesa(viagem, despesa.moeda, despesa.forma_pagamento)
        if chave is not None:
            realocar_grupo(viagem, chave)
        messages.success(request, "Gasto salvo.")
        if voltar:
            return redirect("viagens:detalhe", pk=viagem.pk)
        return redirect("despesas:lista", viagem_pk=viagem.pk)
    return render(
        request,
        "despesas/formulario.html",
        {
            "form": form,
            "viagem": viagem,
            "titulo": titulo,
            "voltar": voltar,
            "visiveis": form.campos_visiveis(),
        },
    )


def criar(request: HttpRequest, viagem_pk: int) -> HttpResponse:
    viagem = get_object_or_404(Viagem, pk=viagem_pk)
    return _formulario(
        request, viagem, None, "Novo gasto", atividade=_atividade_inicial(viagem, request)
    )


def editar(request: HttpRequest, viagem_pk: int, pk: int) -> HttpResponse:
    despesa = get_object_or_404(
        Despesa.objects.select_related("viagem"), pk=pk, viagem_id=viagem_pk
    )
    return _formulario(request, despesa.viagem, despesa, "Editar gasto")


@require_POST
def efetivar(request: HttpRequest, viagem_pk: int, pk: int) -> HttpResponse:
    """RF-20: marks a planned expense as effective; the amount is corrected on the edit form."""
    despesa = get_object_or_404(Despesa, pk=pk, viagem_id=viagem_pk)
    if not pode_efetivar(despesa.situacao):
        messages.error(request, "Esse gasto já é efetivo.")
        return redirect("despesas:lista", viagem_pk=viagem_pk)
    despesa.situacao = EFETIVO
    despesa.save(update_fields=["situacao"])
    messages.success(request, "Gasto efetivado.")
    return redirect("despesas:lista", viagem_pk=viagem_pk)


def excluir(request: HttpRequest, viagem_pk: int, pk: int) -> HttpResponse:
    despesa = get_object_or_404(
        Despesa.objects.select_related("viagem"), pk=pk, viagem_id=viagem_pk
    )
    if request.method == "POST":
        chave = grupo_da_despesa(despesa.viagem, despesa.moeda, despesa.forma_pagamento)
        despesa.delete()
        # RN-44: the group has one less consumer, so the allocation is redone.
        if chave is not None:
            realocar_grupo(despesa.viagem, chave)
        messages.success(request, "Gasto excluído.")
        return redirect("despesas:lista", viagem_pk=viagem_pk)
    return render(request, "despesas/excluir.html", {"despesa": despesa, "viagem": despesa.viagem})


def _formulario_de_compra(
    request: HttpRequest,
    viagem: Viagem,
    compra: CompraDeMoeda | None,
    titulo: str,
) -> HttpResponse:
    if pediu_sugestao(request):
        form = CompraDeMoedaForm(
            None, instance=compra, viagem=viagem, initial=sugerir_no_formulario(request)
        )
    else:
        dados = request.POST if request.method == "POST" else None
        form = CompraDeMoedaForm(dados, instance=compra, viagem=viagem)
    if form.is_valid():
        compra = form.save()
        # RN-44: a new purchase changes the average, so the whole group is re-allocated.
        realocar_grupo(viagem, (compra.tipo, compra.moeda))
        messages.success(request, "Compra de moeda salva.")
        return redirect("viagens:detalhe", pk=viagem.pk)
    return render(
        request,
        "despesas/compra_formulario.html",
        {"form": form, "viagem": viagem, "titulo": titulo},
    )


def criar_compra(request: HttpRequest, viagem_pk: int) -> HttpResponse:
    viagem = get_object_or_404(Viagem, pk=viagem_pk)
    return _formulario_de_compra(request, viagem, None, "Nova compra de moeda")


def editar_compra(request: HttpRequest, viagem_pk: int, pk: int) -> HttpResponse:
    compra = get_object_or_404(
        CompraDeMoeda.objects.select_related("viagem"), pk=pk, viagem_id=viagem_pk
    )
    return _formulario_de_compra(request, compra.viagem, compra, "Editar compra de moeda")


def excluir_compra(request: HttpRequest, viagem_pk: int, pk: int) -> HttpResponse:
    compra = get_object_or_404(
        CompraDeMoeda.objects.select_related("viagem"), pk=pk, viagem_id=viagem_pk
    )
    chave = (compra.tipo, compra.moeda)
    saldo = saldo_do_grupo(compra.viagem, chave)
    if request.method == "POST":
        # RN-34: the purchase can go as long as the group still covers the expenses paid with it.
        if saldo - compra.valor < 0:
            messages.error(
                request,
                "Excluir esta compra deixaria o saldo de moeda estrangeira negativo. "
                "Exclua ou ajuste os gastos pagos com ela primeiro.",
            )
            return redirect("despesas:extrato", viagem_pk=viagem_pk)
        compra.delete()
        # RN-44: without the purchase the average changes; a group that disappeared falls back
        # to the average of the other groups of the trip (RN-39).
        realocar_grupo(compra.viagem, chave)
        realocar_grupos_da_viagem(compra.viagem)
        messages.success(request, "Compra de moeda excluída.")
        return redirect("despesas:extrato", viagem_pk=viagem_pk)
    contexto = {
        "compra": compra,
        "viagem": compra.viagem,
        "saldo": saldo,
        "saldo_apos": saldo - compra.valor,
    }
    return render(request, "despesas/compra_excluir.html", contexto)


def excluir_saque(request: HttpRequest, viagem_pk: int, pk: int) -> HttpResponse:
    """RN-43: removes a withdrawal, as long as it does not leave the group negative."""
    saque = get_object_or_404(SaqueDeMoeda, pk=pk, viagem_id=viagem_pk)
    chave = (saque.tipo, saque.moeda)
    saldo = saldo_do_grupo(saque.viagem, chave)
    if request.method == "POST":
        if saldo + saque.valor < 0:
            messages.error(
                request,
                "Excluir este saque deixaria o saldo de moeda estrangeira negativo. "
                "Ajuste os gastos pagos com ela primeiro.",
            )
            return redirect("despesas:extrato", viagem_pk=viagem_pk)
        saque.delete()
        # RN-44: the group has one less consumer, so the allocation is redone.
        realocar_grupo(saque.viagem, chave)
        messages.success(request, "Saque excluído.")
        return redirect("despesas:extrato", viagem_pk=viagem_pk)
    contexto = {
        "saque": saque,
        "viagem": saque.viagem,
        "saldo": saldo,
        "saldo_apos": saldo + saque.valor,
    }
    return render(request, "despesas/saque_excluir.html", contexto)


def montar_extrato(viagem: Viagem) -> list[dict]:
    """RN-34: each group of type and currency with its purchases and its statement.

    RN-44: each group also carries the BRL closing, so the screen can show how much of the
    money bought was spent, how much was withdrawn and how much is still in the group.
    """
    compras = viagem.compras_de_moeda.order_by(F("data").asc(nulls_last=True), "pk")
    por_grupo: dict[tuple[str, str], list[CompraDeMoeda]] = {}
    for compra in compras:
        por_grupo.setdefault((compra.tipo, compra.moeda), []).append(compra)
    return [
        {
            "conta": conta,
            "compras": por_grupo.get((conta.tipo, conta.moeda), []),
            "resumo": resumo_do_grupo(viagem, conta),
        }
        for conta in contas_da_viagem(viagem)
    ]


def extrato(request: HttpRequest, viagem_pk: int) -> HttpResponse:
    """RN-34: the account statement of the foreign currency, apart from the trip page."""
    viagem = get_object_or_404(Viagem, pk=viagem_pk)
    contexto = {"viagem": viagem, "grupos": montar_extrato(viagem)}
    return render(request, "despesas/extrato.html", contexto)


def _chave_do_grupo(tipo: str, moeda: str) -> tuple[str, str] | None:
    """The group asked for in the URL, or None when the type is not a purchase type."""
    if tipo not in TipoCompra.values:
        return None
    return tipo, moeda.upper()


def sacar(request: HttpRequest, viagem_pk: int, tipo: str, moeda: str) -> HttpResponse:
    """RN-43: withdraws what is left of a group, so the trip can be completed."""
    viagem = get_object_or_404(Viagem, pk=viagem_pk)
    chave = _chave_do_grupo(tipo, moeda)
    if chave is None:
        messages.error(request, "Grupo de moeda estrangeira inválido.")
        return redirect("viagens:detalhe", pk=viagem.pk)
    form = SaqueDeMoedaForm(
        request.POST if request.method == "POST" else None, viagem=viagem, chave=chave
    )
    if form.is_valid():
        saque = form.save()
        # RN-44: the withdrawal consumes units of the group, so the allocation is redone.
        realocar_grupo(viagem, (saque.tipo, saque.moeda))
        messages.success(request, "Saque registrado.")
        return redirect("viagens:detalhe", pk=viagem.pk)
    contexto = {"form": form, "viagem": viagem, "chave": chave, "saldo": form.saldo}
    return render(request, "despesas/saque_formulario.html", contexto)
