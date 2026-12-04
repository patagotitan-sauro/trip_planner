from django.db import migrations

# Owner's list of default categories. "Seguro" stays: it is already in the database and is
# still a valid category. The two closing categories from RN-14 are created by migration 0006.
CATEGORIAS = [
    "Transporte",
    "Hospedagem",
    "Alimentação",
    "Passeios e Lazer",
    "Compras",
    "Taxas e Serviços",
    "Outros",
]

ANTIGO = "Passeios"
NOVO = "Passeios e Lazer"


def criar_categorias(apps, schema_editor):
    Categoria = apps.get_model("despesas", "Categoria")
    # Rename only when the old name exists and the new one does not, so merging a database
    # that already has both never changes which category an expense belongs to.
    antigo = Categoria.objects.filter(nome=ANTIGO)
    if antigo.exists() and not Categoria.objects.filter(nome=NOVO).exists():
        antigo.update(nome=NOVO)
    for nome in CATEGORIAS:
        Categoria.objects.get_or_create(nome=nome)


class Migration(migrations.Migration):
    dependencies = [
        ("despesas", "0011_despesa_situacao"),
    ]

    operations = [
        # Reverse is a no-op: the categories may already be used by expenses.
        migrations.RunPython(criar_categorias, migrations.RunPython.noop),
    ]