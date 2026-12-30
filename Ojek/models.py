import os
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.utils.deconstruct import deconstructible

from .lokasaun import sentru_area

@deconstructible
class DalanAleatoriu:
    """upload_to ho naran file aleatóriu (uuid) iha folder ne'e: naran file orijinál (ex. 'SIM-Budi.jpg')
    la sai, no ema la bele adivinha URL dokumentu."""
    def __init__(self, folder):
        self.folder = folder

    def __call__(self, instance, naran):
        ext = naran.rsplit('.', 1)[-1].lower()[:5] if '.' in naran else 'bin'
        return f'{self.folder}{uuid.uuid4().hex}.{ext}'

    def __eq__(self, other):
        return isinstance(other, DalanAleatoriu) and other.folder == self.folder


STATUS_DRIVER = [
    ('aktivu', 'Aktivu'),
    ('la_aktivu', 'La Aktivu'),
    ('moras', 'Moras'),
    ('antar', 'Antar Pasajeiru'),
    ('halangan', 'Halangan Seluk'),
]

# Pedidu ne'ebé sei la'o (ojek okupadu) no kór pontu ojek iha mapa tuir estadu
PEDIDU_LA_O = ['pendente', 'simu', 'kaer']
WARNA_ESTADU = {
    'bebas': '#22c55e',      # hijau: ativu, seidauk iha pedidu
    'order': '#facc15',      # kuning: kliente order ona / antar pasajeiru
    'la_aktivu': '#9ca3af',  # kinur
    'moras': '#ef4444',      # mean
    'halangan': '#f97316',   # laranja
}

# Driver ojek (motor) ka taksi (mobil): kendaraan iha pontu no SIM hanesan
JENIS_KENDARAAN = [
    ('ojek', 'Motor (Online)'),
    ('taksi', 'Kareta Privado (Online)'),
]

# Motor: boot (motor boot) ka kiik (motor kiik) - tarifa la hanesan (Superadmin / Admin hili iha formuláriu driver)
TIPU_MOTOR = [
    ('kiik', 'Motor Kiik'),
    ('boot', 'Motor Boot'),
]

# Kategoria tarifa KM (Admin hatama tabela ida kada kategoria). 'ojek' = Motor Kiik (tabela tuan)
KATEGORIA_TARIFA = [
    ('ojek_boot', 'Motor Boot'),
    ('ojek', 'Motor Kiik'),
    ('taksi', 'Kareta'),
]


def kategoria_tarifa(jenis_kendaraan, tipu_motor=''):
    """Kategoria tarifa husi jenis kendaraan + tipu motor: taksi / ojek_boot / ojek (motor kiik)."""
    if jenis_kendaraan == 'taksi':
        return 'taksi'
    return 'ojek_boot' if tipu_motor == 'boot' else 'ojek'


TIPU_VIAJEN = [
    ('ba_deit', "Ba de'it (antar ba destinu)"),
    ('ba_fila', 'Ba no Fila (pulang-pergi)'),
]

STATUS_PEDIDU = [
    ('pendente', 'Hein Simu'),
    ('simu', 'Simu - Ba Foti'),
    ('kaer', 'Pasajeiru Kaer Ona'),
    ('remata', 'Remata'),
    ('rejeita', 'Rejeita'),
    ('kansela', 'Kansela'),
]

# Razaun kansela (testu 4 lian iha Main/disionariu.py: 'razaun_<kódigu>')
KANSELA_HUSI = [('kliente', 'Kliente'), ('driver', 'Driver')]
KANSELA_RAZAUN = [
    ('muda_planu', 'Muda planu'),
    ('hein_kleur', 'Hein kleur liu'),
    ('sala_fatin', 'Sala fatin / destinu'),
    ('hetan_seluk', 'Hetan transporte seluk'),
    ('halangan', 'Iha halangan'),
    ('motor_aat', 'Veíkulu aat'),
    ('moras', 'Moras'),
    ('dook', 'Dook liu / dalan taka'),
    ('seluk', 'Seluk'),
]
RAZAUN_KLIENTE = ['halangan', 'muda_planu', 'hein_kleur', 'sala_fatin', 'hetan_seluk', 'seluk']
RAZAUN_DRIVER = ['halangan', 'motor_aat', 'moras', 'dook', 'seluk']


