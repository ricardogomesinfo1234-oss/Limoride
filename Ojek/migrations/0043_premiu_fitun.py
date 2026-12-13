# Premiu tuir fitun: premiu iha orden ho 'viajen' (fitun 5 nakonu), kliente / driver foti -> fitun fila mamuk.
# bintang Rankin (1-5) -> viajen 10, 20, 30, 40, 50 (admin bele edit). data_ativa = agora se menu ativu ona.
from django.db import migrations, models
from django.utils import timezone


def bintang_ba_viajen(apps, schema_editor):
    tb_premiu = apps.get_model('Ojek', 'tb_premiu')
    for p in tb_premiu.objects.all():
        p.viajen = 10 * (p.bintang or 1)
        p.save(update_fields=['viajen'])
    tb_koin_konfig = apps.get_model('Ojek', 'tb_koin_konfig')
    tb_koin_konfig.objects.filter(ativu=True, data_ativa__isnull=True).update(data_ativa=timezone.now())


class Migration(migrations.Migration):

    dependencies = [
        ('Ojek', '0042_komentariu_tipu'),
    ]

    operations = [
        migrations.AddField(
            model_name='tb_koin_konfig',
            name='data_ativa',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Data Ativa'),
        ),
        migrations.AddField(
            model_name='tb_premiu',
            name='viajen',
            field=models.PositiveIntegerField(default=10, verbose_name='Viajen atu Fitun Nakonu'),
        ),
        migrations.RunPython(bintang_ba_viajen, migrations.RunPython.noop),
        migrations.AlterModelOptions(
            name='tb_premiu',
            options={'ordering': ['ba', 'viajen', 'id'], 'verbose_name': 'Premiu'},
        ),
        migrations.RemoveField(model_name='tb_premiu', name='bintang'),
        migrations.RemoveConstraint(model_name='tb_premiu_hetan', name='premiu_hetan_dala_ida_tinan'),
        migrations.RemoveField(model_name='tb_premiu_hetan', name='bintang'),
        migrations.RemoveField(model_name='tb_premiu_hetan', name='tinan'),
        migrations.AlterField(
            model_name='tb_premiu_hetan',
            name='data',
            field=models.DateTimeField(auto_now_add=True, verbose_name='Data Foti'),
        ),
        migrations.AlterField(
            model_name='tb_premiu_hetan',
            name='viajen',
            field=models.PositiveIntegerField(default=0, verbose_name='Viajen (bainhira foti)'),
        ),
        migrations.AlterField(
            model_name='tb_koin_konfig',
            name='ativu',
            field=models.BooleanField(default=False, verbose_name='Menu Premiu Ativu'),
        ),
    ]
