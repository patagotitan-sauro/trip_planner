from decimal import Decimal

from django import forms

from apps.viagens.forms import CamposInvalidosMixin
from apps.viagens.models import Viagem
from servicos import despesas as regras
from servicos.despesas import (
    calcular_compra,
    calcular_despesa,
    moeda_estrangeira,
    validar_forma_de_pagamento,
    validar_saque,
    validar_uso_do_saldo,
)
from servicos.moeda import MOEDA_CASA, MOEDAS_SUGERIDAS, moedas_para_escolha, rotulo_da_moeda

from .compras import (
    FORMA_DA_COMPRA,
    grupo_da_despesa,
    grupos_com_saldo,
    media_do_grupo,
    rotulo_do_grupo,
    saldo_do_grupo,
)
from .models import CompraDeMoeda, Despesa, FormaPagamento, SaqueDeMoeda, SituacaoDespesa

# RN-37: the payment methods that can spend the foreign-currency balance.
FORMAS_COM_SALDO = (FormaPagamento.CARTAO_PRE_PAGO, FormaPagamento.DINHEIRO)


# RN-32: the currencies a purchase can use, in the expense-form order, without BRL, because a
# purchase is always foreign currency. It is a module constant, so the list has no duplicates.
MOEDAS: tuple[str, ...] = tuple(codigo for codigo, _ in MOEDAS_SUGERIDAS if codigo != MOEDA_CASA)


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
    moeda = forms.ChoiceField(
        label="Moeda",
        # RN-34: an expense paid with the balance takes the currency from the group.
        required=False,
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
    grupo_de_moeda = forms.ChoiceField(
        label="Pago com moeda estrangeira (opcional)",
        required=False,
        help_text="Desconta o valor do saldo de moeda estrangeira da viagem.",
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
            "forma_pagamento",
            "cotacao",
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

    def __init__(
        self,
        *args,
        viagem: Viagem,
        grupo_inicial: tuple[str, str] | None = None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.viagem = viagem
        self.instance.viagem = viagem
        self.fields["situacao"].required = False
        self.fields["situacao"].initial = SituacaoDespesa.EFETIVO
        self.fields["atividade"].queryset = viagem.atividades.all()
        self.fields["atividade"].required = False
        self._grupo_inicial = grupo_inicial
        # RN-36: the currency is a closed list, with the suggested ones first and BRL as default.
        self.fields["moeda"].choices = [
            (codigo, rotulo_da_moeda(codigo))
            for codigo, _ in moedas_para_escolha(self._moedas_em_uso())
        ]
        self.fields["moeda"].initial = MOEDA_CASA
        # RN-38: the list carries every group of the trip with a balance; the browser keeps
        # only the ones of the chosen currency, and the server checks the match on save.
        # The group of the expense being edited stays in the list even with no balance left,
        # so it is not lost on save.
        self.fields["grupo_de_moeda"].choices = [("", "— não usar saldo —")] + [
            (_chave_em_texto(chave), rotulo_do_grupo(chave))
            for chave in grupos_com_saldo(viagem, incluir=self._grupo_atual())
        ]
        # RN-43: the group can be preselected by the completion screen, before the currency
        # is chosen; the browser then filters the list down to that currency.
        grupo = self._grupo_atual() or self._grupo_inicial
        if grupo is not None and not self.is_bound:
            self.fields["grupo_de_moeda"].initial = _chave_em_texto(grupo)
            self.fields["moeda"].initial = grupo[1]
            # The payment method defines the group, so it comes along with the preselection.
            self.fields["forma_pagamento"].initial = FORMA_DA_COMPRA[grupo[0]]
        # RN-39: the rate comes after the payment method; the balance field sits between them,
        # because it is a payment detail and it replaces the rate when it is used.
        self.order_fields(
            [
                "descricao",
                "categoria",
                "atividade",
                "data",
                "situacao",
                "moeda",
                "valor_original",
                "forma_pagamento",
                "grupo_de_moeda",
                "cotacao",
            ]
        )
        self._resultado = None

    def _moedas_em_uso(self) -> set[str]:
        """The currencies already used in the trip, so an old expense keeps its own."""
        return set(self.viagem.despesas.values_list("moeda", flat=True)) | set(
            self.viagem.compras_de_moeda.values_list("moeda", flat=True)
        )

    def _moeda_escolhida(self) -> str:
        """The currency the user chose, from the POST data or from the instance being edited."""
        return (self._valor_atual("moeda") or MOEDA_CASA).upper()

    def _grupo_atual(self) -> tuple[str, str] | None:
        if not self.instance.pk:
            return None
        return grupo_da_despesa(self.viagem, self.instance.moeda, self.instance.forma_pagamento)

    def clean(self):
        dados = super().clean()
        valor = dados.get("valor_original")
        if self._planejado():
            # RN-41: a planned expense has no payment method yet, so it cannot use the balance.
            dados["forma_pagamento"] = ""
            dados["grupo_de_moeda"] = ""
        else:
            chave = _chave_do_texto(dados.get("grupo_de_moeda"))
            if chave is not None:
                return self._clean_com_saldo(dados, valor, chave)
        moeda = dados.get("moeda")
        if not moeda:
            self.add_error("moeda", "Informe a moeda.")
            return dados
        if valor is None:
            return dados
        forma = dados.get("forma_pagamento", "")
        cotacao = dados.get("cotacao")

        if moeda_estrangeira(moeda) and cotacao is None:
            if "cotacao" not in self.errors:
                self.add_error("cotacao", "Informe a cotação da moeda estrangeira.")
        if not self._planejado():
            mensagem = validar_forma_de_pagamento(moeda, forma)
            if mensagem:
                self.add_error("forma_pagamento", mensagem)
        if self.errors:
            return dados

        self._resultado = calcular_despesa(valor, moeda, cotacao)
        return dados

    def _clean_com_saldo(self, dados, valor, chave: tuple[str, str]):
        """RN-33: the expense draws from a group of type and currency, within its balance.

        RN-38: the group must have the same currency chosen for the expense.
        RN-44: the rate is the group average, never typed, so the allocated value always
        matches what was really paid for the currency.
        """
        tipo, moeda = chave
        if moeda != self._moeda_escolhida():
            self.add_error(
                "grupo_de_moeda",
                "O saldo escolhido precisa ser da mesma moeda do gasto.",
            )
            return dados
        media = media_do_grupo(self.viagem, chave)
        if media is None:
            self.add_error(
                "grupo_de_moeda", "Este grupo não tem compra de moeda registrada para a média."
            )
            return dados
        dados["moeda"] = moeda
        dados["forma_pagamento"] = FORMA_DA_COMPRA[tipo]
        dados["cotacao"] = media
        if valor is None:
            return dados
        saldo = saldo_do_grupo(self.viagem, chave, excluir=self.instance)
        mensagem = validar_uso_do_saldo(valor, saldo)
        if mensagem:
            self.add_error("valor_original", mensagem)
            return dados
        self._resultado = calcular_despesa(valor, moeda, media)
        return dados

    def save(self, commit=True):
        resultado = self._resultado
        self.instance.cotacao = resultado.cotacao
        self.instance.valor_brl = resultado.valor_brl
        return super().save(commit=commit)

    def campos_visiveis(self) -> dict[str, bool]:
        """RN-37: which optional fields the screen shows, from the currency and the payment method.

        RN-39/RN-44: when the currency has a purchase group, the rate is the group average and
        the field is not shown. RN-41: a planned expense has no payment method yet, so the
        payment fields are not shown. The rule runs again on the server: a hidden field is not
        a validated field.
        """
        moeda = self._moeda_escolhida()
        forma = self._valor_atual("forma_pagamento")
        estrangeira = moeda_estrangeira(moeda)
        planejado = self._planejado()
        com_saldo = not planejado and estrangeira and forma in FORMAS_COM_SALDO
        grupo = com_saldo and bool(
            grupos_com_saldo(self.viagem, moeda=moeda, incluir=self._grupo_atual())
        )
        return {
            "forma_pagamento": not planejado,
            "cotacao": estrangeira and self._cotacao_derivada() is None,
            "grupo_de_moeda": grupo,
        }

    def _cotacao_derivada(self) -> Decimal | None:
        """RN-44: the group average that replaces the typed rate, when a group applies.

        The group is the one the user chose; with none chosen, it is the group of the chosen
        currency **and** payment method (RN-33), because a cash expense draws from the cash
        group, never from the prepaid-card one. Outside that, the rate is still typed.
        """
        moeda = self._moeda_escolhida()
        chave = _chave_do_texto(self._valor_atual("grupo_de_moeda"))
        if chave is None:
            forma = self._valor_atual("forma_pagamento")
            if not (moeda_estrangeira(moeda) and forma in FORMAS_COM_SALDO):
                return None
            chave = grupo_da_despesa(self.viagem, moeda, forma)
        return None if chave is None else media_do_grupo(self.viagem, chave)

    def _planejado(self) -> bool:
        """RN-41: whether the expense is planned, from the POST data or from the instance."""
        return self._valor_atual("situacao") == SituacaoDespesa.PLANEJADO

    def _valor_atual(self, campo: str) -> str:
        """The value the user chose, from the POST data, the instance or the field initial."""
        if self.is_bound:
            return (self.data.get(campo) or "").strip()
        valor = getattr(self.instance, campo, "") or ""
        if valor:
            return str(valor).strip()
        # RN-43: a field preselected through `initial` counts as chosen, so the screen renders
        # the same fields the browser would show.
        inicial = self.fields[campo].initial if campo in self.fields else None
        return "" if inicial is None else str(inicial).strip()


def _chave_em_texto(chave: tuple[str, str]) -> str:
    """The value used by the group field: "cartao_pre_pago|USD"."""
    return "|".join(chave)


def _chave_do_texto(valor: str | None) -> tuple[str, str] | None:
    if not valor:
        return None
    tipo, _, moeda = valor.partition("|")
    return tipo, moeda


class CompraDeMoedaForm(CamposInvalidosMixin, forms.ModelForm):
    """RN-32: records the purchase of foreign currency (prepaid card or cash)."""

    moeda = forms.ChoiceField(
        label="Moeda",
        choices=[],  # filled in __init__ from MOEDAS
    )
    valor = campo_decimal(
        "Valor comprado",
        minimo=Decimal("0.01"),
        mensagem="O valor da compra precisa ser positivo.",
        max_digits=14,
        decimal_places=2,
    )
    cotacao = campo_decimal(
        "Cotação (R$ por unidade da moeda)",
        minimo=Decimal("0.00000001"),
        mensagem="A cotação precisa ser positiva.",
        max_digits=18,
        decimal_places=8,
    )

    class Meta:
        model = CompraDeMoeda
        fields = ["tipo", "moeda", "valor", "cotacao", "data"]
        labels = {
            "tipo": "Tipo",
            "data": "Data (opcional)",
        }
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, viagem: Viagem, **kwargs):
        super().__init__(*args, **kwargs)
        self.viagem = viagem
        self.instance.viagem = viagem
        # RN-32: like the expense form (RN-36), the currency is a closed list with the codes
        # spelled out, so the purchase never carries an unknown currency. The currency of the
        # purchase being edited stays in the list, so an old purchase is not silently changed.
        # The list is assigned in one go: the field setter normalizes it into a new list for
        # the widget, so appending afterwards would never reach the <select>.
        escolhas = [(codigo, rotulo_da_moeda(codigo)) for codigo in MOEDAS]
        if self.instance.pk and self.instance.moeda not in MOEDAS:
            escolhas.append((self.instance.moeda, self.instance.moeda))
        self.fields["moeda"].choices = escolhas
        self._resultado = None

    def clean(self):
        dados = super().clean()
        moeda = dados.get("moeda")
        valor = dados.get("valor")
        cotacao = dados.get("cotacao")
        if not (moeda and valor is not None and cotacao is not None):
            return dados
        if not moeda_estrangeira(moeda):
            self.add_error("moeda", "A compra precisa ser de moeda estrangeira.")
            return dados
        self._resultado = calcular_compra(valor, moeda, cotacao)
        return dados

    def save(self, commit=True):
        resultado = self._resultado
        self.instance.cotacao = resultado.cotacao
        self.instance.valor_brl = resultado.valor_brl
        return super().save(commit=commit)


class SaqueDeMoedaForm(CamposInvalidosMixin, forms.ModelForm):
    """RN-43: withdraws what is left of a group of foreign currency.

    The group (type and currency) comes from the screen, so the form only asks for the amount
    and the date. The withdrawal cannot pass the group balance. The rate is not asked: it
    would not change anything, because the withdrawal is not a trip cost.
    """

    valor = campo_decimal(
        "Valor sacado",
        minimo=Decimal("0.01"),
        mensagem="O valor do saque precisa ser positivo.",
        max_digits=14,
        decimal_places=2,
    )

    class Meta:
        model = SaqueDeMoeda
        fields = ["valor", "data"]
        labels = {"data": "Data (opcional)"}
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, viagem: Viagem, chave: tuple[str, str], **kwargs):
        super().__init__(*args, **kwargs)
        self.viagem = viagem
        self.chave = chave
        self.instance.viagem = viagem
        self.instance.tipo, self.instance.moeda = chave
        self.saldo = saldo_do_grupo(viagem, chave)
        # RN-44: the rate and the BRL amount come from the group average, the same allocation
        # an expense uses; the user only says how much left the group.
        self.cotacao_do_grupo = media_do_grupo(viagem, chave)

    def clean(self):
        dados = super().clean()
        valor = dados.get("valor")
        if valor is None:
            return dados
        mensagem = validar_saque(valor, self.instance.moeda, self.saldo)
        if mensagem:
            self.add_error("valor", mensagem)
            return dados
        if self.cotacao_do_grupo is None:
            # RN-39: the group has no purchases, so there is no rate to allocate with.
            self.add_error(
                "valor", "Este grupo não tem compra de moeda registrada para calcular a média."
            )
            return dados
        self.instance.cotacao = self.cotacao_do_grupo
        self.instance.valor_brl = regras.converter_para_brl(valor, self.cotacao_do_grupo)
        return dados
