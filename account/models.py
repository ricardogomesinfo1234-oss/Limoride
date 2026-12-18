import hashlib
import hmac
import math
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from .seguransa import ip_kliente


class tb_log(models.Model):
    """Rejistu aktividade importante (login, troka konta, aprova driver...). Superadmin de'it mak haree."""
    user = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='log', verbose_name='Uza-na\'in')
    naran_user = models.CharField(max_length=150, blank=True, verbose_name='Naran/Email')
    aksaun = models.CharField(max_length=30, verbose_name='Aksaun')
    deskrisaun = models.CharField(max_length=250, blank=True, verbose_name='Deskrisaun')
    zona = models.CharField(max_length=10, blank=True, verbose_name='Zona')
    ip = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP')
    data = models.DateTimeField(auto_now_add=True, verbose_name='Data')

    class Meta:
        ordering = ['-id']
        indexes = [models.Index(fields=['data'], name='log_data_idx')]   # filtru log tuir data

    def __str__(self):
        return f'{self.aksaun} - {self.naran_user}'

    @classmethod
    def rai(cls, request, aksaun, deskrisaun='', user=None, naran=''):
        """Rai log. user = ema ne'ebé halo (default request.user); naran = fallback ba login sala."""
        user = user or (request.user if request.user.is_authenticated else None)
        return cls.objects.create(
            user=user,
            naran_user=(naran or (user.email or user.username if user else ''))[:150],
            aksaun=aksaun, deskrisaun=deskrisaun[:250],
            zona=getattr(request, 'zona', ''),
            ip=ip_kliente(request) or None)


class tb_notifikasaun_staff(models.Model):
    """Notifikasaun iha painel. jenis 'kliente' = kliente foun rejistu (staff hotu haree);
    jenis 'driver' = Staff rejistu driver, hein aprovasaun (Superadmin no Admin de'it haree). Lee-ona kada uza-na'in."""
    JENIS = [('kliente', 'Kliente foun'), ('driver', 'Driver hein aprovasaun'), ('kodigu', 'Kliente haruka kodigu fali')]
    jenis = models.CharField(max_length=10, choices=JENIS, default='kliente')
    kliente = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE, related_name='notif_staff')
    driver_id = models.PositiveIntegerField(null=True, blank=True)   # pk tb_driver (la FK: app seluk)
    naran = models.CharField(max_length=150, blank=True)
    email = models.CharField(max_length=254, blank=True)
    data = models.DateTimeField(auto_now_add=True)
    lee_husi = models.ManyToManyField(User, blank=True, related_name='notif_lee')

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'{self.jenis} {self.email or (self.kliente.email if self.kliente_id else "")}'


def _hash(user_id, kodigu):
    return hashlib.sha256(f'{settings.SECRET_KEY}:{user_id}:{kodigu}'.encode()).hexdigest()


class tb_kodigu(models.Model):
    """Kodigu konfirmasaun (6 dígitu) ne'ebé haruka ba email kliente. Rai hash de'it."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='kodigu')
    hash_kodigu = models.CharField(max_length=64)
    data_kria = models.DateTimeField(auto_now_add=True)
    data_hotu = models.DateTimeField()
    tentativa = models.PositiveSmallIntegerField(default=0)
    uza_ona = models.BooleanField(default=False)
    # Kodigu klaru: ba painel haree (settings.KODIGU_HATUDU_PAINEL). Hamoos bainhira uza/troka.
    kodigu_klaru = models.CharField(max_length=6, blank=True, default='')

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'Kodigu {self.user.email}'

    @classmethod
    def kria(cls, user):
        """Kria kodigu foun (kodigu antigu sai invalidu) no fila kodigu mamuk ba email."""
        kodigu = f'{secrets.randbelow(10 ** 6):06d}'
        cls.objects.filter(user=user, uza_ona=False).update(uza_ona=True, kodigu_klaru='')
        cls.objects.create(
            user=user, hash_kodigu=_hash(user.pk, kodigu),
            kodigu_klaru=kodigu if settings.KODIGU_HATUDU_PAINEL else '',
            data_hotu=timezone.now() + timedelta(minutes=settings.KODIGU_VALIDU_MINUTU))
        return kodigu

    @classmethod
    def sei_espera(cls, user):
        """Segundu ne'ebé sei tenke hein molok bele haruka kodigu foun (0 = bele)."""
        ikus = cls.objects.filter(user=user).first()
        if not ikus:
            return 0
        liu = (timezone.now() - ikus.data_kria).total_seconds()
        return max(0, int(settings.KODIGU_ESPERA_SEGUNDU - liu))

    @classmethod
    def segundu_sei(cls, user):
        """Segundu ne'ebé kodigu ativu sei validu (0 = la iha kodigu ativu ka hotu ona)."""
        ativu = cls.objects.filter(user=user, uza_ona=False, data_hotu__gt=timezone.now()).first()
        return math.ceil((ativu.data_hotu - timezone.now()).total_seconds()) if ativu else 0

    @classmethod
    def verifika(cls, user, kodigu):
        """True se kodigu loos. Limite tentativa; kodigu uza dala ida de'it."""
        ativu = cls.objects.filter(user=user, uza_ona=False, data_hotu__gt=timezone.now()).first()
        if not ativu or ativu.tentativa >= settings.KODIGU_TENTATIVA_MAKS:
            return False
        ativu.tentativa += 1
        loos = hmac.compare_digest(ativu.hash_kodigu, _hash(user.pk, kodigu.strip()))
        if loos:
            ativu.uza_ona = True
            ativu.kodigu_klaru = ''
        ativu.save(update_fields=['tentativa', 'uza_ona', 'kodigu_klaru'])
        return loos

    @classmethod
    def ativu_klaru(cls, user_ids):
        """{user_id: kodigu klaru} ba kodigu ne'ebé sei validu (ba painel). Mamuk se opsaun la ativa."""
        if not settings.KODIGU_HATUDU_PAINEL:
            return {}
        sira = cls.objects.filter(
            user_id__in=user_ids, uza_ona=False, data_hotu__gt=timezone.now()).exclude(kodigu_klaru='')
        return {k.user_id: k.kodigu_klaru for k in sira.order_by('id')}


