from collections.abc import Iterable
from decimal import Decimal

from django.db import migrations

# RN-14 tied purchases to balances: the purchase row is not a cost (the money moves into the
# balance). Without balances, that bookkeeping row has no meaning, so it goes. The "uso" rows
# (real spending at the average cost) and the "encerramento" rows (money paid and not used) are
# real costs and stay as plain expenses.
MOVIMENTOS_QUE_SAEM = ["compra"]


def remover_lancamentos_de_saldo(apps, schema_editor):
    Despesa = apps.get_model("despesas", "Despesa")
    Saldo = apps.get_model("saldos", "Saldo")
    # Rows link to the balance through a RESTRICT foreign key, so delete them before the balance.
    Despesa.objects.filter(movimento_saldo__in=MOVIMENTOS_QUE_SAEM).delete()
    Despesa.objects.filter(saldo__isnull=False).update(saldo=None, movimento_saldo="")
    Saldo.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("despesas", "0012_categorias_padrao"),
        ("saldos", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(remover_lancamentos_de_saldo, migrations.RunPython.noop),
    ]