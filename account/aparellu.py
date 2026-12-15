"""Konfirmasaun login iha browser foun (painel: Admin, Staff, Owner, Driver).

Login ho username + password iha browser ne'ebé seidauk konfirma: sistema haruka email ba na'in konta.
Browser ne'e hein; bainhira na'in klik 'Sin, ha'u mak tama' iha email, login kontinua no browser ne'e
hetan kookie (tinan 2) nune'e la husu tan. Na'in klik 'La'ós ha'u': login bloku.
"""
import logging
import secrets

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from Main.lian import tradus
from .models import tb_aparellu
from .seguransa import PERANGKAT_SEGUNDU, ip_kliente

logger = logging.getLogger(__name__)
SALT = 'aparellu'


def _kookie(user):
    return f'tl_ap_{user.pk}'


def presiza_konfirma(user):
    """Presiza email konfirmasaun? (konfigurasaun ativu no konta iha email)."""
    return bool(settings.LOGIN_KONFIRMA_EMAIL and (user.email or '').strip())


def aparellu_konfia(request, user):
    """True se browser ne'e konfirma ona ba uza-na'in ne'e (kookie asina + rejistu aprova)."""
    nilai = request.COOKIES.get(_kookie(user))
    if not nilai:
        return False
    try:
        token = signing.loads(nilai, salt=SALT, max_age=PERANGKAT_SEGUNDU)
    except signing.BadSignature:
        return False
    aparellu = tb_aparellu.objects.filter(user=user, token=token, status='aprova').first()
    if aparellu is None:
        return False
    aparellu.uza_ikus = timezone.now()
    aparellu.save(update_fields=['uza_ikus'])
    return True


def tau_kookie(response, aparellu):
    response.set_cookie(
        _kookie(aparellu.user), signing.dumps(aparellu.token, salt=SALT), max_age=PERANGKAT_SEGUNDU,
        httponly=True, secure=not settings.DEBUG, samesite='Lax')
    return response


def husu_konfirmasaun(request, user):
    """Kria pedidu konfirmasaun no haruka email ba na'in konta. Retorna aparellu, ka None se email la sai."""
    aparellu = tb_aparellu.objects.create(
        user=user, token=secrets.token_urlsafe(32),
        browser=request.META.get('HTTP_USER_AGENT', '')[:200], ip=ip_kliente(request)[:45])
    link = request.build_absolute_uri(reverse('login_konfirma', args=[aparellu.token]))
    dadus = {
        'naran': user.first_name or user.email,
        'browser': aparellu.naran_browser(),
        'ip': aparellu.ip or '-',
        'oras': timezone.localtime(aparellu.data).strftime('%d/%m/%Y %H:%M'),
        'minutu': settings.APARELLU_KONFIRMA_MINUTU,
    }
    testu = tradus('aparellu_email_isi') % dadus
    html = render_to_string('Konta/email_aparellu.html', {
        'testu': testu.splitlines(), 'link': link,
        'butaun': tradus('aparellu_email_butaun'), 'rodape': tradus('aparellu_email_rodape'),
    })
    try:
        send_mail(
            subject=tradus('aparellu_email_assuntu'),
            message=f"{testu}\n\n{link}\n\n{tradus('aparellu_email_rodape')}\n\nLIMORIDE - Timor-Leste",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html,
        )
    except Exception:
        logger.exception('Falla haruka email konfirmasaun login ba %s', user.email)
        aparellu.delete()
        return None
    return aparellu


def email_subar(email):
    """ex. 'onosio@gmail.com' -> 'on****@gmail.com'."""
    naran, _, domain = (email or '').partition('@')
    return f'{naran[:2]}{"*" * max(2, len(naran) - 2)}@{domain}' if domain else email
