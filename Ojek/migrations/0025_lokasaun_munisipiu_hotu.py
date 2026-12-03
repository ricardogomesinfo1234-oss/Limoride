from django.db import migrations


def seed_munisipiu_hotu(apps, schema_editor):
    """Aumenta munisípiu hotu Timor-Leste no postu administrativu (husi Ojek/lokasaun.py) ba database.
    get_or_create: dadus ne'ebé admin aumenta ona la muda."""
    from Ojek.lokasaun import LOKASAUN
    Munisipiu = apps.get_model('Ojek', 'tb_munisipiu')
    Postu = apps.get_model('Ojek', 'tb_postu')
    Suku = apps.get_model('Ojek', 'tb_suku')
    for mun_nome, postus in LOKASAUN.items():
        mun, _ = Munisipiu.objects.get_or_create(nome=mun_nome)
        for postu_nome, sukus in postus.items():
            postu, _ = Postu.objects.get_or_create(munisipiu=mun, nome=postu_nome)
            for suku_nome in sukus:
                Suku.objects.get_or_create(postu=postu, nome=suku_nome)


class Migration(migrations.Migration):

    dependencies = [
        ('Ojek', '0024_multa_kansela_inisial'),
    ]

    operations = [
        migrations.RunPython(seed_munisipiu_hotu, migrations.RunPython.noop),
    ]
