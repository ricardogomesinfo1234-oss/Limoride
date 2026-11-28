from django.apps import AppConfig
from django.db.models.signals import post_save


def _superuser_jadi_superadmin(sender, instance, **kwargs):
    """Superuser (contoh: createsuperuser) ne'ebé seidauk iha grupu otomatikamente sai Superadmin,
    se la'e login painel sala."""
    if instance.is_superuser and instance.is_active and not instance.groups.exists():
        from django.contrib.auth.models import Group
        instance.groups.add(Group.objects.get_or_create(name='Superadmin')[0])


class AccountConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'account'

    def ready(self):
        from django.contrib.auth.models import User
        post_save.connect(_superuser_jadi_superadmin, sender=User, dispatch_uid='superuser_jadi_superadmin')
