"""Avizu versaun foun ba ema ida-idak: email (ho link download) no notifikasaun telemovel (FCM; mosu mós iha
aplikasaun tuan). Admin klik butaun -> pájina bolu fali-fali, grupu ki'ik (TAMANU) kada dala: server la para.
tb_aplikasaun_avizu rai se mak simu ona: versaun ida = dala ida de'it ba ema ida."""
import logging

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import EmailMultiAlternatives, get_connection
from django.template.loader import render_to_string

from account.models import tb_device
from Main.lian import LIAN_BASE, tradus
from Main.push import haruka_push, push_ativu
from .dadus_test import DRIVER_TEST, KLIENTE_TEST
from .models import tb_aplikasaun_avizu

logger = logging.getLogger(__name__)
TAMANU = 3              # ema kada pedidu HTTP
KUOTA_REZERVA = 30      # email ohin ne'ebé la uza: kodigu login no konfirmasaun presiza
EMAIL_TEST = [KLIENTE_TEST['email'], *(d['email'] for d in DRIVER_TEST.values())]


def email_ativu():
    return 'console' not in settings.EMAIL_BACKEND


def ema_hotu(a, kanal):
    """Konta ativu (la'ós test) ne'ebé bele simu avizu liuhusi kanal ne'e."""
    ema = User.objects.filter(groups__name=a.app.title(), is_active=True).exclude(email__in=EMAIL_TEST)
    if kanal == 'push':
        return ema.filter(pk__in=tb_device.objects.filter(app=a.app).values('user'))
    return ema.exclude(email='')


def seidauk_simu(a, kanal):
    simu = tb_aplikasaun_avizu.objects.filter(aplikasaun=a, versaun=a.versaun, kanal=kanal)
    return ema_hotu(a, kanal).exclude(pk__in=simu.values('user')).order_by('pk')


def hahu_fali(a, kanal):
    """Klik foun: koko fali ba ema ne'ebé falla."""
    tb_aplikasaun_avizu.objects.filter(aplikasaun=a, versaun=a.versaun, kanal=kanal, haruka=False).delete()


def _email(a, user, link, koneksaun):
    """Return kuota email ne'ebé resta ohin (Google Script), ka None se la hatene."""
    testu = [tradus('apl_email_saudasaun', LIAN_BASE) % {'naran': user.first_name or user.email},
             tradus('apl_email_isi', LIAN_BASE) % {'app': a.get_app_display(), 'versaun': a.versaun}]
    if a.mensajem:
        testu.append(f"{tradus('lbl_apl_mensajem', LIAN_BASE)}: {a.mensajem}")
    testu.append(tradus('apl_email_oinsa', LIAN_BASE))
    rodape = tradus('apl_email_rodape', LIAN_BASE)
    m = EmailMultiAlternatives(f"{a.get_app_display()} {a.versaun}: {tradus('apl_update_titulu', LIAN_BASE)}",
                               '\n\n'.join([*testu, link, rodape, 'LIMORIDE - Timor-Leste']),
                               settings.DEFAULT_FROM_EMAIL, [user.email], connection=koneksaun)
    m.attach_alternative(render_to_string('Konta/email_aparellu.html', {
        'testu': testu, 'link': link, 'butaun': tradus('apl_download_butaun', LIAN_BASE), 'rodape': rodape}), 'text/html')
    m.send()
    return getattr(koneksaun, 'rezultadu_ikus', {}).get('resta')


def haruka_grupu(a, kanal, link):
    """Haruka ba ema TAMANU tuir mai. Return {'haruka', 'falla', 'resta', 'para'}; para = razaun atu para."""
    haruka = falla = 0
    para = ''
    if kanal == 'push' and not push_ativu():
        para = tradus('apl_push_taka')
    elif kanal == 'email' and not email_ativu():
        para = tradus('apl_email_taka')
    koneksaun = get_connection() if kanal == 'email' and not para else None
    for user in [] if para else list(seidauk_simu(a, kanal)[:TAMANU]):
        # Rai uluk: klik dala rua / rede kotu la haruka dala rua
        avizu, foun = tb_aplikasaun_avizu.objects.get_or_create(aplikasaun=a, user=user, versaun=a.versaun, kanal=kanal)
        if not foun:
            continue
        kuota = None
        if kanal == 'push':
            haruka_push(user, tradus('apl_update_titulu', LIAN_BASE),
                        tradus('apl_push_teks', LIAN_BASE) % {'versaun': a.versaun, 'link': link},
                        'aplikasaun', {'tipu': 'aplikasaun'}, app=a.app)
        else:
            try:
                kuota = _email(a, user, link, koneksaun)
            except Exception:
                logger.exception('Falla haruka email update ba %s', user.email)
                falla += 1
                continue
        avizu.haruka = True
        avizu.save(update_fields=['haruka'])
        haruka += 1
        if kuota is not None and kuota <= KUOTA_REZERVA:
            para = tradus('apl_kuota_hotu')
            break
    if falla and not haruka and not para:       # hotu falla: konfigurasaun / rede sala, la kontinua
        para = tradus('apl_haruka_falla')
    return {'haruka': haruka, 'falla': falla, 'resta': seidauk_simu(a, kanal).count(), 'para': para}