class tb_driver(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='driver')
    naran_kompletu = models.CharField(max_length=60, verbose_name='Naran Kompletu')
    data_moris = models.DateField(verbose_name='Data Moris')
    sexu = models.CharField(
        max_length=4, choices=[('Mane', 'Mane'), ('Feto', 'Feto')], default='Mane', verbose_name='Seksu')
    # Lokasaun tuir ID husi tabela lokasaun (admin jere iha menu Lokasaun)
    municipiu = models.ForeignKey(
        'tb_munisipiu', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='drivers', verbose_name='Munisípiu')
    postu = models.ForeignKey(
        'tb_postu', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='drivers', verbose_name='Postu Administrativu')
    suku = models.ForeignKey(
        'tb_suku', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='drivers', verbose_name='Suku')
    aldeia = models.ForeignKey(
        'tb_aldeia', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='drivers', verbose_name='Aldeia')
    hela_fatin = models.CharField(max_length=100, verbose_name='Hela Fatin Agora')
    email = models.EmailField(unique=True, verbose_name='Email')
    numeru_telefone = models.CharField(max_length=20, verbose_name='Numeru Telefone')

    jenis_kendaraan = models.CharField(
        max_length=6, choices=JENIS_KENDARAAN, default='ojek', verbose_name='Jenis Kendaraan')
    # Motor de'it: Motor Boot ka Motor Kiik (tarifa tuir tipu); Superadmin / Admin mak hili
    tipu_motor = models.CharField(max_length=4, choices=TIPU_MOTOR, default='kiik', verbose_name='Tipu Motor')
    # Modu selu ba aplikasi: Depozitu (selu uluk, saldo hotu = bloku) ka Setor (selu depois viajen;
    # folin loron ida tenke setor molok loron tuir mai, se lae bloku). Admin mak hili kada driver.
    modu_selu = models.CharField(
        max_length=8, choices=[('depozitu', 'Depozitu'), ('setor', 'Setor')], default='depozitu',
        verbose_name='Modu Selu')
    merek_motor = models.CharField(max_length=30, verbose_name='Merek Motor')
    naran_motor = models.CharField(max_length=30, verbose_name='Naran Motor')
    plat_motor = models.CharField(max_length=15, unique=True, verbose_name='Plat Motor')
    tipu_sim = models.CharField(max_length=2, choices=[('A1', 'A1'), ('A2', 'A2')], verbose_name='SIM Motor')
    # Numeru SIM la'o iha form (hasai ona). Null = la iha; unique la konflitu ba null
    numeru_sim = models.CharField(max_length=30, unique=True, null=True, blank=True, verbose_name='Numeru SIM')

    foto_driver = models.ImageField(upload_to=DalanAleatoriu('driver/foto/'), verbose_name='Foto Driver')
    foto_motor = models.ImageField(upload_to=DalanAleatoriu('driver/motor/'), null=True, blank=True, verbose_name='Foto Motor')
    foto_sim = models.ImageField(upload_to=DalanAleatoriu('driver/sim/'), null=True, blank=True, verbose_name='Foto SIM')
    dokumentu_motor = models.FileField(
        upload_to=DalanAleatoriu('driver/dokumentu/'), null=True, blank=True, verbose_name='Dokumentu Motor',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])])

    # Taksi (Mobil): dadus kareta. Uza de'it bainhira jenis_kendaraan = 'taksi'
    merek_kareta = models.CharField(max_length=30, blank=True, default='', verbose_name='Marka Kareta')
    naran_dono_kareta = models.CharField(
        max_length=60, blank=True, default='', verbose_name='Naran iha Dokumentu Kareta')
    foto_kareta = models.ImageField(upload_to=DalanAleatoriu('driver/kareta/'), null=True, blank=True, verbose_name='Foto Kareta')
    dokumentu_kareta = models.FileField(
        upload_to=DalanAleatoriu('driver/dokumentu_kareta/'), null=True, blank=True, verbose_name='Dokumentu Kareta (STNK)',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])])
    kadeira_kareta = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Kadeira')

    status = models.CharField(max_length=10, choices=STATUS_DRIVER, default='la_aktivu', verbose_name='Status')
    deskrisaun_halangan = models.TextField(blank=True, verbose_name='Deskrisaun Halangan')

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    lokasaun_data = models.DateTimeField(null=True, blank=True)
    kor = models.CharField(max_length=7, default='#e6194b', verbose_name='Kór iha Mapa')
    data_registu = models.DateField(auto_now_add=True, verbose_name='Data Registu')
    # Password husi admin (foun ka reset): driver tenke troka molok uza menu/butaun (Main/middleware.py)
    troka_password = models.BooleanField(default=True, verbose_name='Tenke Troka Password')

    class Meta:
        # Index: buka driver online / lokasaun foun lalais (mapa kliente)
        indexes = [models.Index(fields=['status', 'lokasaun_data'], name='driver_status_lok_idx')]

    def __str__(self):
        return self.naran_kompletu

    @property
    def iha_lokasaun(self):
        return self.latitude is not None and self.longitude is not None

    @property
    def lokasaun_nomes(self):
        """Naran munisipiu, postu no suku (tekstu) ba mapa no lista. '' se seidauk hili."""
        return (
            self.municipiu.nome if self.municipiu else '',
            self.postu.nome if self.postu else '',
            self.suku.nome if self.suku else '',
        )

    @property
    def area_mapa(self):
        """Fatin PERKIRAAN iha mapa (lat, lng) tuir alamat rejistu, ba ojek ne'ebé seidauk iha GPS.
        Ho deslokasaun ki'ik ne'ebé la hanesan kada ojek, nune'e pontu la tuun malu."""
        mun, postu, suku = self.lokasaun_nomes
        lat, lng = sentru_area(mun, postu, suku)
        return [round(lat + ((self.pk * 37) % 11 - 5) * 0.0008, 6), round(lng + ((self.pk * 53) % 11 - 5) * 0.0008, 6)]

    @property
    def iha_order(self):
        """Iha pedidu ne'ebé sei la'o (pendente/simu/kaer). 'ada_order' = anotasaun husi mapa_json (la N+1)."""
        ada = getattr(self, 'ada_order', None)
        if ada is None:
            ada = self.pedidu.filter(status__in=PEDIDU_LA_O).exists()
        return ada

    @property
    def kategoria(self):
        """Kategoria tarifa: ojek_boot / ojek (motor kiik) / taksi."""
        return kategoria_tarifa(self.jenis_kendaraan, self.tipu_motor)

    @property
    def bele_bokin(self):
        # Ojek ho pedidu ativu (kuning) la bele bokin husi kliente seluk
        return self.status == 'aktivu' and self.iha_lokasaun and not self.iha_order

    @property
    def estadu_mapa(self):
        """Estadu ba kór iha mapa: bebas (hijau), order (kuning), la_aktivu (kinur), moras (mean), halangan (laranja)."""
        if self.status in ('la_aktivu', 'moras', 'halangan'):
            return self.status
        return 'order' if (self.status == 'antar' or self.iha_order) else 'bebas'

    @property
    def warna_mapa(self):
        return WARNA_ESTADU[self.estadu_mapa]


