from decimal import Decimal

from django.db import migrations


def tau_multa(apps, schema_editor):
    """Multa kansela inisiál $0.50 (kliente no driver), Motor no Kareta. Admin bele troka iha menu Tarifa KM."""
    tb_multa_kansela = apps.get_model('Ojek', 'tb_multa_kansela')
    for jenis in ('ojek', 'taksi'):
        tb_multa_kansela.objects.get_or_create(
            jenis_kendaraan=jenis, defaults={'multa_kliente': Decimal('0.50'), 'multa_driver': Decimal('0.50')})


def hasai_multa(apps, schema_editor):
    apps.get_model('Ojek', 'tb_multa_kansela').objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('Ojek', '0023_multa_kansela'),
    ]

    operations = [
        migrations.RunPython(tau_multa, hasai_multa),
    ]
