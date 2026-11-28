import django.db.models.deletion
from django.db import migrations, models


def copia_teksto_ba_id(apps, schema_editor):
    """Lokasaun teksto driver antigu -> FK ba tabela lokasaun. Nome la iha, kria foun (la hasai dadus)."""
    Driver = apps.get_model('Ojek', 'tb_driver')
    Munisipiu = apps.get_model('Ojek', 'tb_munisipiu')
    Postu = apps.get_model('Ojek', 'tb_postu')
    Suku = apps.get_model('Ojek', 'tb_suku')
    Aldeia = apps.get_model('Ojek', 'tb_aldeia')

    for d in Driver.objects.all():
        mun_n = (d.municipiu_teksto or '').strip()
        if not mun_n:
            continue
        mun, _ = Munisipiu.objects.get_or_create(nome=mun_n)
        d.municipiu = mun

        postu_n = (d.postu_teksto or '').strip()
        if postu_n:
            postu, _ = Postu.objects.get_or_create(munisipiu=mun, nome=postu_n)
            d.postu = postu

            suku_n = (d.suku_teksto or '').strip()
            if suku_n:
                suku, _ = Suku.objects.get_or_create(postu=postu, nome=suku_n)
                d.suku = suku

                aldeia_n = (d.aldeia_teksto or '').strip()
                if aldeia_n:
                    d.aldeia, _ = Aldeia.objects.get_or_create(suku=suku, nome=aldeia_n)
        d.save()


class Migration(migrations.Migration):

    dependencies = [
        ('Ojek', '0008_lokasaun_admin'),
    ]

    operations = [
        migrations.RenameField('tb_driver', 'municipiu', 'municipiu_teksto'),
        migrations.RenameField('tb_driver', 'postu', 'postu_teksto'),
        migrations.RenameField('tb_driver', 'suku', 'suku_teksto'),
        migrations.RenameField('tb_driver', 'aldeia', 'aldeia_teksto'),
        migrations.AddField(
            model_name='tb_driver',
            name='municipiu',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='drivers', to='Ojek.tb_munisipiu', verbose_name='Munisípiu'),
        ),
        migrations.AddField(
            model_name='tb_driver',
            name='postu',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='drivers', to='Ojek.tb_postu', verbose_name='Postu Administrativu'),
        ),
        migrations.AddField(
            model_name='tb_driver',
            name='suku',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='drivers', to='Ojek.tb_suku', verbose_name='Suku'),
        ),
        migrations.AddField(
            model_name='tb_driver',
            name='aldeia',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='drivers', to='Ojek.tb_aldeia', verbose_name='Aldeia'),
        ),
        migrations.RunPython(copia_teksto_ba_id, migrations.RunPython.noop),
        migrations.RemoveField('tb_driver', 'municipiu_teksto'),
        migrations.RemoveField('tb_driver', 'postu_teksto'),
        migrations.RemoveField('tb_driver', 'suku_teksto'),
        migrations.RemoveField('tb_driver', 'aldeia_teksto'),
    ]