class tb_kareta_taksi(models.Model):
    """Kareta tambahan ba taksi (kareta #2, #3, ...). Kareta ida dahuluk hela iha tb_driver."""
    driver = models.ForeignKey(
        tb_driver, on_delete=models.CASCADE, related_name='kareta_tambahan', verbose_name='Driver')
    numero = models.PositiveSmallIntegerField(verbose_name='Numeru Kareta')
    merek_kareta = models.CharField(max_length=30, verbose_name='Marka Kareta')
    kadeira = models.PositiveSmallIntegerField(verbose_name='Kadeira')
    plat_kareta = models.CharField(max_length=15, unique=True, verbose_name='Plat Kareta')
    naran_dono = models.CharField(max_length=60, verbose_name='Naran iha Dokumentu Kareta')
    foto_kareta = models.ImageField(upload_to=DalanAleatoriu('driver/kareta/'), null=True, blank=True, verbose_name='Foto Kareta')
    dokumentu_kareta = models.FileField(
        upload_to=DalanAleatoriu('driver/dokumentu_kareta/'), verbose_name='Dokumentu Kareta (STNK)',
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png'])])

    class Meta:
        ordering = ['numero']
        unique_together = [('driver', 'numero')]

    def __str__(self):
        return f'{self.driver} | #{self.numero} | {self.plat_kareta}'


# ---------- Lokasaun administrativu (admin jere iha Lokasaun) ----------
class tb_munisipiu(models.Model):
    nome = models.CharField(max_length=60, unique=True, verbose_name='Munisípiu')

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome


class tb_staff_munisipiu(models.Model):
    """Staff ida kaer munisípiu ida: login haree / jere driver, depozitu, mapa no relatoriu munisípiu ne'e de'it.
    Superadmin / Admin / Owner: la iha limite (haree hotu)."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_munisipiu',
                                verbose_name="Uza-na'in")
    munisipiu = models.ForeignKey(tb_munisipiu, on_delete=models.CASCADE, related_name='staff',
                                  verbose_name='Munisípiu')

    def __str__(self):
        return f'{self.user} - {self.munisipiu}'


class tb_postu(models.Model):
    munisipiu = models.ForeignKey(tb_munisipiu, on_delete=models.CASCADE, related_name='postu')
    nome = models.CharField(max_length=60, verbose_name='Postu Administrativu')

    class Meta:
        ordering = ['nome']
        unique_together = [('munisipiu', 'nome')]

    def __str__(self):
        return f'{self.nome} ({self.munisipiu})'


class tb_suku(models.Model):
    postu = models.ForeignKey(tb_postu, on_delete=models.CASCADE, related_name='suku')
    nome = models.CharField(max_length=60, verbose_name='Suku')

    class Meta:
        ordering = ['nome']
        unique_together = [('postu', 'nome')]

    def __str__(self):
        return f'{self.nome} ({self.postu.nome})'


class tb_aldeia(models.Model):
    suku = models.ForeignKey(tb_suku, on_delete=models.CASCADE, related_name='aldeia')
    nome = models.CharField(max_length=60, verbose_name='Aldeia')

    class Meta:
        ordering = ['nome']
        unique_together = [('suku', 'nome')]

    def __str__(self):
        return f'{self.nome} ({self.suku.nome})'


def lokasaun_dadus():
    """Estrutura ba form driver (JS), ho ID:
    [{id, nome, postu: [{id, nome, suku: [{id, nome, aldeia: [{id, nome}]}]}]}]"""
    return [
        {
            'id': mun.pk, 'nome': mun.nome,
            'postu': [{
                'id': postu.pk, 'nome': postu.nome,
                'suku': [{
                    'id': suku.pk, 'nome': suku.nome,
                    'aldeia': [{'id': a.pk, 'nome': a.nome} for a in suku.aldeia.all()],
                } for suku in postu.suku.all()],
            } for postu in mun.postu.all()],
        }
        for mun in tb_munisipiu.objects.prefetch_related('postu__suku__aldeia')
    ]


class tb_pedidu(models.Model):
    kliente = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pedidu')
    driver = models.ForeignKey(tb_driver, on_delete=models.CASCADE, related_name='pedidu')
    foti_lat = models.FloatField(verbose_name='Latitude Fatin Foti')
    foti_lng = models.FloatField(verbose_name='Longitude Fatin Foti')
    destinu_lat = models.FloatField(verbose_name='Latitude Destinu')
    destinu_lng = models.FloatField(verbose_name='Longitude Destinu')
    destinu_deskrisaun = models.CharField(max_length=100, blank=True, verbose_name='Destinu')
    # Patokan (marka) ba driver: "kios azul nia oin, besik igreja" (kliente hakerek, opsionál)
    patokan = models.CharField(max_length=150, blank=True, verbose_name='Patokan ba Driver')
    tipu_viajen = models.CharField(max_length=7, choices=TIPU_VIAJEN, default='ba_deit', verbose_name='Tipu Viajen')
    distansia_km = models.DecimalField(max_digits=6, decimal_places=2, verbose_name='Distansia ba (km)')
    distansia_total_km = models.DecimalField(
        max_digits=7, decimal_places=2, default=0, verbose_name='Distansia Total (km)')
    tarifa = models.DecimalField(max_digits=8, decimal_places=2, verbose_name='Tarifa (USD)')
    status = models.CharField(max_length=10, choices=STATUS_PEDIDU, default='pendente')
    data_pedidu = models.DateTimeField(auto_now_add=True)
    data_remata = models.DateTimeField(null=True, blank=True)
    # Taksi: kareta ne'ebé kliente hili (1 = kareta utama, 2.. = kareta tambahan). Null = ojek motor.
    kareta_numero = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Kareta Hili')
    # Driver rejeita: pedidu pasa ba driver seluk (pedidu foun). Kliente nia pájina tuir automátiku.
    pedidu_foun = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='Pasa ba Pedidu')
    # Kansela: se mak kansela, razaun (hili husi menu) no deskrisaun badak
    kansela_husi = models.CharField(max_length=7, choices=KANSELA_HUSI, blank=True, verbose_name='Kansela husi')
    kansela_razaun = models.CharField(max_length=12, choices=KANSELA_RAZAUN, blank=True, verbose_name='Razaun Kansela')
    kansela_deskrisaun = models.CharField(max_length=200, blank=True, verbose_name='Deskrisaun Kansela')
    data_kansela = models.DateTimeField(null=True, blank=True, verbose_name='Data Kansela')
    # Multa kansela (depois driver simu): driver = kurangu kedas husi depozitu; kliente = deve, selu iha pedidu tuir mai
    multa = models.DecimalField(max_digits=6, decimal_places=2, default=0, verbose_name='Multa Kansela (USD)')
    multa_lunas = models.BooleanField(default=False, verbose_name='Multa Lunas')
    multa_selu_iha = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='multa_tuan',
        verbose_name='Multa Selu iha Pedidu')
    data_lunas = models.DateTimeField(null=True, blank=True, verbose_name='Data Lunas')
    # Driver to'o ona fatin foti kliente (GPS, liu metru TO_O_METRU): status "to'o ona, prontu antar kliente"
    data_to_o = models.DateTimeField(null=True, blank=True, verbose_name="Data Driver To'o Fatin Foti")

    class Meta:
        ordering = ['-id']
        # Index: relatóriu (status + data), pedidu driver / kliente ativu, lista tuir data
        indexes = [
            models.Index(fields=['status', 'data_remata'], name='pedidu_status_remata_idx'),
            models.Index(fields=['driver', 'status'], name='pedidu_driver_status_idx'),
            models.Index(fields=['kliente', 'status'], name='pedidu_kliente_status_idx'),
            models.Index(fields=['data_pedidu'], name='pedidu_data_idx'),
        ]

    def __str__(self):
        return f'Pedidu #{self.pk} - {self.kliente.username}'

    @property
    def teks_kansela(self):
        """'Razaun - deskrisaun' tuir lian ne'ebé hili (mamuk se la kansela ho razaun)."""
        from Main.lian import tradus
        if not self.kansela_razaun:
            return ''
        teks = tradus(f'razaun_{self.kansela_razaun}')
        return f'{teks} - {self.kansela_deskrisaun}' if self.kansela_deskrisaun else teks

    @property
    def plat_hili(self):
        """Plat veíkulu ne'ebé kliente hili (kareta #2.. husi kareta tambahan)."""
        if self.kareta_numero and self.kareta_numero > 1:
            kareta = self.driver.kareta_tambahan.filter(numero=self.kareta_numero).first()
            if kareta:
                return kareta.plat_kareta
        return self.driver.plat_motor

    @property
    def ativu(self):
        return self.status in ('pendente', 'simu', 'kaer')

    @property
    def google_maps_destinu(self):
        return f'https://www.google.com/maps/search/?api=1&query={self.destinu_lat},{self.destinu_lng}'

    @property
    def google_maps_foti(self):
        return f'https://www.google.com/maps/search/?api=1&query={self.foti_lat},{self.foti_lng}'


TIPU_MENSAJEM = [('teks', 'Teks'), ('audio', 'Voz'), ('foto', 'Foto')]
MENSAJEM_HUSI = [('kliente', 'Kliente'), ('driver', 'Driver')]


class _ChatStorage(FileSystemStorage):
    """Folder privadu chat: lee settings.CHAT_ROOT bainhira uza (la'ós dala ida de'it), nune'e tes bele troka."""
    @property
    def base_location(self):
        return str(settings.CHAT_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)


CHAT_STORAGE = _ChatStorage()


def _chat_storage():
    """Foto/voz chat iha folder privadu (settings.CHAT_ROOT), la'ós iha /media/ públiku."""
    return CHAT_STORAGE


def _chat_dalan(instance, naran):
    """Naran file aleatóriu (la bele adivinha): <pedidu>/<uuid>.<ext>."""
    ext = naran.rsplit('.', 1)[-1].lower() if '.' in naran else 'bin'
    return f'{instance.pedidu_id}/{uuid.uuid4().hex}.{ext}'


STATUS_FATIN = [('loke', 'Loke'), ('taka', 'Taka')]


class tb_fatin(models.Model):
    """Fatin LIMORIDE (Admin hatama): merkadu, kampus, ospitál, otél... ho koordenada loos.
    Kliente buka naran: fatin ne'e mosu uluk, molok rezultadu OpenStreetMap."""
    naran = models.CharField(max_length=100, unique=True, verbose_name='Naran Fatin')
    naran_seluk = models.CharField(max_length=200, blank=True, verbose_name='Naran Seluk')
    patokan = models.CharField(max_length=150, blank=True, verbose_name='Patokan')
    latitude = models.FloatField(verbose_name='Latitude')
    longitude = models.FloatField(verbose_name='Longitude')
    status = models.CharField(max_length=4, choices=STATUS_FATIN, default='loke', verbose_name='Status')

    class Meta:
        ordering = ['naran']
        verbose_name = 'Fatin'

    def __str__(self):
        return self.naran


class tb_mensajem(models.Model):
    """Chat entre kliente no driver ba pedidu ida: teks, voz (audio) ka foto."""
    pedidu = models.ForeignKey(tb_pedidu, on_delete=models.CASCADE, related_name='mensajem', verbose_name='Pedidu')
    husi = models.CharField(max_length=7, choices=MENSAJEM_HUSI, verbose_name='Husi')
    tipu = models.CharField(max_length=5, choices=TIPU_MENSAJEM, default='teks', verbose_name='Tipu')
    teks = models.CharField(max_length=500, blank=True, verbose_name='Testu')
    arkivu = models.FileField(storage=_chat_storage, upload_to=_chat_dalan, blank=True, verbose_name='Arkivu (Foto/Voz)')
    duru = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Duru Voz (segundu)')
    lee_ona = models.BooleanField(default=False, verbose_name='Lee Ona')
    # Hamoos: 'ba ha'u' = subar ba parte ida de'it; 'ba hotu' = testu/arkivu lakon, rua hotu haree "mensajem hamoos ona"
    subar_kliente = models.BooleanField(default=False, verbose_name='Kliente Hamoos (ba nia de\'it)')
    subar_driver = models.BooleanField(default=False, verbose_name='Driver Hamoos (ba nia de\'it)')
    hamoos_hotu = models.BooleanField(default=False, verbose_name='Hamoos ba Hotu')
    data = models.DateTimeField(auto_now_add=True, verbose_name='Data')

    class Meta:
        ordering = ['id']
        indexes = [models.Index(fields=['pedidu', 'lee_ona'], name='mensajem_lee_idx')]   # chat seidauk lee

    def __str__(self):
        return f'Pedidu #{self.pedidu_id} | {self.husi} | {self.tipu}'


class tb_tempu_simu(models.Model):
    """Tempu driver tenke simu pedidu (minutu). Liu tempu: kansela automatiku no pasa ba driver besik seluk.
    Admin mak hatama (rejistu ida de'it)."""
    minutu = models.PositiveSmallIntegerField(default=2, verbose_name='Minutu Driver Tenke Simu')

    def __str__(self):
        return f'Tempu simu pedidu: minutu {self.minutu}'

    @classmethod
    def atual(cls):
        return cls.objects.get_or_create(pk=1)[0]


class tb_kontaktu(models.Model):
    """Kontaktu LIMORIDE iha website (topbar / rodapé landing page). Admin mak hatama (rejistu ida de'it)."""
    telefone = models.CharField(max_length=30, blank=True, default='', verbose_name='Númeru Telefone')
    email = models.EmailField(blank=True, default='', verbose_name='Email')
    enderesu = models.CharField(max_length=150, blank=True, default='Dili, Timor-Leste', verbose_name='Enderesu / Fatin')
    whatsapp = models.CharField(max_length=30, blank=True, default='', verbose_name='Númeru WhatsApp')

    def __str__(self):
        return f'Kontaktu website: {self.telefone or "-"} / {self.email or "-"}'

    @classmethod
    def atual(cls):
        return cls.objects.get_or_create(pk=1)[0]


def pedidu_limite_segundu():
    """Segundu driver tenke simu pedidu (husi Admin; padraun minutu 2)."""
    return max(1, tb_tempu_simu.atual().minutu) * 60


class tb_multa_kansela(models.Model):
    """Multa kansela (Admin hatama kada jenis kendaraan): kliente ka driver ne'ebé kansela depois driver simu."""
    jenis_kendaraan = models.CharField(max_length=6, choices=JENIS_KENDARAAN, unique=True, verbose_name='Jenis Kendaraan')
    multa_kliente = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal('0.50'), verbose_name='Multa Kliente Kansela (USD)')
    multa_driver = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal('0.50'), verbose_name='Multa Driver Kansela (USD)')

    def __str__(self):
        return f'{self.jenis_kendaraan} | kliente ${self.multa_kliente} | driver ${self.multa_driver}'


