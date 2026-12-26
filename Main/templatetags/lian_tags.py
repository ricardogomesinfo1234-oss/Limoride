from django import template

from Main.lian import DISIONARIU, tradus

register = template.Library()


@register.simple_tag
def t(xave):
    """{% t 'xave' %} -> testu tuir lian ne'ebé hili."""
    return tradus(xave)


@register.simple_tag
def numeru(lista, counter):
    """{% numeru lista forloop.counter %} -> numeru 1, 2, 3... (pájina 2 kontinua: 11, 12... bainhira lista = Page)."""
    hahu = getattr(lista, 'start_index', None)
    return hahu() + counter - 1 if callable(hahu) else counter


@register.filter
def dolar(valor):
    """{{ saldo|dolar }} -> '$1.50' ka '-$0.75' (negativu = deve)."""
    if valor is None or valor == '':
        return '$0.00'
    from decimal import Decimal
    v = Decimal(str(valor))
    return f'-${abs(v):.2f}' if v < 0 else f'${v:.2f}'


@register.filter
def distansia(km):
    """{{ p.distansia_total_km|distansia }} -> '350 m' (la to'o 1000 m) ka '1.25 km'. Hanesan teksKm() iha mapa.js."""
    if km is None or km == '':
        return '-'
    from decimal import Decimal, ROUND_HALF_UP
    v = Decimal(str(km))
    metru = int((v * 1000).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    if metru < 1000:
        return f'{metru} m'
    return f"{format(v.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP).normalize(), 'f')} km"


@register.simple_tag
def tr(valor, awalan='', cadangan=''):
    """{% tr s.status 'status_' %} -> tradusaun ba valor dinámiku (status, label kampu).
    Se xave la iha, uza testu cadangan."""
    xave = f'{awalan}{valor}'
    if xave not in DISIONARIU and cadangan:
        return cadangan
    return tradus(xave)
