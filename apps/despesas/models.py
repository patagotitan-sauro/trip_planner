from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

from apps.viagens.models import AtividadeRoteiro, Viagem

moeda_iso = RegexValidator(r"^[A-Z]{3}$", "Use o código ISO 4217 de três letras.")


class FormaPagamento(models.TextChoices):
    CARTAO_CREDITO = "cartao_credito", "Cartão de crédito"
    CARTAO_DEBITO = "cartao_debito", "Cartão de débito"
    CARTAO_PRE_PAGO = "cartao_pre_pago", "Cartão pré-pago"
    DINHEIRO = "dinheiro", "Dinheiro"
    PIX = "pix", "Pix"


class SituacaoDespesa(models.TextChoices):
    EFETIVO = "efetivo", "Efetivo"
    PLANEJADO = "planejado", "Planejado"


class TipoCompra(models.TextChoices):
    CARTAO_PRE_PAGO = "cartao_pre_pago", "Cartão pré-pago"
    DINHEIRO = "dinheiro", "Dinheiro"


class Categoria(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["nome"]
        verbose_name_plural = "categorias"

    def __str__(self) -> str:
        return self.nome


class CompraDeMoeda(models.Model):
    """RN-32: buying foreign currency is a money transfer, not a trip cost.

    The purchase does not enter the trip total; the expenses paid with it do. What is left
    of a purchase is always computed from the linked expenses (RN-33), never stored.
    """

    viagem = models.ForeignKey(Viagem, on_delete=models.CASCADE, related_name="compras_de_moeda")
    tipo = models.CharField(max_length=20, choices=TipoCompra.choices)
    moeda = models.CharField(max_length=3, validators=[moeda_iso])
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    cotacao = models.DecimalField(max_digits=18, decimal_places=8)
    valor_brl = models.DecimalField(max_digits=14, decimal_places=2)
    data = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["data", "pk"]
        verbose_name = "compra de moeda"
        verbose_name_plural = "compras de moeda"
        constraints = [
            models.CheckConstraint(condition=Q(valor__gt=0), name="compra_valor_positivo"),
            models.CheckConstraint(condition=Q(cotacao__gt=0), name="compra_cotacao_positiva"),
        ]

    def __str__(self) -> str:
        return f"{self.valor} {self.moeda} ({self.get_tipo_display()})"

    @property
    def forma_pagamento(self) -> str:
        """RN-33: the payment method an expense paid with this currency uses."""
        if self.tipo == TipoCompra.CARTAO_PRE_PAGO:
            return FormaPagamento.CARTAO_PRE_PAGO
        return FormaPagamento.DINHEIRO


class SaqueDeMoeda(models.Model):
    """RN-43: withdrawing the leftover foreign currency is a money transfer, not a cost.

    Like the purchase, the withdrawal does not enter the trip total: it is the money going
    back. It is a debit in the group statement, so the group balance follows it. Its BRL
    amount is allocated from the group average (RN-44), never typed.
    """

    viagem = models.ForeignKey(Viagem, on_delete=models.CASCADE, related_name="saques_de_moeda")
    tipo = models.CharField(max_length=20, choices=TipoCompra.choices)
    moeda = models.CharField(max_length=3, validators=[moeda_iso])
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    cotacao = models.DecimalField(max_digits=18, decimal_places=8, null=True, blank=True)
    valor_brl = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    data = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["data", "pk"]
        verbose_name = "saque de moeda"
        verbose_name_plural = "saques de moeda"
        constraints = [
            models.CheckConstraint(condition=Q(valor__gt=0), name="saque_valor_positivo"),
        ]

    def __str__(self) -> str:
        return f"{self.valor} {self.moeda} ({self.get_tipo_display()})"

    @property
    def forma_pagamento(self) -> str:
        """RN-43: the group a withdrawal draws from uses the payment method of its type."""
        if self.tipo == TipoCompra.CARTAO_PRE_PAGO:
            return FormaPagamento.CARTAO_PRE_PAGO
        return FormaPagamento.DINHEIRO


class Despesa(models.Model):
    viagem = models.ForeignKey(Viagem, on_delete=models.CASCADE, related_name="despesas")
    atividade = models.ForeignKey(
        AtividadeRoteiro,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="despesas",
    )
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="despesas")
    descricao = models.CharField(max_length=100)
    data = models.DateField(null=True, blank=True)
    situacao = models.CharField(
        max_length=20, choices=SituacaoDespesa.choices, default=SituacaoDespesa.EFETIVO
    )
    valor_original = models.DecimalField(max_digits=14, decimal_places=2)
    moeda = models.CharField(max_length=3, validators=[moeda_iso])
    cotacao = models.DecimalField(max_digits=18, decimal_places=8, null=True, blank=True)
    valor_brl = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    forma_pagamento = models.CharField(max_length=20, choices=FormaPagamento.choices, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(valor_original__gte=0), name="despesa_valor_nao_negativo"
            ),
        ]

    def __str__(self) -> str:
        return self.descricao

    def clean(self) -> None:
        if self.atividade_id and self.atividade.viagem_id != self.viagem_id:
            raise ValidationError({"atividade": "A atividade precisa ser da mesma viagem."})