class tb_tarifa_km(models.Model):
    """Tarifa tuir km (Admin hatama): folin ba viajen 0.5 km (500 m), 1 km, 1.5 km, 2 km... kada jenis kendaraan."""
    jenis_kendaraan = models.CharField(max_length=10, choices=KATEGORIA_TARIFA, verbose_name='Kategoria Tarifa')
    km = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='KM')
    folin = models.DecimalField(max_digits=8, decimal_places=2, verbose_name='Folin (USD)')

    class Meta:
        ordering = ['jenis_kendaraan', 'km']
        unique_together = [('jenis_kendaraan', 'km')]

    def __str__(self):
        return f'{self.jenis_kendaraan} | {self.km.normalize():f} km | ${self.folin}'


MODU_TARIFA = [
    ('otomatiku', 'Otomátiku'),   # folin 1 km + aumenta kada km (la presiza hatama km ida-idak)
    ('manual', 'Manuál'),         # hatama folin kada km (1 km, 2 km, 3 km...)
]


TIPU_TARIFA_KARETA = [
    ('kadeira', 'Total Kadeira'),     # tuir kadeira kareta (ex. 5 kadeira, 7 - 9 kadeira, 11 - 15 kadeira)
    ('merek', 'Merek / Modelu'),      # tuir merek kareta (ex. Toyota Avanza)
]


