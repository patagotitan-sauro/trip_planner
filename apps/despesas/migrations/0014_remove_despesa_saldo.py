from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("despesas", "0013_remove_lancamentos_de_saldo"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="despesa",
            name="despesa_saldo_e_movimento_juntos",
        ),
        migrations.RemoveField(
            model_name="despesa",
            name="saldo",
        ),
        migrations.RemoveField(
            model_name="despesa",
            name="movimento_saldo",
        ),
    ]