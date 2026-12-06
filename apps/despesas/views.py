from django.contrib import messages
from django.db.models import F
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.planejamento.totais import total_gasto
from apps.viagens.cotacao import pediu_sugestao, sugerir_no_formulario
from apps.viagens.models import AtividadeRoteiro, Viagem
from servicos.despesas import EFETIVO, pode_efetivar

from .forms import DespesaForm
from .models import Despesa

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
    }
    return render(request, "despesas/lista.html", contexto)


def _atividade_inicial(viagem: Viagem, request: HttpRequest) -> AtividadeRoteiro | None:
    """RF-21: the activity the expense is being added from, when it belongs to this trip."""
    pk = request.GET.get("atividade")
    if not pk:
        return None
    return viagem.atividades.filter(pk=pk).first()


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
        form = DespesaForm(dados, instance=despesa, viagem=viagem, initial=inicial)
    if form.is_valid():
        form.save()
        messages.success(request, "Gasto salvo.")
        if voltar:
            return redirect("viagens:detalhe", pk=viagem.pk)
        return redirect("despesas:lista", viagem_pk=viagem.pk)
    return render(
        request,
        "despesas/formulario.html",
        {"form": form, "viagem": viagem, "titulo": titulo, "voltar": voltar},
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
        despesa.delete()
        messages.success(request, "Gasto excluído.")
        return redirect("despesas:lista", viagem_pk=viagem_pk)
    return render(request, "despesas/excluir.html", {"despesa": despesa, "viagem": despesa.viagem})