class tb_modelu_kareta(models.Model):
    """Tarifa Kareta (Admin hatama): folin 1 KM, 2 KM, 3 KM... Tipu rua:
    - kadeira: kareta ho total kadeira iha laran [kadeira_hahu, kadeira_to] (ex. 7 - 9) -> uza tarifa ne'e (uluk liu);
    - merek: kareta ho merek hanesan (ex. 'Toyota Avanza').
    La iha = tarifa Kareta jerál."""
    merek_modelu = models.CharField(max_length=60, unique=True, verbose_name='Merek / Modelu')
    tipu = models.CharField(max_length=7, choices=TIPU_TARIFA_KARETA, default='merek', verbose_name='Tarifa tuir')
    kadeira_hahu = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Kadeira husi')
    kadeira_to = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Kadeira to'o")
    aumenta_kada_km = models.DecimalField(
        max_digits=8, decimal_places=2, default=0, verbose_name='Aumenta kada KM tan (USD)')
    # Otomátiku: folin ba distansia dahuluk (ex. 1.50 km), depois aumenta kada km; Manuál: folin kada liña KM
    modu = models.CharField(max_length=9, choices=MODU_TARIFA, default='manual', verbose_name='Modu Tarifa')
    km_hahu = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('1'), verbose_name='Distansia Dahuluk (km)')

    class Meta:
        ordering = ['merek_modelu']
        verbose_name = 'Tarifa Kareta'

    def __str__(self):
        return self.merek_modelu

    def kadeira_teks(self):
        """'5' ka '7 - 9' (tipu kadeira); '' (tipu merek)."""
        if self.tipu != 'kadeira' or not self.kadeira_hahu:
            return ''
        if self.kadeira_to and self.kadeira_to != self.kadeira_hahu:
            return f'{self.kadeira_hahu} - {self.kadeira_to}'
        return str(self.kadeira_hahu)

    def tabela(self):
        """Tabela tarifa (formatu hanesan tabela_tarifa): None se seidauk iha folin KM."""
        lista = [[float(r.km), float(r.folin)] for r in self.tarifa.all()]
        if not lista:
            return None
        if self.modu == 'otomatiku':
            # Otomátiku: folin distansia dahuluk (ex. 1.50 km = $2.00), depois aumenta kada km tan
            return {'lista': lista[:1], 'aumenta': float(self.aumenta_kada_km), 'km_hahu': float(self.km_hahu)}
        return {'lista': lista, 'aumenta': float(self.aumenta_kada_km)}


