from decimal import Decimal

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.despesas.models import Categoria, Despesa
from apps.viagens.models import EstadoViagem, Viagem

ANTES = ("despesas", "0011_despesa_situacao")


@pytest.fixture
def migrar_categorias(transactional_db):
    """Moves the schema back to just before the default categories, then forward again."""
    executor = MigrationExecutor(connection)
    folhas = list(executor.loader.graph.leaf_nodes())

    def avancar():
        depois = MigrationExecutor(connection)
        depois.migrate(folhas)

    executor.migrate([ANTES])
    try:
        yield avancar
    finally:
        MigrationExecutor(connection).migrate(folhas)


@pytest.mark.django_db
def test_expense_date_is_optional():
    viagem = Viagem.objects.create(nome="Teste", estado=EstadoViagem.STAND_BY)
    categoria = Categoria.objects.create(nome="Teste")

    despesa = Despesa.objects.create(
        viagem=viagem,
        categoria=categoria,
        descricao="Hotel",
        valor_original=Decimal("1.00"),
        moeda="BRL",
    )

    assert despesa.data is None


@pytest.mark.django_db
def test_default_categories_exist_after_migrating():
    nomes = set(Categoria.objects.values_list("nome", flat=True))

    assert {
        "Transporte",
        "Hospedagem",
        "Alimentação",
        "Passeios e Lazer",
        "Compras",
        "Taxas e Serviços",
        "Outros",
        "Seguro",
        "Outros gastos de cartão pré-pago",
        "Outros gastos com dinheiro",
    } <= nomes


@pytest.mark.django_db
def test_passeios_is_renamed_to_passeios_e_lazer(migrar_categorias):
    avancar = migrar_categorias
    # The reverse of the data migration is a no-op, so the seeded row may still be there.
    Categoria.objects.filter(nome="Passeios e Lazer").delete()
    viagem = Viagem.objects.create(nome="Nova York", estado=EstadoViagem.STAND_BY)
    passeios = Categoria.objects.create(nome="Passeios")
    despesa = Despesa.objects.create(
        viagem=viagem,
        categoria=passeios,
        descricao="Museu",
        valor_original=Decimal("10.00"),
        moeda="BRL",
    )

    avancar()

    assert Categoria.objects.get(nome="Passeios e Lazer").pk == passeios.pk
    assert Despesa.objects.get(pk=despesa.pk).categoria.nome == "Passeios e Lazer"
    assert not Categoria.objects.filter(nome="Passeios").exists()
