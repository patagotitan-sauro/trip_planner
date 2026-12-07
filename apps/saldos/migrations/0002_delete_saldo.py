from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("saldos", "0001_initial"),
        ("despesas", "0014_remove_despesa_saldo"),
    ]

    operations = [
        migrations.DeleteModel(
            name="Saldo",
        ),
    ]