class tb_modelu_kareta_km(models.Model):
    """Folin ba viajen 1 KM, 2 KM, 3 KM... ba merek / modelu kareta ida."""
    modelu = models.ForeignKey(
        tb_modelu_kareta, on_delete=models.CASCADE, related_name='tarifa', verbose_name='Merek / Modelu')
    km = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='KM')   # bele desimál: 1.50 km
    folin = models.DecimalField(max_digits=8, decimal_places=2, verbose_name='Folin (USD)')

    class Meta:
        ordering = ['km']
        unique_together = [('modelu', 'km')]

    def __str__(self):
        return f'{self.modelu} | {self.km} km | ${self.folin}'


PASU_TARIFA = [(1000, '1 km'), (500, '500 m'), (250, '250 m'), (100, '100 m')]


class tb_tarifa_aumenta(models.Model):
    """Depois km ikus iha tabela tb_tarifa_km: folin aumenta kada km tan (ex. +$0.50 kada km).
    Modu otomátiku: tabela iha km 1 de'it, km seluk = folin 1 km + aumenta x (km - 1)."""
    jenis_kendaraan = models.CharField(max_length=10, choices=KATEGORIA_TARIFA, unique=True, verbose_name='Kategoria Tarifa')
    modu = models.CharField(max_length=9, choices=MODU_TARIFA, default='manual', verbose_name='Modu Tarifa')
    folin_kada_km = models.DecimalField(
        max_digits=8, decimal_places=2, default=0, verbose_name='Aumenta kada KM tan (USD)')
    # Modu otomátiku: folin_hahu ba distansia dahuluk ne'e (ex. 1.50 km dahuluk = $1.50), depois aumenta kada km
    km_hahu = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('1'), verbose_name='Distansia Dahuluk (km)')
    # Depois km ikus: folin sa'e kada pasu (ex. 500 m = +$0.25 se aumenta $0.50/km). 1000 m = kada km (hanesan uluk)
    pasu_metru = models.PositiveIntegerField(
        choices=PASU_TARIFA, default=1000, verbose_name='Aumenta kada (metru)')

    def __str__(self):
        return f'{self.jenis_kendaraan} | +${self.folin_kada_km}/km'


class tb_komisaun(models.Model):
    """Aplikasi kurangu husi depozitu driver kada viajen remata: folin fixu kada viajen (la depende ba km).
    Ex. Motor $0.25, Kareta $1.00. La iha regra = padraun (Motor $0.25, Kareta $1.00)."""
    jenis_kendaraan = models.CharField(max_length=6, choices=JENIS_KENDARAAN, unique=True, verbose_name='Jenis Kendaraan')
    folin = models.DecimalField(max_digits=8, decimal_places=2, verbose_name='Kurangu kada Viajen (USD)')

    class Meta:
        ordering = ['jenis_kendaraan']

    def __str__(self):
        return f'{self.jenis_kendaraan} | ${self.folin} kada viajen'


class tb_depozitu(models.Model):
    """Depozitu driver. Saldo <= 0 = driver bloku (la bele haree pájina driver)."""
    driver = models.OneToOneField(
        tb_driver, on_delete=models.CASCADE, related_name='depozitu', verbose_name='Driver')
    saldo = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Saldo (USD)')

    class Meta:
        verbose_name = 'Depozitu'
        verbose_name_plural = 'Depozitu'

    def __str__(self):
        return f'{self.driver} | ${self.saldo}'

    def saldo_uluk(self):
        """Saldo la sura kurangu ohin nian (tarifa/multa ohin). Uza ba Setor: deve husi loron uluk."""
        from django.db.models import Sum
        from django.utils import timezone
        kurangu_ohin = self.transasaun.filter(
            data__date=timezone.localdate(), montante__lt=0).aggregate(s=Sum('montante'))['s'] or Decimal('0')
        return self.saldo - kurangu_ohin

    @property
    def setor(self):
        return self.driver.modu_selu == 'setor'

    @property
    def tenke_setor(self):
        """Setor: folin ne'ebé driver deve (saldo negativu). Depozitu: 0."""
        return -self.saldo if self.setor and self.saldo < 0 else Decimal('0')

    @property
    def bloku(self):
        # Setor: bloku se deve husi loron uluk seidauk selu. Depozitu: bloku se saldo hotu (<= 0).
        if self.setor:
            return self.saldo_uluk() < 0
        return self.saldo <= 0


