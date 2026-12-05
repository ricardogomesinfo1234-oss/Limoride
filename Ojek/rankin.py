"""Rankin uza aplikasi: kliente ne'ebé bokin barak liu no driver ne'ebé antar barak liu.
Konta viajen 'remata' iha tinan ida de'it (1 Janeiru - 31 Dezembru): tinan foun = bintang fila ba mamuk."""
from django.db.models import Count
from django.utils import timezone

from .models import tb_driver, tb_pedidu

# Viajen hira (tinan ida) atu hetan bintang 1, 2, 3, 4, 5
BINTANG_LIMITE = [1, 10, 30, 60, 100]


def tinan_ne():
    return timezone.localdate().year


def bintang(n):
    """Viajen hira -> bintang 0..5 tuir BINTANG_LIMITE."""
    return sum(1 for limite in BINTANG_LIMITE if n >= limite)


def _remata(tinan):
    return tb_pedidu.objects.filter(status='remata', data_remata__year=tinan)


def total_driver(driver, tinan=None):
    return _remata(tinan or tinan_ne()).filter(driver=driver).count()


def total_kliente(user, tinan=None):
    return _remata(tinan or tinan_ne()).filter(kliente=user).count()


def rankin_driver(tinan, limite=100):
    """Driver tuir viajen antar barak liu: [{'driver', 'n', 'bintang'}]."""
    lista = list(_remata(tinan).values('driver').annotate(n=Count('id')).order_by('-n')[:limite])
    driver = tb_driver.objects.in_bulk([x['driver'] for x in lista])
    return [{'driver': driver[x['driver']], 'n': x['n'], 'bintang': bintang(x['n'])}
            for x in lista if x['driver'] in driver]


def rankin_kliente(tinan, limite=100):
    """Kliente tuir viajen bokin barak liu: [{'kliente', 'n', 'bintang'}]."""
    from django.contrib.auth.models import User
    lista = list(_remata(tinan).values('kliente').annotate(n=Count('id')).order_by('-n')[:limite])
    kliente = User.objects.in_bulk([x['kliente'] for x in lista])
    return [{'kliente': kliente[x['kliente']], 'n': x['n'], 'bintang': bintang(x['n'])}
            for x in lista if x['kliente'] in kliente]
