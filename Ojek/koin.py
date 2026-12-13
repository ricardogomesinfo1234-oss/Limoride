"""Premiu tuir fitun: premiu iha orden (viajen ki'ik ba boot, ex. Faru Kaos 10 -> Jaket 20 -> Helem 40).
Kada premiu iha fitun 5: nakonu bainhira kliente / driver halo viajen to'o 'viajen' premiu ne'e.
Viajen konta hahú husi premiu ikus ne'ebé foti (ka husi admin ativa menu).
- Foti premiu (fitun nakonu) -> fitun hotu fila ba mamuk, hahú fali husi premiu dahuluk.
- La foti -> viajen kontinua, prense fitun premiu tuir mai. Fitun nakonu hotu -> tenke hili premiu ida.
Admin entrega (ka rejeita: viajen fila fali)."""
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from account.decorators import DRIVER, KLIENTE, grupu_user
from .models import FITUN_KADA_PREMIU, tb_koin_konfig, tb_pedidu, tb_premiu, tb_premiu_hetan


def koin_ativu():
    """Menu Premiu ativu (admin)."""
    return tb_koin_konfig.atual().ativu


def koin_ba(user):
    """'kliente' / 'driver' (premiu ne'ebé uza-na'in ne'e bele haree), ka None."""
    grupu = grupu_user(user)
    return {KLIENTE: 'kliente', DRIVER: 'driver'}.get(grupu)


def premiu_lista(user):
    """Premiu loke ba uza-na'in ne'e (kliente ka driver), tuir orden viajen ki'ik ba boot."""
    return tb_premiu.objects.filter(ba=koin_ba(user), status='loke').order_by('viajen', 'id')


def _hahu(user):
    """Viajen konta hahú husi: premiu ikus ne'ebé foti (la'ós rejeita) ka data admin ativa menu."""
    data = [tb_koin_konfig.atual().data_ativa]
    ikus = tb_premiu_hetan.objects.filter(user=user).exclude(status='rejeita').order_by('-data').first()
    if ikus:
        data.append(ikus.data)
    data = [d for d in data if d]
    return max(data) if data else None


def viajen_progresu(user):
    """Viajen remata depois premiu ikus (to'o maksimu: premiu boot liu)."""
    ba = koin_ba(user)
    if not ba:
        return 0
    q = tb_pedidu.objects.filter(status='remata')
    q = q.filter(driver__user=user) if ba == 'driver' else q.filter(kliente=user)
    hahu = _hahu(user)
    if hahu:
        q = q.filter(data_remata__gt=hahu)
    maks = premiu_lista(user).aggregate(m=Max('viajen'))['m'] or 0
    return min(q.count(), maks)


def fitun(n, premiu):
    """Fitun hira (0-5) nakonu ba premiu ida tuir viajen n."""
    if premiu.viajen <= 0:
        return FITUN_KADA_PREMIU
    return min(FITUN_KADA_PREMIU, n * FITUN_KADA_PREMIU // premiu.viajen)


def nivel_premiu(user, n=None):
    """Lista premiu ho fitun: premiu, fitun (lista True/False x5), bele (nakonu), persentu, falta."""
    n = viajen_progresu(user) if n is None else n
    rezultadu = []
    for p in premiu_lista(user):
        f = fitun(n, p)
        rezultadu.append({'premiu': p, 'fitun': f, 'fitun_lista': [True] * f + [False] * (FITUN_KADA_PREMIU - f),
                          'bele': n >= p.viajen, 'persentu': min(100, int(n * 100 / max(p.viajen, 1))),
                          'falta': max(0, p.viajen - n)})
    return rezultadu


def premiu_hau(user):
    """Dadus pájina Premiu: viajen, lista premiu, nakonu_hotu (tenke hili ida), pendente."""
    n = viajen_progresu(user)
    lista = nivel_premiu(user, n)
    return {'viajen': n, 'lista': lista, 'nakonu_hotu': bool(lista) and all(i['bele'] for i in lista),
            'pendente': tb_premiu_hetan.objects.filter(user=user, status='pendente')}


def foti_premiu(user, premiu):
    """Kliente / driver foti premiu (fitun nakonu) -> fitun fila ba mamuk. Retorna (hetan, None) ka (None, xave)."""
    if not koin_ativu():
        return None, 'koin_la_ativu'
    if premiu.status != 'loke' or premiu.ba != koin_ba(user):
        return None, 'koin_premiu_la_iha'
    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)       # klik dala rua la foti premiu rua
        n = viajen_progresu(user)
        if n < premiu.viajen:
            return None, 'premiu_fitun_seidauk'
        hetan = tb_premiu_hetan.objects.create(user=user, premiu=premiu, naran_premiu=premiu.naran, viajen=n)
    return hetan, None


def avisu_pedidu(pedidu):
    """Viajen remata: se fitun premiu ida foin nakonu, haruka notifikasaun ba kliente / driver."""
    if not koin_ativu():
        return
    from Main.lian import tradus
    from Main.push import haruka_push
    for user in (pedidu.kliente, getattr(pedidu.driver, 'user', None)):
        if user is None:
            continue
        n = viajen_progresu(user)
        foun = [p for p in premiu_lista(user) if p.viajen == n]
        if foun:
            haruka_push(user, tradus('premiu_push_titulu'), f"{foun[0].naran}: {tradus('premiu_push_teks')}",
                        'premiu', {'tipu': 'premiu'}, app=koin_ba(user))


def entrega_premiu(hetan, admin):
    """Admin entrega premiu ba kliente / driver."""
    return bool(tb_premiu_hetan.objects.filter(pk=hetan.pk, status='pendente').update(
        status='aprova', data_responde=timezone.now(), responde_husi=admin))


def rejeita_premiu(hetan, admin):
    """Admin rejeita: viajen fila fali ba kliente / driver (fitun mosu fali)."""
    return bool(tb_premiu_hetan.objects.filter(pk=hetan.pk, status='pendente').update(
        status='rejeita', data_responde=timezone.now(), responde_husi=admin))


def rankin_fitun(ba, limite=20):
    """Kliente / driver ho viajen barak liu (husi premiu ikus): [{'user', 'viajen', 'lista' (nivel_premiu)}].
    Admin klik naran -> Foti ona (fitun fila 0) ka Kontinua."""
    hahu = tb_koin_konfig.atual().data_ativa
    q = tb_pedidu.objects.filter(status='remata')
    if hahu:
        q = q.filter(data_remata__gt=hahu)
    if ba == 'driver':
        ids = q.values_list('driver__user', flat=True).distinct()
    else:
        ids = q.values_list('kliente', flat=True).distinct()
    rezultadu = []
    for user in User.objects.filter(pk__in=[i for i in ids if i]).select_related('driver'):
        if koin_ba(user) != ba:
            continue
        n = viajen_progresu(user)
        if n > 0:
            rezultadu.append({'user': user, 'viajen': n, 'lista': nivel_premiu(user, n)})
    rezultadu.sort(key=lambda r: -r['viajen'])
    return rezultadu[:limite]


def foti_premiu_admin(user, premiu, admin):
    """Admin: kliente / driver foti ona premiu (entrega direta) -> fitun fila ba 0."""
    hetan, erro = foti_premiu(user, premiu)
    if hetan:
        entrega_premiu(hetan, admin)
    return hetan, erro