class tb_transasaun(models.Model):
    """Istóriku depozitu: deposito (+) no tarifa viajen (-)."""
    TIPU = [('deposito', 'Deposito'), ('tarifa', 'Tarifa Viajen'), ('multa', 'Multa Kansela')]
    depozitu = models.ForeignKey(
        tb_depozitu, on_delete=models.CASCADE, related_name='transasaun', verbose_name='Depozitu')
    tipu = models.CharField(max_length=10, choices=TIPU, verbose_name='Tipu')
    montante = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Montante (USD)')
    saldo_depois = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Saldo Depois')
    # Setor ba loron ida (Rekap kada loron: butaun Selu) -> deve loron ne'e sai $0 (Lunas)
    loron_selu = models.DateField(null=True, blank=True, verbose_name="Selu ba loron")
    pedidu = models.ForeignKey(
        'tb_pedidu', on_delete=models.SET_NULL, null=True, blank=True, related_name='transasaun_depozitu')
    data = models.DateTimeField(auto_now_add=True, verbose_name='Data')

    class Meta:
        ordering = ['-data', '-id']
        indexes = [models.Index(fields=['data'], name='transasaun_data_idx')]

    def __str__(self):
        return f'{self.depozitu.driver} | {self.tipu} | {self.montante}'


class tb_notifikasaun(models.Model):
    driver = models.ForeignKey(tb_driver, on_delete=models.CASCADE, related_name='notifikasaun')
    pedidu = models.ForeignKey(tb_pedidu, on_delete=models.CASCADE, related_name='notifikasaun')
    mensajem = models.CharField(max_length=200)
    kansela = models.BooleanField(default=False, verbose_name='Notifikasaun Kansela')
    lee_ona = models.BooleanField(default=False)
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']
        indexes = [models.Index(fields=['driver', 'lee_ona'], name='notif_driver_lee_idx')]   # notifikasaun seidauk lee

    def __str__(self):
        return self.mensajem




# ---------- Koin no Premiu ----------
# Kliente no driver hetan koin automátiku kada viajen remata (ex. 1.5 koin). Admin kria lista premiu
# (naran + foto + koin minimu) ba kliente no driver. Kliente/driver husu troka -> admin aprova -> koin fila ba 0.

KOIN_BA = [('kliente', 'Kliente'), ('driver', 'Driver')]
STATUS_LOKE_TAKA = [('loke', 'Loke'), ('taka', 'Taka')]
FITUN_KADA_PREMIU = 5      # fitun 5 kada premiu: viajen to'o 'viajen' = fitun nakonu


class tb_koin_konfig(models.Model):
    """Konfigurasaun menu Premiu (rejistu ida de'it). ativu = False: menu la mosu ba kliente no driver no
    viajen la konta. data_ativa: viajen konta hahú husi ne'e."""
    ativu = models.BooleanField(default=False, verbose_name='Menu Premiu Ativu')
    data_ativa = models.DateTimeField(null=True, blank=True, verbose_name='Data Ativa')

    def __str__(self):
        return f"Premiu {'ativu' if self.ativu else 'la ativu'}"

    @classmethod
    def atual(cls):
        return cls.objects.get_or_create(pk=1)[0]


class tb_premiu(models.Model):
    """Premiu tuir orden (viajen ki'ik ba boot), ex. Faru Kaos 10 -> Jaket 20 -> Helem 40. Fitun 5 nakonu
    bainhira kliente / driver halo viajen hira ne'e (hahú husi premiu ikus ne'ebé foti)."""
    naran = models.CharField(max_length=100, verbose_name='Naran Premiu')
    deskrisaun = models.CharField(max_length=255, blank=True, verbose_name='Deskrisaun')
    foto = models.ImageField(upload_to=DalanAleatoriu('premiu/'), verbose_name='Foto Premiu')
    viajen = models.PositiveIntegerField(default=10, verbose_name='Viajen atu Fitun Nakonu')
    ba = models.CharField(max_length=7, choices=KOIN_BA, verbose_name='Premiu ba')
    status = models.CharField(max_length=4, choices=STATUS_LOKE_TAKA, default='loke', verbose_name='Status')

    class Meta:
        ordering = ['ba', 'viajen', 'id']
        verbose_name = 'Premiu'

    def __str__(self):
        return f'{self.naran} ({self.viajen} viajen)'


class tb_premiu_hetan(models.Model):
    """Kliente / driver foti premiu (fitun nakonu) -> fitun fila ba mamuk. Admin entrega ka rejeita
    (rejeita = viajen fila fali ba kliente / driver)."""
    STATUS = [('pendente', 'Hein Entrega'), ('aprova', 'Entrega Ona'), ('rejeita', 'Rejeita')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='premiu_hetan', verbose_name='Uza-na\'in')
    premiu = models.ForeignKey(tb_premiu, on_delete=models.SET_NULL, null=True, related_name='hetan',
                               verbose_name='Premiu')
    naran_premiu = models.CharField(max_length=100, verbose_name='Naran Premiu')
    viajen = models.PositiveIntegerField(default=0, verbose_name='Viajen (bainhira foti)')
    status = models.CharField(max_length=8, choices=STATUS, default='pendente', verbose_name='Status')
    data = models.DateTimeField(auto_now_add=True, verbose_name='Data Foti')
    data_responde = models.DateTimeField(null=True, blank=True, verbose_name='Data Entrega')
    responde_husi = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
                                      verbose_name='Entrega husi')

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'{self.user} | {self.naran_premiu} | {self.status}'


