from django import forms
from django.db import transaction

from servicos.viagens import (
    NUMERO_DE_DIAS_MAXIMO,
    NUMERO_DE_DIAS_MINIMO,
    NUMERO_DE_PESSOAS_MAXIMO,
    NUMERO_DE_PESSOAS_MINIMO,
    NUMERO_DE_PESSOAS_PADRAO,
    PLANEJAMENTO,
    STAND_BY,
    dias_da_viagem,
    validar_datas_da_viagem,
    validar_numero_de_dias,
    validar_numero_de_pessoas,
    validar_posicao_da_atividade,
)

from .models import AtividadeRoteiro, Destino, EstadoViagem, Viagem

PAIS_PADRAO = "BR"

ESTADOS_NA_CRIACAO = [
    (EstadoViagem.PLANEJAMENTO, EstadoViagem.PLANEJAMENTO.label),
    (EstadoViagem.STAND_BY, EstadoViagem.STAND_BY.label),
]


class CamposInvalidosMixin:
    """Lets Pico style the fields that failed validation."""

    def full_clean(self):
        super().full_clean()
        for nome in self.errors:
            if nome in self.fields:
                self.fields[nome].widget.attrs["aria-invalid"] = "true"


class DestinoForm(CamposInvalidosMixin, forms.ModelForm):
    class Meta:
        model = Destino
        fields = ["pais", "cidade"]
        labels = {"pais": "País", "cidade": "Cidade"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pais"].initial = PAIS_PADRAO
        # The model keeps city optional for old imported data; new destinations always need one.
        self.fields["cidade"].required = True
        self.fields["cidade"].error_messages["required"] = "Informe a cidade."


class ViagemForm(CamposInvalidosMixin, forms.ModelForm):
    # First destination, asked only when creating; more are added on the trip page.
    pais = Destino._meta.get_field("pais").formfield(label="País", initial=PAIS_PADRAO)
    cidade = forms.CharField(
        label="Cidade",
        max_length=100,
        error_messages={"required": "Informe a cidade."},
    )

    class Meta:
        model = Viagem
        fields = [
            "nome",
            "estado",
            "numero_de_pessoas",
            "data_inicio",
            "data_fim",
            "numero_de_dias",
        ]
        labels = {
            "nome": "Nome",
            "estado": "Situação",
            "numero_de_pessoas": "Número de pessoas",
            "data_inicio": "Data de início",
            "data_fim": "Data de fim",
            "numero_de_dias": "Número de dias (stand-by)",
        }
        widgets = {
            "data_inicio": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "data_fim": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "numero_de_dias": forms.NumberInput(
                attrs={"min": NUMERO_DE_DIAS_MINIMO, "max": NUMERO_DE_DIAS_MAXIMO}
            ),
        }

    numero_de_pessoas = forms.TypedChoiceField(
        label="Número de pessoas",
        choices=[
            (n, str(n)) for n in range(NUMERO_DE_PESSOAS_MINIMO, NUMERO_DE_PESSOAS_MAXIMO + 1)
        ],
        coerce=int,
    )

    field_order = [
        "nome",
        "estado",
        "numero_de_pessoas",
        "pais",
        "cidade",
        "data_inicio",
        "data_fim",
        "numero_de_dias",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Changing the state of an existing trip has its own screen (RF-08);
        # destinations of an existing trip are managed on its page.
        if self.instance.pk:
            del self.fields["estado"], self.fields["pais"], self.fields["cidade"]
        else:
            # RN-29: a new trip starts with two people.
            self.fields["numero_de_pessoas"].initial = NUMERO_DE_PESSOAS_PADRAO
            self.fields["estado"].choices = ESTADOS_NA_CRIACAO
            self.fields["estado"].initial = PLANEJAMENTO
        # RN-31: only a stand-by trip declares its own day count.
        self.fields["numero_de_dias"].required = False
        if self._estado() != STAND_BY:
            del self.fields["numero_de_dias"]

    def _estado(self) -> str:
        if self.instance.pk:
            return self.instance.estado
        return self.data.get("estado") or self.fields["estado"].initial or STAND_BY

    def save(self, commit=True):
        with transaction.atomic():
            viagem = super().save(commit=commit)
            if commit and "pais" in self.fields:
                Destino.objects.create(
                    viagem=viagem,
                    pais=self.cleaned_data["pais"],
                    cidade=self.cleaned_data["cidade"],
                )
        return viagem

    def clean(self):
        dados = super().clean()
        estado = self._estado()
        erros = validar_datas_da_viagem(estado, dados.get("data_inicio"), dados.get("data_fim"))
        mensagem_de_pessoas = validar_numero_de_pessoas(dados.get("numero_de_pessoas"))
        if mensagem_de_pessoas:
            erros["numero_de_pessoas"] = mensagem_de_pessoas
        mensagem_de_dias = validar_numero_de_dias(estado, dados.get("numero_de_dias"))
        if mensagem_de_dias:
            erros["numero_de_dias"] = mensagem_de_dias
        for campo, mensagem in erros.items():
            self.add_error(campo, mensagem)
        return dados


class AtividadeForm(CamposInvalidosMixin, forms.ModelForm):
    class Meta:
        model = AtividadeRoteiro
        fields = ["data", "dia", "hora", "atividade", "local", "observacoes"]
        labels = {
            "data": "Data",
            "dia": "Dia",
            "hora": "Hora (opcional)",
            "atividade": "Atividade",
            "local": "Local (opcional)",
            "observacoes": "Observações (opcional)",
        }
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "hora": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "observacoes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, viagem, **kwargs):
        super().__init__(*args, **kwargs)
        self.viagem = viagem
        # Stand-by trips use numbered days; the others use dates (RN-18).
        del self.fields["dia" if viagem.estado != STAND_BY else "data"]
        if viagem.estado != STAND_BY:
            if viagem.data_inicio and viagem.data_fim:
                # RN-30: the browser only offers dates inside the trip period.
                self.fields["data"].widget.attrs.update(
                    {
                        "min": viagem.data_inicio.isoformat(),
                        "max": viagem.data_fim.isoformat(),
                    }
                )
        else:
            # RN-31: the day is chosen from the days the trip declares.
            self.fields["dia"] = forms.TypedChoiceField(
                label="Dia",
                choices=self._dias_da_viagem(),
                coerce=int,
                empty_value=None,
                error_messages={"required": "Informe o número do dia."},
            )

    def _dias_da_viagem(self) -> list[tuple[int, str]]:
        total = dias_da_viagem(
            self.viagem.estado,
            self.viagem.data_inicio,
            self.viagem.data_fim,
            self.viagem.numero_de_dias,
        )
        if total is None:
            return []
        return [(dia, f"Dia {dia}") for dia in range(1, total + 1)]

    def clean(self):
        dados = super().clean()
        erros = validar_posicao_da_atividade(
            self.viagem.estado,
            dados.get("data"),
            dados.get("dia"),
            data_inicio=self.viagem.data_inicio,
            data_fim=self.viagem.data_fim,
            numero_de_dias=self.viagem.numero_de_dias,
        )
        for campo, mensagem in erros.items():
            if campo not in self.errors:
                self.add_error(campo, mensagem)
        return dados

    def save(self, commit=True):
        self.instance.viagem = self.viagem
        return super().save(commit=commit)


class DatasDoPlanejamentoForm(CamposInvalidosMixin, forms.Form):
    """Dates asked when a stand-by trip goes back to planning (RN-03)."""

    data_inicio = forms.DateField(
        label="Data de início",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    data_fim = forms.DateField(
        label="Data de fim",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    def clean(self):
        dados = super().clean()
        erros = validar_datas_da_viagem(
            PLANEJAMENTO, dados.get("data_inicio"), dados.get("data_fim")
        )
        for campo, mensagem in erros.items():
            if campo not in self.errors:
                self.add_error(campo, mensagem)
        return dados
