from django import template

from Ojek.rankin import bintang, tinan_ne, total_driver, total_kliente

register = template.Library()


def _dadus(n, tinan):
    b = bintang(n)
    return {'n': n, 'tinan': tinan, 'lista': [True] * b + [False] * (5 - b)}


@register.inclusion_tag('Ojek/_bintang.html')
def rankin_driver(driver):
    """{% rankin_driver driver %} -> bintang driver (viajen antar iha tinan ne'e)."""
    tinan = tinan_ne()
    return _dadus(total_driver(driver, tinan), tinan)


@register.inclusion_tag('Ojek/_bintang.html')
def rankin_kliente(user):
    """{% rankin_kliente user %} -> bintang kliente (viajen bokin iha tinan ne'e)."""
    tinan = tinan_ne()
    return _dadus(total_kliente(user, tinan), tinan)


@register.inclusion_tag('Ojek/_bintang.html')
def bintang_lista(n, tinan):
    """{% bintang_lista r.n tinan %} -> bintang ba liña ida iha pájina rankin."""
    return _dadus(n, tinan)