class tb_komentariu(models.Model):
    """Komentáriu / keixa husi kliente ka driver: kona-ba aplikasaun, problema ho driver / kliente iha viajen,
    sujestaun. Admin / Staff haree, hatán no muda status."""
    TIPU = [('aplikasaun', 'Kona-ba Aplikasaun'), ('viajen', 'Problema ho Driver'),
            ('sujestaun', 'Sujestaun'), ('seluk', 'Seluk')]
    STATUS = [('foun', 'Foun'), ('prosesu', 'Iha Prosesu'), ('rezolve', 'Rezolve Ona')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='komentariu', verbose_name='Husi')
    husi = models.CharField(max_length=7, choices=KOIN_BA, verbose_name='Kliente / Driver')
    tipu = models.CharField(max_length=10, choices=TIPU, default='aplikasaun', verbose_name='Tipu')
    pedidu = models.ForeignKey('tb_pedidu', on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='komentariu', verbose_name='Viajen (opsionál)')
    mensajem = models.TextField(max_length=2000, verbose_name='Komentáriu')
    foto = models.ImageField(upload_to=DalanAleatoriu('komentariu/'), blank=True, verbose_name='Foto (opsionál)')
    status = models.CharField(max_length=8, choices=STATUS, default='foun', verbose_name='Status')
    resposta = models.TextField(max_length=2000, blank=True, verbose_name='Resposta Admin')
    responde_husi = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
                                      verbose_name='Resposta husi')
    data_resposta = models.DateTimeField(null=True, blank=True, verbose_name='Data Resposta')
    data = models.DateTimeField(auto_now_add=True, verbose_name='Data')

    class Meta:
        ordering = ['-id']
        verbose_name = 'Komentáriu'

    def __str__(self):
        return f'#{self.pk} {self.user} | {self.tipu} | {self.status}'


class _ApkStorage(FileSystemStorage):
    """Folder APK: lee settings.APK_ROOT bainhira uza (tes bele troka)."""
    @property
    def base_location(self):
        return str(settings.APK_ROOT)

    @property
    def location(self):
        return str(settings.APK_ROOT)


APK_STORAGE = _ApkStorage()


def _apk_storage():
    return APK_STORAGE


def _apk_dalan(instance, naran):
    return f'{instance.app}-{uuid.uuid4().hex}.apk'


class tb_aplikasaun(models.Model):
    """Versaun foun aplikasaun telemovel (kliente / driver, ida-idak rejistu ida). Aplikasaun ho versaun tuan
    hatudu avizu update bainhira loke; link: APK ne'ebé Admin upload ka Play Store."""
    APP = [('kliente', 'LIMORIDE Kliente'), ('driver', 'LIMORIDE Driver')]
    app = models.CharField(max_length=7, choices=APP, unique=True, verbose_name='Aplikasaun')
    versaun = models.CharField(max_length=20, blank=True, verbose_name='Versaun Foun')
    arkivu = models.FileField(storage=_apk_storage, upload_to=_apk_dalan, blank=True, verbose_name='Arkivu APK')
    link = models.URLField(max_length=300, blank=True, verbose_name='Link Play Store')
    # Aplikasaun iPhone (App Store): mamuk = landing page hatudu 'lalais'
    link_app_store = models.URLField(max_length=300, blank=True, verbose_name='Link App Store')
    mensajem = models.CharField(max_length=300, blank=True, verbose_name='Saida Mak Foun')
    obrigatoriu = models.BooleanField(default=False, verbose_name='Tenke Update')
    status = models.CharField(max_length=4, choices=STATUS_FATIN, default='taka', verbose_name='Avizu Update')
    data = models.DateTimeField(auto_now=True, verbose_name='Data Muda')

    class Meta:
        ordering = ['-app']
        verbose_name = 'Aplikasaun'

    def __str__(self):
        return f'{self.get_app_display()} {self.versaun}'

    @property
    def link_loja(self):
        """Link Play Store; mamuk se Admin prense link pájina download rasik (/aplikasaun/...): sei fila ba nia an."""
        return '' if '/aplikasaun/' in f'{self.link}/' else self.link

    @property
    def iha_download(self):
        return bool(self.link_loja or self.arkivu)

    @property
    def ativu(self):
        return bool(self.status == 'loke' and self.versaun and self.iha_download)


class tb_aplikasaun_avizu(models.Model):
    """Se mak simu ona avizu versaun foun (email / notifikasaun telemovel): versaun ida = dala ida ba ema ida."""
    KANAL = [('email', 'Email'), ('push', 'Notifikasaun')]
    aplikasaun = models.ForeignKey(tb_aplikasaun, on_delete=models.CASCADE, related_name='avizu', verbose_name='Aplikasaun')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='avizu_aplikasaun', verbose_name="Uza-na'in")
    versaun = models.CharField(max_length=20, verbose_name='Versaun')
    kanal = models.CharField(max_length=5, choices=KANAL, verbose_name='Kanal')
    haruka = models.BooleanField(default=False, verbose_name='Haruka Ona')
    data = models.DateTimeField(auto_now_add=True, verbose_name='Data')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['aplikasaun', 'versaun', 'kanal', 'user'], name='avizu_dala_ida')]
        verbose_name = 'Avizu Aplikasaun'

    def __str__(self):
        return f'{self.aplikasaun.app} {self.versaun} {self.kanal} {self.user.username}'
