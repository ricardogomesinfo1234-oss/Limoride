from django.db import migrations


def kria_notifikasaun(apps, schema_editor):
    """Kliente ne'ebé rejistu molok fitur notifikasaun: kria notifikasaun ba sira (data = data rejistu)."""
    User = apps.get_model('auth', 'User')
    Notif = apps.get_model('account', 'tb_notifikasaun_staff')
    for kliente in User.objects.filter(groups__name='Kliente', notif_staff__isnull=True):
        notif = Notif.objects.create(kliente=kliente)
        Notif.objects.filter(pk=notif.pk).update(data=kliente.date_joined)


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0004_notifikasaun_staff'),
    ]

    operations = [
        migrations.RunPython(kria_notifikasaun, migrations.RunPython.noop),
    ]
