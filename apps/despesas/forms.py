from decimal import Decimal

from django import forms
from django.db import transaction
from django.db.models import Q

from apps.saldos.models import Saldo
from apps.viagens.forms import CamposInvalidosMixin
from apps.viagens.models import Viagem
from servicos.despesas import (
    PLANEJADO,
    calcular_despesa,
    moeda_estrangeira,
    validar_forma_de_pagamento,
)
from servicos.moeda import MOEDA_CASA
from servicos.saldos import cabe_na_reserva, calcular_despesa_com_saldo, registrar_uso

from .models import Despesa, MovimentoSaldo, SituacaoDespesa, moeda_iso


class MoedaField(forms.CharField):
    """ISO 4217 code, typed in any case."""

    def to_python(self, value):
        valor = super().to_python(value)
        return valor.strip().upper() if valor else valor


def campo_decimal(rotulo: str, *, minimo: Decimal, mensagem: str, **extra) -> forms.DecimalField:
    return forms.DecimalField(
        label=rotulo,
        min_value=minimo,
        localize=True,
        widget=forms.TextInput(attrs={"inputmode": "decimal"}),
        error_messages={"min_value": mensagem},
        **extra,
    )


class DespesaForm(CamposInvalidosMixin, forms.ModelForm):
    moeda = MoedaField(
        label="Moeda (código ISO, por exemplo USD)",
        min_length=3,
        max_length=3,
        validators=[moeda_iso],
        initial=MOEDA_CASA,
    )
    valor_original = campo_decimal(
        "Valor na moeda original",
        minimo=Decimal(0),
        mensagem="O valor não pode ser negativo.",
        max_digits=14,
        decimal_places=2,
    )
    cotacao = campo_decimal(
        "Cotação (R$ por unidade da moeda; só para moeda estrangeira)",
        minimo=Decimal("0.00000001"),
        mensagem="A cotação precisa ser positiva.",
        required=False,
        max_digits=18,
        decimal_places=8,
    )
    # RN-16: only offered when the trip has a balance to pay with.
    saldo = forms.ModelChoiceField(
        label="Pagar com saldo",
        queryset=Saldo.objects.none(),
        required=False,
        empty_label="Não, usar outra forma de pagamento",
        help_text="Pago com saldo, o custo é o custo médio do saldo.",
    )

    class Meta:
        model = Despesa
        fields = [
            "descricao",
            "categoria",
            "atividade",
            "data",
            "situacao",
            "moeda",
            "valor_original",
            "cotacao",
            "forma_pagamento",
        ]
        labels = {
            "descricao": "Descrição",
            "categoria": "Categoria",
            "atividade": "Atividade do roteiro (opcional)",
            "data": "Data (opcional)",
            "forma_pagamento": "Forma de pagamento",
            "situacao": "Situação",
        }
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, viagem: Viagem, **kwargs):
        super().__init__(*args, **kwargs)
        self.viagem = viagem
        self.instance.viagem = viagem
        # RN-26: without a choice, an expense is effective (already paid).
        self.fields["situacao"].required = False
        self.fields["situacao"].initial = SituacaoDespesa.EFETIVO
        self.fields["atividade"].queryset = viagem.atividades.all()
        self.fields["atividade"].required = False
        self._configurar_saldo(viagem)
        self._resultado = None

    def _configurar_saldo(self, viagem: Viagem) -> None:
        abertos = Q(encerrado=False, valor_restante__gt=0) | Q(pk=self.instance.saldo_id)
        saldos = viagem.saldos.filter(abertos)
        if not saldos:
            del self.fields["saldo"]
            return
        campo = self.fields["saldo"]
        campo.queryset = saldos
        campo.label_from_instance = lambda s: f"{s} (restam {s.valor_restante:.2f} {s.moeda})"
        if self.instance.pk and self.instance.saldo_id:
            campo.initial = self.instance.saldo_id

    def _situacao(self) -> str:
        return self.cleaned_data.get("situacao") or SituacaoDespesa.EFETIVO

    def _reservado_pelos_outros(self, saldo: Saldo) -> Decimal:
        """RN-28: what other planned expenses reserve, in the balance's own currency."""
        outros = saldo.despesas.filter(situacao=PLANEJADO)
        if self.instance.pk:
            outros = outros.exclude(pk=self.instance.pk)
        return sum((d.valor_original for d in outros), Decimal(0))

    def _calcular_com_saldo(self, saldo: Saldo, moeda: str, valor: Decimal):
        situacao = self._situacao()
        if saldo.encerrado:
            self.add_error("saldo", "Esse saldo já foi encerrado.")
        elif saldo.moeda != moeda:
            self.add_error(
                "saldo", f"Esse saldo é em {saldo.moeda}; a despesa precisa ser na mesma moeda."
            )
        elif situacao == PLANEJADO and not cabe_na_reserva(
            saldo.estado, self._reservado_pelos_outros(saldo), valor
        ):
            self.add_error("saldo", "O saldo disponível não cobre esse valor.")
        elif situacao != PLANEJADO and valor > saldo.valor_restante:
            self.add_error("saldo", "O saldo disponível não cobre esse valor.")
        else:
            try:
                return calcular_despesa_com_saldo(saldo.estado, valor)
            except ValueError as erro:
                self.add_error("valor_original", str(erro))
        return None

    def clean(self):
        dados = super().clean()
        moeda = dados.get("moeda")
        valor = dados.get("valor_original")
        if not (moeda and valor is not None):
            return dados
        forma = dados.get("forma_pagamento", "")
        cotacao = dados.get("cotacao")
        saldo = dados.get("saldo")
        if saldo:
            # The balance decides the payment method (RN-14).
            forma = dados["forma_pagamento"] = saldo.tipo

        if not saldo and moeda_estrangeira(moeda) and cotacao is None:
            if "cotacao" not in self.errors:
                self.add_error("cotacao", "Informe a cotação da moeda estrangeira.")
        mensagem = validar_forma_de_pagamento(moeda, forma, com_saldo=bool(saldo))
        if mensagem:
            self.add_error("forma_pagamento", mensagem)
        if self.errors:
            return dados

        if saldo:
            self._resultado = self._calcular_com_saldo(saldo, moeda, valor)
        else:
            self._resultado = calcular_despesa(valor, moeda, cotacao)
        return dados

    def save(self, commit=True):
        resultado = self._resultado
        saldo = self.cleaned_data.get("saldo")
        self.instance.cotacao = resultado.cotacao
        self.instance.valor_brl = resultado.valor_brl
        self.instance.saldo = saldo
        self.instance.movimento_saldo = MovimentoSaldo.USO if saldo else ""
        with transaction.atomic():
            # RN-28: a planned expense only reserves; the balance drops when it is made effective.
            if saldo and self._situacao() == SituacaoDespesa.EFETIVO:
                novo, _ = registrar_uso(saldo.estado, self.cleaned_data["valor_original"])
                saldo.valor_restante, saldo.custo_restante = (
                    novo.valor_restante,
                    novo.custo_restante,
                )
                saldo.save(update_fields=["valor_restante", "custo_restante"])
            return super().save(commit=commit)
