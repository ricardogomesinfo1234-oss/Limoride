from decimal import Decimal

from django.db import migrations

# Tarifa inisiál (Admin bele troka iha menu "Tarifa KM").
# Motor: 1 km $1.50, 2 km $2.00, 3 km $2.50, 4 km $3.00, 5 km $3.50, depois +$0.50 kada km.
# Kareta: 1 km $3.00, 2 km $4.50, 3 km $5.50, depois +$1.00 kada km.
TARIFA = {
    'ojek': ([('1.50'), ('2.00'), ('2.50'), ('3.00'), ('3.50')], '0.50'),
    'taksi': ([('3.00'), ('4.50'), ('5.50')], '1.00'),
}


def tau_tarifa(apps, schema_editor):
    tb_tarifa_km = apps.get_model('Ojek', 'tb_tarifa_km')
    tb_tarifa_aumenta = apps.get_model('Ojek', 'tb_tarifa_aumenta')
    for jenis, (lista, aumenta) in TARIFA.items():
        if tb_tarifa_km.objects.filter(jenis_kendaraan=jenis).exists():
            continue
        for km, folin in enumerate(lista, start=1):
            tb_tarifa_km.objects.create(jenis_kendaraan=jenis, km=km, folin=Decimal(folin))
        tb_tarifa_aumenta.objects.update_or_create(jenis_kendaraan=jenis, defaults={'folin_kada_km': Decimal(aumenta)})


def hasai_tarifa(apps, schema_editor):
    apps.get_model('Ojek', 'tb_tarifa_km').objects.all().delete()
    apps.get_model('Ojek', 'tb_tarifa_aumenta').objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('Ojek', '0018_tarifa_km'),
    ]

    operations = [
        migrations.RunPython(tau_tarifa, hasai_tarifa),
    ]