class tb_kliente(models.Model):
    """Dadus telefone kliente: nasaun (kodigu telefone) + numeru."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='kliente_perfil', verbose_name='Kliente')
    nasaun = models.CharField(max_length=60, blank=True, default='', verbose_name='Nasaun')
    kodigu_nasaun = models.CharField(max_length=8, blank=True, default='', verbose_name='Kodigu Nasaun')
    numeru_telefone = models.CharField(max_length=20, blank=True, default='', verbose_name='Numeru Telefone')

    class Meta:
        verbose_name = 'Kliente'
        verbose_name_plural = 'Kliente'

    def __str__(self):
        return f'{self.user.email} {self.kodigu_nasaun}{self.numeru_telefone}'

    @property
    def telefone_kompletu(self):
        return f'{self.kodigu_nasaun}{self.numeru_telefone}'


# Nada (soru) notifikasaun: kliente no driver hili rasik. Soru halo iha browser (static/js/mapa.js NADA).
NADA_LISTA = [
    ('klasiku', 'Klásiku'),
    ('sinu', 'Sinu'),
    ('marimba', 'Marimba'),
    ('alarme', 'Alarme'),
    ('kmaan', 'Kmaan'),
    ('dijital', 'Dijitál'),
    ('la_iha', "La iha soru (getar de'it)"),
]


class tb_nada(models.Model):
    """Nada notifikasaun ne'ebé uza-na'in hili. Rai iha server: login/online fali, nada sei hanesan."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='nada', verbose_name="Uza-na'in")
    nada_pedidu = models.CharField(
        max_length=10, choices=NADA_LISTA, default='klasiku', verbose_name='Nada Pedidu / Notifikasaun')
    nada_chat = models.CharField(max_length=10, choices=NADA_LISTA, default='sinu', verbose_name='Nada Mensajem Chat')

    def __str__(self):
        return f'{self.user.username} | {self.nada_pedidu} | {self.nada_chat}'


class tb_device(models.Model):
    """Telemovel ho aplikasaun LIMORIDE (Flutter): token Firebase (FCM) atu haruka notifikasaun
    (pedidu foun, chat, status) maske aplikasaun taka."""
    PLATFORMA = [('android', 'Android'), ('ios', 'iOS')]
    APP = [('kliente', 'LIMORIDE Kliente'), ('driver', 'LIMORIDE Driver')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='device', verbose_name="Uza-na'in")
    token = models.CharField(max_length=255, unique=True, verbose_name='Token FCM')
    platforma = models.CharField(max_length=7, choices=PLATFORMA, default='android', verbose_name='Platforma')
    app = models.CharField(max_length=7, choices=APP, default='kliente', verbose_name='Aplikasaun')
    data = models.DateTimeField(auto_now=True, verbose_name='Data Atualiza')

    class Meta:
        verbose_name = 'Telemovel'
        verbose_name_plural = 'Telemovel'

    def __str__(self):
        return f'{self.user.username} | {self.app} | {self.platforma}'


class tb_aparellu(models.Model):
    """Browser / aparellu ne'ebé uza-na'in konfirma ona liuhusi email. Login ho username + password iha browser
    foun: sistema haruka email ba na'in konta; login kontinua de'it bainhira na'in klik 'Sin, ha'u'."""
    STATUS = [('hein', 'Hein Konfirmasaun'), ('aprova', 'Aprova'), ('rejeita', 'Rejeita')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='aparellu', verbose_name="Uza-na'in")
    token = models.CharField(max_length=64, unique=True, verbose_name='Token')
    status = models.CharField(max_length=7, choices=STATUS, default='hein', verbose_name='Status')
    browser = models.CharField(max_length=200, blank=True, verbose_name='Browser')
    ip = models.CharField(max_length=45, blank=True, verbose_name='IP')
    data = models.DateTimeField(auto_now_add=True, verbose_name='Data Husu')
    data_konfirma = models.DateTimeField(null=True, blank=True, verbose_name='Data Konfirma')
    uza_ikus = models.DateTimeField(null=True, blank=True, verbose_name='Uza Ikus')

    class Meta:
        ordering = ['-id']
        verbose_name = 'Aparellu'

    def __str__(self):
        return f'{self.user} | {self.naran_browser()} | {self.status}'

    def naran_browser(self):
        """Naran badak: ex. 'Chrome iha Windows'."""
        ua = self.browser or ''
        naran = next((n for k, n in (('Edg/', 'Edge'), ('OPR/', 'Opera'), ('Firefox/', 'Firefox'),
                                     ('Chrome/', 'Chrome'), ('Safari/', 'Safari')) if k in ua), 'Browser')
        sistema = next((n for k, n in (('Android', 'Android'), ('iPhone', 'iPhone'), ('iPad', 'iPad'),
                                       ('Windows', 'Windows'), ('Mac OS', 'Mac'), ('Linux', 'Linux')) if k in ua), '')
        return f'{naran} iha {sistema}' if sistema else naran

    def liu_tempu(self):
        return timezone.now() > self.data + timedelta(minutes=settings.APARELLU_KONFIRMA_MINUTU)
