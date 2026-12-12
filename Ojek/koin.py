"""Premiu tuir bintang Rankin: kliente / driver hetan bintang tuir viajen remata iha tinan ida
(Ojek/rankin.py: >=1, >=10, >=30, >=60, >=100 = bintang 1..5). Admin kria premiu ba nivel bintang ida.
Bainhira kliente / driver to'o bintang ne'e, premiu hetan AUTOMÁTIKU (la presiza prense buat ida);
admin entrega (ka rejeita) iha painel. Tinan foun: bintang fila ba mamuk, premiu bele hetan fali."""
from django.db import IntegrityError, transaction
from django.utils import timezone

from account.decorators import DRIVER, KLIENTE, grupu_user
from .models import tb_koin_konfig, tb_premiu, tb_premiu_hetan
from .rankin import BINTANG_LIMITE, bintang, rankin_driver, rankin_kliente, tinan_ne, total_driver, total_kliente


def koin_ativu():
    """Menu Premiu ativu (admin)."""
    return tb_koin_konfig.atual().ativu


def koin_ba(user):
    """'kliente' / 'driver' (premiu ne'ebé uza-na'in ne'e bele haree), ka None."""
    grupu = grupu_user(user)
    return {KLIENTE: 'kliente', DRIVER: 'driver'}.get(grupu)


def viajen_tinan(user, tinan=None):
    """Viajen remata iha tinan ida: driver = antar, kliente = bokin."""
    tinan = tinan or tinan_ne()
    if koin_ba(user) == 'driver':
        driver = getattr(user, 'driver', None)
        return total_driver(driver, tinan) if driver else 0
    return total_kliente(user, tinan)


def premiu_lista(user):
    """Premiu loke ba uza-na'in ne'e (kliente ka driver), husi bintang ki'ik ba boot."""
    return tb_premiu.objects.filter(ba=koin_ba(user), status='loke').order_by('bintang', 'id')


def atribui_premiu(user, tinan=None):
    """Fó premiu automátiku ba bintang hotu ne'ebé uza-na'in to'o ona iha tinan ne'e (dala ida de'it kada
    premiu kada tinan). Retorna lista premiu foun."""
    if not koin_ativu() or not koin_ba(user):
        return []
    tinan = tinan or tinan_ne()
    n = viajen_tinan(user, tinan)
    foun = []
    for p in premiu_lista(user).filter(bintang__lte=bintang(n)):
        try:
            with transaction.atomic():
                hetan, kria = tb_premiu_hetan.objects.get_or_create(
                    user=user, premiu=p, tinan=tinan,
                    defaults={'naran_premiu': p.naran, 'bintang': p.bintang, 'viajen': n})
        except IntegrityError:
            continue        # hetan ona (paralelu)
        if kria:
            foun.append(hetan)
    return foun


def atribui_pedidu(pedidu):
    """Viajen remata: haree kliente no driver to'o bintang foun ka lae."""
    tinan = timezone.localtime(pedidu.data_remata).year if pedidu.data_remata else tinan_ne()
    for user in (pedidu.kliente, getattr(pedidu.driver, 'user', None)):
        if user is not None:
            atribui_premiu(user, tinan)


def atribui_hotu():
    """Admin ativa menu ka aumenta / edit premiu: fó premiu ba kliente no driver hotu ne'ebé to'o ona bintang
    iha tinan ne'e."""
    if not koin_ativu():
        return 0
    tinan = tinan_ne()
    total = 0
    for r in rankin_kliente(tinan, limite=None):
        total += len(atribui_premiu(r['kliente'], tinan))
    for r in rankin_driver(tinan, limite=None):
        total += len(atribui_premiu(r['driver'].user, tinan))
    return total


def entrega_premiu(hetan, admin):
    """Admin entrega premiu ba kliente / driver."""
    return bool(tb_premiu_hetan.objects.filter(pk=hetan.pk, status='pendente').update(
        status='aprova', data_responde=timezone.now(), responde_husi=admin))


def rejeita_premiu(hetan, admin):
    return bool(tb_premiu_hetan.objects.filter(pk=hetan.pk, status='pendente').update(
        status='rejeita', data_responde=timezone.now(), responde_husi=admin))


def nivel_premiu(user):
    """Lista premiu ho progresu tuir viajen tinan ne'e: premiu, nivel (bintang), limite viajen, persentu,
    falta (viajen), hetan (tb_premiu_hetan ka None)."""
    tinan = tinan_ne()
    n = viajen_tinan(user, tinan)
    hetan = {h.premiu_id: h for h in tb_premiu_hetan.objects.filter(user=user, tinan=tinan)}
    rezultadu = []
    for p in premiu_lista(user):
        limite = BINTANG_LIMITE[p.bintang - 1]
        rezultadu.append({'premiu': p, 'nivel': p.bintang, 'limite': limite, 'bele': n >= limite,
                          'persentu': min(100, int(n * 100 / limite)), 'falta': max(0, limite - n),
                          'hetan': hetan.get(p.pk)})
    return rezultadu


def bintang_hau(user):
    """{'tinan', 'viajen', 'bintang', 'lista' [True/False x5], 'tuir_mai' (viajen ba bintang tuir mai ka None)}."""
    tinan = tinan_ne()
    n = viajen_tinan(user, tinan)
    b = bintang(n)
    return {'tinan': tinan, 'viajen': n, 'bintang': b, 'lista': [True] * b + [False] * (5 - b),
            'tuir_mai': BINTANG_LIMITE[b] - n if b < 5 else None}
