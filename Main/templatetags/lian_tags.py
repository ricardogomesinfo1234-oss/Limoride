from django import template

from Main.lian import DISIONARIU, tradus

register = template.Library()


@register.simple_tag
def t(xave):
    """{% t 'xave' %} -> testu tuir lian ne'ebé hili."""
    return tradus(xave)


@register.simple_tag
def tr(valor, awalan='', cadangan=''):
    """{% tr s.status 'status_' %} -> tradusaun ba valor dinámiku (status, label kampu).
    Se xave la iha, uza testu cadangan."""
    xave = f'{awalan}{valor}'
    if xave not in DISIONARIU and cadangan:
        return cadangan
    return tradus(xave)
