import io
import re
from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction

from Main.forms_tetun import ErroTetunMixin
from Main.lian import tradus
from account.seguransa import email_reservadu
from .models import (KANSELA_RAZAUN, PASU_TARIFA, tb_komisaun, tb_modelu_kareta, tb_modelu_kareta_km, MODU_TARIFA, RAZAUN_DRIVER, RAZAUN_KLIENTE, lokasaun_dadus, tb_driver,
                     tb_kareta_taksi, tb_mensajem, tb_multa_kansela, tb_pedidu, tb_tarifa_aumenta, tb_tempu_simu, tb_kontaktu,
                     tb_tarifa_km, tb_fatin, tb_aplikasaun)
from .apk import ApkSala, lee_apk, versaun_num

TAMANU_MAKS = 5 * 1024 * 1024
MAKS_KARETA = 10   # kareta hira maksimu kada driver taksi (kareta utama + tambahan)
MAKS_KADEIRA = 30  # kadeira maksimu kada kareta (Hiace, Elf, Coaster bus)


class DriverForm(ErroTetunMixin, forms.ModelForm):
    """Login driver = email ativu; password inisiál aleatóriu (hatudu dala ida ba admin, haree Fviews.password_foun)."""

    class Meta:
        model = tb_driver
        fields = [
            'naran_kompletu', 'data_moris', 'sexu', 'municipiu', 'postu', 'suku', 'aldeia',
            'hela_fatin', 'email', 'numeru_telefone',
            'jenis_kendaraan', 'tipu_motor', 'merek_motor', 'naran_motor', 'plat_motor', 'tipu_sim',
            'foto_driver', 'foto_motor', 'foto_sim', 'dokumentu_motor',
            'merek_kareta', 'naran_dono_kareta', 'foto_kareta', 'dokumentu_kareta', 'kadeira_kareta',
        ]
        widgets = {
            'jenis_kendaraan': forms.Select(attrs={'class': 'form-control'}),
            'tipu_motor': forms.RadioSelect(),
            'naran_kompletu': forms.TextInput(attrs={'class': 'form-control'}),
            'data_moris': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'sexu': forms.Select(attrs={'class': 'form-control'}),
            # Select tinkat: opsaun prense husi JS (haree driver_form.html) tuir database (tb_munisipiu ... tb_aldeia)
            'municipiu': forms.Select(attrs={'class': 'form-control'}),
            'postu': forms.Select(attrs={'class': 'form-control'}),
            'suku': forms.Select(attrs={'class': 'form-control'}),
            'aldeia': forms.Select(attrs={'class': 'form-control'}),
            'hela_fatin': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'numeru_telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'merek_motor': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Honda, Yamaha...'}),
            'naran_motor': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Beat, Vario, NMAX...'}),
            'plat_motor': forms.TextInput(attrs={'class': 'form-control'}),
            'tipu_sim': forms.Select(attrs={'class': 'form-control'}),
            'foto_driver': forms.ClearableFileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'}),
            'foto_motor': forms.ClearableFileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'}),
            'foto_sim': forms.ClearableFileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'}),
            'dokumentu_motor': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
            'merek_kareta': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Toyota, Daihatsu...'}),
            'naran_dono_kareta': forms.TextInput(attrs={'class': 'form-control'}),
            'foto_kareta': forms.ClearableFileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'}),
            'dokumentu_kareta': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
        }

    def __init__(self, *args, bele_tipu_motor=True, munisipiu=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Tipu motor (Motor Boot / Motor Kiik): Superadmin, Admin no Staff hili (default Motor Kiik)
        self.fields['tipu_motor'].required = False
        self.fields['tipu_motor'].disabled = not bele_tipu_motor
        self.fields['tipu_motor'].choices = [('boot', tradus('motor_boot')), ('kiik', tradus('motor_kiik'))]
        # SIM tenke hili A1 ka A2 (la iha opsaun mamuk "---------")
        self.fields['tipu_sim'].choices = [('A1', 'A1'), ('A2', 'A2')]
        # Jenis kendaraan: la obrigatóriu; se la hili, default = ojek (motor)
        self.fields['jenis_kendaraan'].required = False
        # Field motor & kareta: obrigatóriu tuir jenis_kendaraan, valida iha clean()
        for naran in ('merek_motor', 'naran_motor', 'merek_kareta', 'naran_dono_kareta', 'foto_kareta', 'dokumentu_kareta'):
            self.fields[naran].required = False
        # Kareta: kadeira kareta ida-idak & jumlah kareta hira mak registu (taksi de'it)
        self.fields['kadeira_kareta'] = forms.TypedChoiceField(
            choices=[('', '---')] + [(n, str(n)) for n in range(2, MAKS_KADEIRA + 1)], coerce=int, empty_value=None,
            required=False, label='Kadeira',
        )
        # Kareta hira: la hili numeru; butaun "Aumenta transporte" (JS) mak atualiza kampu subar ne'e
        self.fields['jumlah_kareta'] = forms.TypedChoiceField(
            choices=[(n, str(n)) for n in range(1, MAKS_KARETA + 1)], coerce=int, required=False, initial=1,
            label='Jumlah Kareta', widget=forms.HiddenInput,
        )
        if self.instance.pk and not self.is_bound:
            self.fields['jumlah_kareta'].initial = 1 + self.instance.kareta_tambahan.count()
        self.fields['kadeira_kareta'].widget.attrs['class'] = 'form-control'
        # Seksu: Mane (por defeitu) ka Feto, tradús tuir lian ne'ebé hili
        self.fields['sexu'].choices = [('Mane', tradus('sexu_Mane')), ('Feto', tradus('sexu_Feto'))]
        self.lokasaun = lokasaun_dadus()
        if munisipiu is not None:
            # Staff: driver iha nia munisípiu de'it (opsaun seluk la iha, server mós la aseita)
            self.fields['municipiu'].queryset = self.fields['municipiu'].queryset.filter(pk=munisipiu.pk)
            self.fields['municipiu'].required = True
            self.fields['municipiu'].empty_label = None
            self.initial['municipiu'] = munisipiu.pk
            self.lokasaun = [m for m in self.lokasaun if m['id'] == munisipiu.pk]
        self.fields['email'].widget.attrs['placeholder'] = 'nama@email.com'
        # Model blank=True (ba driver antigu), maibé rejistu/edit foun tenke prense
        for naran in ('municipiu', 'postu', 'suku', 'aldeia'):
            self.fields[naran].required = True
        # Select mamuk: JS mak prense opsaun (ID husi database); data-nilai = ID ne'ebé hili ona (edit/erro form)
        for naran in ('municipiu', 'postu', 'suku', 'aldeia'):
            self.fields[naran].widget.choices = [('', '---------')]
            self.fields[naran].widget.attrs['data-nilai'] = self[naran].value() or ''

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email_reservadu(email):
            raise forms.ValidationError(tradus('erro_email_uza'))
        konta = User.objects.filter(username__iexact=email) | User.objects.filter(email__iexact=email)
        if self.instance.pk:
            konta = konta.exclude(pk=self.instance.user_id)
        if konta.exists() or tb_driver.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(tradus('erro_email_uza'))
        return email

    def clean_jenis_kendaraan(self):
        return self.cleaned_data.get('jenis_kendaraan') or 'ojek'

    def clean_plat_motor(self):
        plat = self.cleaned_data['plat_motor'].strip().upper()
        if tb_driver.objects.filter(plat_motor=plat).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(tradus('erro_plat_uza'))
        return plat

    def _verifika_tamanu(self, naran):
        arkivu = self.cleaned_data.get(naran)
        if arkivu and hasattr(arkivu, 'size') and arkivu.size > TAMANU_MAKS:
            raise forms.ValidationError(tradus('erro_tamanu'))
        return arkivu

    def clean_foto_driver(self):
        return self._verifika_tamanu('foto_driver')

    def clean_foto_motor(self):
        return self._verifika_tamanu('foto_motor')

    def clean_foto_sim(self):
        return self._verifika_tamanu('foto_sim')

    def clean_dokumentu_motor(self):
        return self._verifika_tamanu('dokumentu_motor')

    def kareta_initial(self):
        """Dadus kareta tambahan (#2..#N) ba JS: husi POST karik erru, husi database karik edit.
        'orijinal' = numero kareta iha database (edit), nune'e hamoos kareta ida la troka dadus kareta seluk."""
        if self.is_bound:
            n = _int_ou(self.data.get('jumlah_kareta'), 1)
            return [{
                'numero': i,
                'orijinal': self.data.get(f'kareta_{i}_orijinal', ''),
                'merek': self.data.get(f'kareta_{i}_merek', ''),
                'kadeira': self.data.get(f'kareta_{i}_kadeira', ''),
                'plat': self.data.get(f'kareta_{i}_plaka', ''),
                'dono': self.data.get(f'kareta_{i}_dono', ''),
                'dok_nome': '',
            } for i in range(2, n + 1)]
        if self.instance.pk:
            return [{
                'numero': k.numero, 'orijinal': k.numero, 'merek': k.merek_kareta, 'kadeira': k.kadeira,
                'plat': k.plat_kareta, 'dono': k.naran_dono,
                'dok_nome': k.dokumentu_kareta.name.rsplit('/', 1)[-1],
            } for k in self.instance.kareta_tambahan.all()]
        return []

    def clean(self):
        dadus = super().clean()
        # Lokasaun tenke tuir hierarkia: aldeia iha suku, suku iha postu, postu iha munisipiu
        mun, postu, suku, aldeia = (dadus.get(k) for k in ('municipiu', 'postu', 'suku', 'aldeia'))
        if postu and mun and postu.munisipiu_id != mun.pk:
            self.add_error('postu', tradus('erro_lokasaun_la_tuir'))
        if suku and postu and suku.postu_id != postu.pk:
            self.add_error('suku', tradus('erro_lokasaun_la_tuir'))
        if aldeia and suku and aldeia.suku_id != suku.pk:
            self.add_error('aldeia', tradus('erro_lokasaun_la_tuir'))
        if dadus.get('jenis_kendaraan') == 'taksi':
            self.kareta_tambahan = []
            erros = []
            # Kareta ida dahuluk (kareta utama): husi kampu tb_driver
            if not (dadus.get('merek_kareta') or '').strip():
                self.add_error('merek_kareta', tradus('erro_merek_kareta'))
            if not (dadus.get('naran_dono_kareta') or '').strip():
                self.add_error('naran_dono_kareta', tradus('erro_naran_dono_kareta'))
            if not dadus.get('kadeira_kareta'):
                self.add_error('kadeira_kareta', tradus('erro_kadeira_kareta'))
            if not dadus.get('foto_kareta'):
                self.add_error('foto_kareta', tradus('erro_foto_kareta'))
            if not dadus.get('dokumentu_kareta'):
                self.add_error('dokumentu_kareta', tradus('erro_dokumentu_kareta'))
            dadus['merek_motor'] = ''
            dadus['naran_motor'] = ''
            dadus['foto_motor'] = None
            dadus['dokumentu_motor'] = None

            # Kareta tambahan (#2..#N): kada kareta iha dadus rasik
            n = dadus.get('jumlah_kareta') or 1
            plates = {dadus.get('plat_motor')} if dadus.get('plat_motor') else set()
            existing = {k.numero: k for k in self.instance.kareta_tambahan.all()} if self.instance.pk else {}
            for i in range(2, n + 1):
                orijinal = _int_ou(self.data.get(f'kareta_{i}_orijinal'), None)
                old = existing.get(orijinal)
                if not old:
                    orijinal = None
                merek = self.data.get(f'kareta_{i}_merek', '').strip()
                kadeira_i = self.data.get(f'kareta_{i}_kadeira', '')
                plat = self.data.get(f'kareta_{i}_plaka', '').strip().upper()
                dono = self.data.get(f'kareta_{i}_dono', '').strip()
                foto = self.files.get(f'kareta_{i}_foto') or (old.foto_kareta.name if old and old.foto_kareta else None)
                dok = self.files.get(f'kareta_{i}_dokumentu') or (old.dokumentu_kareta.name if old else None)

                falta = not (merek and kadeira_i in [str(k) for k in range(2, MAKS_KADEIRA + 1)] and plat and dono and dok)
                if falta:
                    erros.append(tradus('erro_kareta_falta') % {'n': i})
                    continue
                uza = (plat in plates) or tb_kareta_taksi.objects.filter(plat_kareta=plat).exclude(
                    pk=old.pk if old else None).exists()
                if uza or tb_driver.objects.filter(plat_motor=plat).exists():
                    erros.append(tradus('erro_plat_kareta_uza'))
                    continue
                plates.add(plat)
                self.kareta_tambahan.append({
                    'numero': i, 'orijinal': orijinal, 'merek': merek, 'kadeira': int(kadeira_i), 'plat': plat,
                    'dono': dono, 'foto': foto, 'dok': dok,
                })
            if erros:
                raise forms.ValidationError(erros)
        else:
            # Ojek (Motor): presiza dadus motor; dadus kareta hamoos
            self.kareta_tambahan = []
            if not (dadus.get('merek_motor') or '').strip():
                self.add_error('merek_motor', tradus('erro_merek_motor'))
            if not (dadus.get('naran_motor') or '').strip():
                self.add_error('naran_motor', tradus('erro_naran_motor'))
            dadus['merek_kareta'] = ''
            dadus['naran_dono_kareta'] = ''
            dadus['foto_kareta'] = None
            dadus['dokumentu_kareta'] = None
            dadus['kadeira_kareta'] = None
        return dadus


def _int_ou(valor, defeitu):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defeitu


class StatusDriverForm(ErroTetunMixin, forms.ModelForm):
    class Meta:
        model = tb_driver
        fields = ['status', 'deskrisaun_halangan']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control', 'id': 'id_status'}),
            'deskrisaun_halangan': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # "Antar Pasajeiru" sistema mak muda automátiku bainhira pedidu la'o
        if self.instance.status != 'antar':
            self.fields['status'].choices = [
                c for c in self.fields['status'].choices if c[0] != 'antar']

    def clean(self):
        dadus = super().clean()
        if dadus.get('status') in ('moras', 'halangan') and not dadus.get('deskrisaun_halangan', '').strip():
            self.add_error('deskrisaun_halangan', tradus('erro_halangan'))
        if dadus.get('status') in ('aktivu', 'la_aktivu'):
            dadus['deskrisaun_halangan'] = ''
        return dadus


class PediduForm(ErroTetunMixin, forms.ModelForm):
    class Meta:
        model = tb_pedidu
        fields = ['foti_lat', 'foti_lng', 'destinu_lat', 'destinu_lng', 'destinu_deskrisaun', 'patokan', 'tipu_viajen']
        widgets = {
            'tipu_viajen': forms.RadioSelect(),
            'foti_lat': forms.HiddenInput(),
            'foti_lng': forms.HiddenInput(),
            'destinu_lat': forms.HiddenInput(),
            'destinu_lng': forms.HiddenInput(),
            'destinu_deskrisaun': forms.TextInput(attrs={'class': 'form-control'}),
            'patokan': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_tipu_viajen(self):
        return 'ba_deit'   # Kliente: viajen 'Ba de'it' de'it ('Ba no Fila' hasai ona)

    def clean(self):
        dadus = super().clean()
        for naran, limite in (('foti_lat', 90), ('destinu_lat', 90), ('foti_lng', 180), ('destinu_lng', 180)):
            valor = dadus.get(naran)
            if valor is not None and abs(valor) > limite:
                self.add_error(naran, tradus('erro_koordenada'))
        return dadus





class FatinForm(ErroTetunMixin, forms.ModelForm):
    """Fatin LIMORIDE (Admin): naran + koordenada (klik iha mapa)."""
    class Meta:
        model = tb_fatin
        fields = ['naran', 'naran_seluk', 'patokan', 'latitude', 'longitude', 'status']
        widgets = {
            'naran': forms.TextInput(attrs={'class': 'form-control'}),
            'naran_seluk': forms.TextInput(attrs={'class': 'form-control'}),
            'patokan': forms.TextInput(attrs={'class': 'form-control'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for naran in ('naran', 'naran_seluk', 'patokan'):
            self.fields[naran].label = tradus(f'lbl_fatin_{naran}')
        self.fields['naran_seluk'].help_text = tradus('fatin_naran_seluk_esplika')
        self.fields['status'].choices = [('loke', tradus('fatin_loke')), ('taka', tradus('fatin_taka'))]

    def clean(self):
        dadus = super().clean()
        for naran, limite in (('latitude', 90), ('longitude', 180)):
            valor = dadus.get(naran)
            if valor is not None and abs(valor) > limite:
                self.add_error(naran, tradus('erro_koordenada'))
        return dadus


class KanselaForm(ErroTetunMixin, forms.ModelForm):
    """Kansela pedidu: razaun (hili husi menu) + deskrisaun badak. Razaun tuir se mak kansela (kliente/driver)."""
    class Meta:
        model = tb_pedidu
        fields = ['kansela_razaun', 'kansela_deskrisaun']
        widgets = {
            'kansela_deskrisaun': forms.TextInput(attrs={'class': 'form-control', 'maxlength': '200'}),
        }

    def __init__(self, *args, husi='kliente', **kwargs):
        super().__init__(*args, **kwargs)
        lista = RAZAUN_DRIVER if husi == 'driver' else RAZAUN_KLIENTE
        self.fields['kansela_razaun'].choices = [(k, v) for k, v in KANSELA_RAZAUN if k in lista]
        self.fields['kansela_razaun'].required = True


MAKS_KM_TARIFA = 30   # liña hira maksimu iha tabela tarifa (1 km to'o 30 km)


def _km_unidade(valor, unidade):
    """Distánsia husi valor + unidade: 'm' = metru (500 m = 0.50 km), seluk = km."""
    try:
        km = Decimal(str(valor).strip().replace(',', '.'))
    except InvalidOperation:
        raise forms.ValidationError(tradus('erro_tarifa_km'))
    if unidade == 'm':
        km = km / 1000
    return km.quantize(Decimal('0.01'))


def _linha_teks(km):
    """KM -> (valor, unidade) ba input: 0.50 -> ('500', 'm'), 1.50 -> ('1.5', 'km')."""
    km = Decimal(km)
    if 0 < km < 1:
        return format((km * 1000).normalize(), 'f'), 'm'
    return _km_teks(km), 'km'


def _unidade_lista(data, naran, total):
    """Lista unidade (m / km) kada liña; la haruka (formuláriu tuan) = km."""
    lista = data.getlist(naran)
    return lista + ['km'] * (total - len(lista))


class TarifaKmForm(ErroTetunMixin, forms.Form):
    """Tarifa KM ba jenis kendaraan ida. Prefix = jenis kendaraan (ojek / taksi). Modu rua:
    - otomátiku: folin 1 km (folin_hahu) + aumenta kada km tan -> km seluk kalkula automátiku;
    - manuál: KM no folin kada liña (lista <jenis>-km / <jenis>-folin, ex. 0.5 km = 500 m, 1 km, 1.5 km, 2 km)
      + aumenta kada km tan depois km ikus."""
    modu = forms.ChoiceField(choices=MODU_TARIFA, initial='manual', widget=forms.RadioSelect)
    folin_hahu = forms.DecimalField(
        min_value=0, max_digits=8, decimal_places=2, required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}))
    aumenta = forms.DecimalField(
        min_value=0, max_digits=8, decimal_places=2, required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}))
    # Otomátiku: distansia dahuluk (ex. 1.50 km) ba folin_hahu
    km_hahu = forms.DecimalField(
        min_value=Decimal('0.01'), max_digits=5, decimal_places=2, required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}))
    # Otomátiku: distansia dahuluk iha METRU (ex. 500 m = 0.50 km) -> km_hahu
    metru_hahu = forms.IntegerField(
        min_value=10, max_value=999990, required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '10', 'min': '10', 'inputmode': 'numeric'}))
    # Aumenta kada pasu (metru): 1000 = kada km (padraun), 500 = kada 500 m (ex. +$0.25 se aumenta $0.50/km)
    pasu_metru = forms.TypedChoiceField(
        choices=PASU_TARIFA, coerce=int, required=False, initial=1000,
        widget=forms.Select(attrs={'class': 'form-control pasu'}))

    def __init__(self, *args, jenis, **kwargs):
        super().__init__(*args, prefix=jenis, **kwargs)
        self.jenis = jenis

    def folin_lista(self):
        """Liña [(km, folin), ...] (teks) ba template: husi POST karik erru, husi database karik la."""
        if self.is_bound:
            folin = self.data.getlist(f'{self.jenis}-folin')
            km = self.data.getlist(f'{self.jenis}-km') or [str(i) for i in range(1, len(folin) + 1)]
            return list(zip(km, _unidade_lista(self.data, f'{self.jenis}-unidade', len(km)), folin))
        return [(*_linha_teks(r.km), str(r.folin)) for r in tb_tarifa_km.objects.filter(jenis_kendaraan=self.jenis)]

    def clean(self):
        dadus = super().clean()
        dadus['aumenta'] = dadus.get('aumenta') or Decimal('0')
        dadus['pasu_metru'] = dadus.get('pasu_metru') or 1000
        if dadus.get('modu') == 'otomatiku':
            # Otomátiku: folin 1 km de'it iha tabela; km seluk = folin 1 km + aumenta x (km - 1)
            folin_hahu = dadus.get('folin_hahu')
            if not folin_hahu or folin_hahu <= 0:
                raise forms.ValidationError(tradus('erro_tarifa_km'))
            dadus['lista'] = [(Decimal('1'), folin_hahu)]
            if dadus.get('metru_hahu'):
                # 500 m = 0.50 km (metru sa'e ba 10 m)
                dadus['km_hahu'] = (Decimal(dadus['metru_hahu']) / 1000).quantize(Decimal('0.01'))
            dadus['km_hahu'] = dadus.get('km_hahu') or Decimal('1')
            return dadus
        lista = []
        folin_lista = self.data.getlist(f'{self.jenis}-folin')
        # KM kada liña (bele 0.5 = 500 m, 1.5...). La haruka KM: 1, 2, 3... (hanesan uluk)
        km_lista = self.data.getlist(f'{self.jenis}-km') or [str(i) for i in range(1, len(folin_lista) + 1)]
        if len(km_lista) != len(folin_lista):
            raise forms.ValidationError(tradus('erro_tarifa_km'))
        unidade_lista = _unidade_lista(self.data, f'{self.jenis}-unidade', len(km_lista))
        for km_teks, unidade, valor in zip(km_lista, unidade_lista, folin_lista):
            km = _km_unidade(km_teks, unidade)    # 500 m = 0.50 km
            try:
                folin = Decimal(valor.strip().replace(',', '.')).quantize(Decimal('0.01'))
            except InvalidOperation:
                raise forms.ValidationError(tradus('erro_tarifa_km'))
            # KM tenke sa'e (0.5, 1, 1.5, 2...) no folin pozitivu
            if km <= 0 or km > 999 or folin <= 0 or (lista and km <= lista[-1][0]):
                raise forms.ValidationError(tradus('erro_tarifa_km_kareta'))
            lista.append((km, folin))
        if not 1 <= len(lista) <= MAKS_KM_TARIFA:
            raise forms.ValidationError(tradus('erro_tarifa_km'))
        dadus['lista'] = lista
        return dadus

    def save(self):
        with transaction.atomic():
            tb_tarifa_km.objects.filter(jenis_kendaraan=self.jenis).delete()
            tb_tarifa_km.objects.bulk_create([
                tb_tarifa_km(jenis_kendaraan=self.jenis, km=km, folin=folin)
                for km, folin in self.cleaned_data['lista']
            ])
            tb_tarifa_aumenta.objects.update_or_create(
                jenis_kendaraan=self.jenis,
                defaults={'folin_kada_km': self.cleaned_data['aumenta'], 'modu': self.cleaned_data['modu'],
                          'km_hahu': self.cleaned_data.get('km_hahu') or Decimal('1'),
                          'pasu_metru': self.cleaned_data.get('pasu_metru') or 1000})


class KomisaunForm(ErroTetunMixin, forms.ModelForm):
    """Regra kurangu aplikasi (Admin): jenis kendaraan no folin fixu kada viajen."""
    class Meta:
        model = tb_komisaun
        fields = ['jenis_kendaraan', 'folin']
        widgets = {
            'jenis_kendaraan': forms.Select(attrs={'class': 'form-control'}),
            'folin': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
        }

    def clean_folin(self):
        folin = self.cleaned_data.get('folin')
        if folin is None or folin < 0:
            raise forms.ValidationError(tradus('erro_invalidu'))
        return folin

    def validate_unique(self):
        try:
            self.instance.validate_unique(exclude=self._get_validation_exclusions())
        except ValidationError:
            self.add_error('jenis_kendaraan', tradus('komisaun_iha_ona'))


CHAT_FOTO_MAKS = 5 * 1024 * 1024      # foto orijinál maksimu (depois kompresaun ~200-300 KB)
CHAT_AUDIO_MAKS = 2 * 1024 * 1024     # voz maksimu (segundu 60 ~ 0.5-1 MB)
CHAT_AUDIO_SEGUNDU = 60


def _tipu_audio(kabesa):
    """Ekstensaun audio husi bytes dahuluk (la fiar naran file): webm, ogg, m4a (mp4), mp3. None = la'ós audio."""
    if kabesa[:4] == b'\x1aE\xdf\xa3':
        return 'webm'
    if kabesa[:4] == b'OggS':
        return 'ogg'
    if kabesa[4:8] == b'ftyp':
        return 'm4a'
    if kabesa[:3] == b'ID3' or kabesa[:2] in (b'\xff\xfb', b'\xff\xf3', b'\xff\xf2'):
        return 'mp3'
    return None


class AplikasaunForm(ErroTetunMixin, forms.ModelForm):
    """Versaun foun aplikasaun. APK upload: versaun lee husi file rasik (Admin la bele sala hakerek)."""
    class Meta:
        model = tb_aplikasaun
        fields = ['arkivu', 'link', 'link_app_store', 'versaun', 'mensajem', 'obrigatoriu', 'status']
        widgets = {
            'arkivu': forms.FileInput(attrs={'class': 'form-control-file', 'accept': '.apk'}),
            'link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://play.google.com/store/apps/details?id=...'}),
            'link_app_store': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://apps.apple.com/app/...'}),
            'versaun': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '1.0.38'}),
            'mensajem': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'maxlength': 300}),
            'obrigatoriu': forms.CheckboxInput(),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.arkivu_tuan = self.instance.arkivu.name if self.instance.arkivu else ''
        self.initial['link'] = self.instance.link_loja
        for naran in self.fields:
            self.fields[naran].label = tradus(f'lbl_apl_{naran}')
        for naran in ('arkivu', 'link', 'link_app_store', 'versaun', 'obrigatoriu'):
            self.fields[naran].help_text = tradus(f'apl_{naran}_bantuan')

    def clean_link_app_store(self):
        link = (self.cleaned_data.get('link_app_store') or '').strip()
        if link and not link.startswith('https://apps.apple.com/'):
            raise forms.ValidationError(tradus('apl_erro_link_app_store'))
        return link

    def clean_link(self):
        link = self.cleaned_data['link'].strip()
        if '/aplikasaun/' in f'{link}/':       # link pájina download rasik, la'ós Play Store
            if self.files.get('arkivu') or self.arkivu_tuan:
                return ''                      # iha APK: link la presiza
            raise forms.ValidationError(tradus('apl_erro_link_rasik'))
        if link and not link.startswith('https://'):
            raise forms.ValidationError(tradus('apl_erro_link'))
        return link

    def clean(self):
        dadus = super().clean()
        foun = self.files.get('arkivu')
        if foun:
            try:
                pakote, versaun = lee_apk(foun)
            except ApkSala:
                raise forms.ValidationError(tradus('apl_erro_apk'))
            if pakote != f'tl.limoride.limoride_{self.instance.app}':      # ex: APK Driver iha Kliente
                raise forms.ValidationError(tradus('apl_erro_pakote'))
            dadus['versaun'] = versaun
        if dadus.get('versaun') and not versaun_num(dadus['versaun']):
            self.add_error('versaun', tradus('apl_erro_versaun'))
        if dadus.get('status') == 'loke' and not (dadus.get('versaun') and (dadus.get('link') or dadus.get('arkivu'))):
            raise forms.ValidationError(tradus('apl_erro_mamuk'))
        return dadus

    def save(self, commit=True):
        a = super().save(commit)
        if self.arkivu_tuan and self.arkivu_tuan != a.arkivu.name:      # APK tuan: poupa disku server
            try:
                a.arkivu.storage.delete(self.arkivu_tuan)
            except OSError:
                pass
        return a


class FotoDriverForm(ErroTetunMixin, forms.ModelForm):
    """Driver troka nia foto profile rasik: kompresa (maks 800px), rotasaun loos, EXIF (GPS) la rai."""
    FOTO_MAKS = 10 * 1024 * 1024    # kamera telemovel foun: foto boot

    class Meta:
        model = tb_driver
        fields = ['foto_driver']

    def clean_foto_driver(self):
        from PIL import Image, ImageOps
        arkivu = self.files.get('foto_driver')
        if not arkivu or arkivu.size > self.FOTO_MAKS:
            raise forms.ValidationError(tradus('foto_driver_erro'))
        try:
            arkivu.seek(0)
            img = Image.open(arkivu)
            img.draft('RGB', (1600, 1600))      # JPEG boot: poupa memória server
            img = ImageOps.exif_transpose(img).convert('RGB')
            img.thumbnail((800, 800))
        except Exception:
            raise forms.ValidationError(tradus('foto_driver_erro'))
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=85, optimize=True)
        return ContentFile(buf.getvalue(), name='foto.jpg')

    def save(self, commit=True):
        tuan = tb_driver.objects.values_list('foto_driver', flat=True).get(pk=self.instance.pk)
        self.instance.foto_driver = self.cleaned_data['foto_driver']
        self.instance.save(update_fields=['foto_driver'])
        if tuan and tuan != self.instance.foto_driver.name:     # hamoos foto tuan iha disku
            try:
                self.instance.foto_driver.storage.delete(tuan)
            except OSError:
                pass
        return self.instance


class MensajemForm(ErroTetunMixin, forms.ModelForm):
    """Mensajem chat ida: teks, voz (audio) ka foto. Foto kompresa no hamoos EXIF (lokasaun GPS);
    voz koko husi bytes file (la fiar naran ka content-type)."""
    class Meta:
        model = tb_mensajem
        fields = ['tipu', 'teks', 'arkivu', 'duru']

    def clean(self):
        dadus = super().clean()
        tipu = dadus.get('tipu')
        teks = (dadus.get('teks') or '').strip()
        arkivu = self.files.get('arkivu')
        dadus['teks'] = teks
        if tipu == 'teks':
            if not teks:
                raise forms.ValidationError(tradus('chat_erro_mamuk'))
            dadus['arkivu'] = None
        elif tipu == 'foto':
            dadus['arkivu'] = self._foto(arkivu)
        elif tipu == 'audio':
            dadus['arkivu'] = self._audio(arkivu)
            duru = dadus.get('duru') or 0
            dadus['duru'] = max(1, min(duru, CHAT_AUDIO_SEGUNDU))
        return dadus

    def _foto(self, arkivu):
        from PIL import Image, ImageOps
        if not arkivu or arkivu.size > CHAT_FOTO_MAKS:
            raise forms.ValidationError(tradus('chat_erro_foto'))
        try:
            img = Image.open(arkivu)
            img = ImageOps.exif_transpose(img).convert('RGB')   # rotasaun loos; EXIF (GPS) la tuir
            img.thumbnail((1280, 1280))
        except Exception:
            raise forms.ValidationError(tradus('chat_erro_foto'))
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=80, optimize=True)
        return ContentFile(buf.getvalue(), name='foto.jpg')

    def _audio(self, arkivu):
        if not arkivu or arkivu.size > CHAT_AUDIO_MAKS:
            raise forms.ValidationError(tradus('chat_erro_audio'))
        kabesa = arkivu.read(12)
        arkivu.seek(0)
        ext = _tipu_audio(kabesa)
        if not ext:
            raise forms.ValidationError(tradus('chat_erro_audio'))
        return ContentFile(arkivu.read(), name=f'voz.{ext}')

    def save(self, commit=True):
        mensajem = super().save(commit=False)
        mensajem.teks = self.cleaned_data['teks']
        mensajem.duru = self.cleaned_data.get('duru') if mensajem.tipu == 'audio' else None
        if self.cleaned_data.get('arkivu'):
            mensajem.arkivu = self.cleaned_data['arkivu']
        if commit:
            mensajem.save()
        return mensajem


class TempuSimuForm(ErroTetunMixin, forms.ModelForm):
    """Minutu driver tenke simu pedidu (1 - 30)."""
    class Meta:
        model = tb_tempu_simu
        fields = ['minutu']
        widgets = {
            'minutu': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '30', 'step': '1'}),
        }

    def clean_minutu(self):
        minutu = self.cleaned_data['minutu']
        if minutu < 1 or minutu > 30:
            raise forms.ValidationError(tradus('tempu_simu_erro'))
        return minutu


class KontaktuForm(ErroTetunMixin, forms.ModelForm):
    """Kontaktu LIMORIDE ne'ebé hatudu iha website (landing page): telefone, email, fatin, WhatsApp."""
    class Meta:
        model = tb_kontaktu
        fields = ['telefone', 'whatsapp', 'email', 'enderesu']
        widgets = {
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+670 7xxx xxxx', 'inputmode': 'tel'}),
            'whatsapp': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+670 7xxx xxxx', 'inputmode': 'tel'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'info@dililimodia.com'}),
            'enderesu': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dili, Timor-Leste'}),
        }

    def _numeru(self, naran):
        valor = (self.cleaned_data.get(naran) or '').strip()
        if valor and not re.fullmatch(r'\+?[0-9 ()-]{6,30}', valor):
            raise forms.ValidationError(tradus('kontaktu_erro_telefone'))
        return valor

    def clean_telefone(self):
        return self._numeru('telefone')

    def clean_whatsapp(self):
        return self._numeru('whatsapp')


class MultaKanselaForm(ErroTetunMixin, forms.ModelForm):
    """Multa kansela ba jenis kendaraan ida (prefix = jenis): kliente / driver ne'ebé kansela depois driver simu.
    0 = la iha multa."""
    class Meta:
        model = tb_multa_kansela
        fields = ['multa_kliente', 'multa_driver']
        widgets = {
            'multa_kliente': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'multa_driver': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
        }

    def clean(self):
        dadus = super().clean()
        for naran in ('multa_kliente', 'multa_driver'):
            if dadus.get(naran) is not None and dadus[naran] < 0:
                self.add_error(naran, tradus('erro_folin_negativu'))
        return dadus


class ModeluKaretaForm(ErroTetunMixin, forms.ModelForm):
    """Tarifa Kareta (Admin): total kadeira ka merek / modelu no folin bokin. Modu rua:
    - otomátiku: folin kada 1 KM de'it; folin = folin kada KM x distánsia (1 KM $3, 2 KM $6, 3 KM $9);
    - manuál: liña ida-idak ho KM (bele desimál, ex. 1.50 km) no folin + aumenta kada km tan depois liña ikus."""
    folin_hahu = forms.DecimalField(
        min_value=0, max_digits=8, decimal_places=2, required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}))

    class Meta:
        model = tb_modelu_kareta
        fields = ['tipu', 'merek_modelu', 'kadeira_hahu', 'kadeira_to', 'modu', 'km_hahu', 'aumenta_kada_km']
        widgets = {
            'tipu': forms.RadioSelect(),
            'merek_modelu': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Toyota Avanza, Toyota Hilux...'}),
            'kadeira_hahu': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': str(MAKS_KADEIRA)}),
            'kadeira_to': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': str(MAKS_KADEIRA)}),
            'modu': forms.RadioSelect(),
            'km_hahu': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'aumenta_kada_km': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for naran, xave in (('merek_modelu', 'lbl_merek_modelu'), ('aumenta_kada_km', 'lbl_tarifa_aumenta'),
                            ('km_hahu', 'lbl_km_hahu'), ('folin_hahu', 'lbl_folin_kada_km'), ('tipu', 'lbl_tarifa_tuir'),
                            ('kadeira_hahu', 'lbl_kadeira_husi'), ('kadeira_to', 'lbl_kadeira_too')):
            self.fields[naran].label = tradus(xave)
        self.fields['tipu'].choices = [('kadeira', tradus('tipu_tarifa_kadeira')), ('merek', tradus('tipu_tarifa_merek'))]
        self.fields['kadeira_to'].required = False
        self.fields['tipu'].required = False          # la haruka = merek (formuláriu / app tuan)
        if not self.instance.pk and not self.is_bound:
            self.fields['tipu'].initial = 'kadeira'
            self.fields['modu'].initial = 'manual'          # tarifa foun: Hatama kada km (Admin hatama KM no folin rasik)
        self.fields['modu'].choices = [('otomatiku', tradus('modu_otomatiku')), ('manual', tradus('modu_manual'))]
        self.fields['km_hahu'].required = False
        self.fields['aumenta_kada_km'].required = False
        if self.instance.pk and self.instance.modu == 'otomatiku' and not self.is_bound:
            # Folin kada KM: tarifa antigu (distansia dahuluk > 1 km) -> aumenta, ka folin / km se aumenta $0
            primeiru = self.instance.tarifa.first()
            km = self.instance.km_hahu or Decimal('1')
            if primeiru is None:
                kada_km = None
            elif km == 1:
                kada_km = primeiru.folin
            elif self.instance.aumenta_kada_km and self.instance.aumenta_kada_km > 0:
                kada_km = self.instance.aumenta_kada_km
            else:
                kada_km = (primeiru.folin / km).quantize(Decimal('0.01'))
            self.fields['folin_hahu'].initial = kada_km

    def linhas(self):
        """Liña KM + folin (teks) ba template: husi POST karik erru, husi database karik edit (manuál)."""
        if self.is_bound:
            km = self.data.getlist('km')
            return list(zip(km, _unidade_lista(self.data, 'unidade', len(km)), self.data.getlist('folin')))
        if self.instance.pk and self.instance.modu == 'manual':
            return [(*_linha_teks(r.km), str(r.folin)) for r in self.instance.tarifa.all()]
        return [('1', 'km', ''), ('2', 'km', ''), ('3', 'km', '')]

    def clean_merek_modelu(self):
        naran = ' '.join(self.cleaned_data['merek_modelu'].split())
        if tb_modelu_kareta.objects.filter(merek_modelu__iexact=naran).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(tradus('erro_merek_modelu_uza'))
        return naran

    @staticmethod
    def _desimal(valor):
        try:
            return Decimal(str(valor).strip().replace(',', '.')).quantize(Decimal('0.01'))
        except InvalidOperation:
            raise forms.ValidationError(tradus('erro_tarifa_km'))

    def _clean_kadeira(self, dadus):
        """Tipu kadeira: kadeira husi / to'o (ex. 7 - 9) la bele kona ho kategoria kadeira seluk."""
        if dadus.get('tipu') != 'kadeira':
            dadus['kadeira_hahu'] = dadus['kadeira_to'] = None
            return
        hahu, to = dadus.get('kadeira_hahu'), dadus.get('kadeira_to') or dadus.get('kadeira_hahu')
        if not hahu or not (1 <= hahu <= to <= MAKS_KADEIRA):
            raise forms.ValidationError(tradus('erro_kadeira_kategoria'))
        dadus['kadeira_to'] = to
        kona = tb_modelu_kareta.objects.filter(tipu='kadeira', kadeira_hahu__lte=to, kadeira_to__gte=hahu)
        seluk = kona.exclude(pk=self.instance.pk).first()
        if seluk:
            raise forms.ValidationError(f"{tradus('erro_kadeira_kona')}: {seluk.merek_modelu} ({seluk.kadeira_teks()})")

    def clean(self):
        dadus = super().clean()
        dadus['aumenta_kada_km'] = dadus.get('aumenta_kada_km') or Decimal('0')
        dadus['tipu'] = dadus.get('tipu') or 'merek'
        self._clean_kadeira(dadus)
        if dadus.get('modu') == 'otomatiku':
            # Folin 1 KM dahuluk + aumenta kada KM tan (ex. 1 KM $6, +$4: 2 KM $10, 3 KM $14...).
            # Aumenta mamuk / $0 = folin hanesan kada KM (1 KM $3, 2 KM $6, 3 KM $9...)
            folin = dadus.get('folin_hahu')
            if not folin or folin <= 0:
                self.add_error('folin_hahu', tradus('erro_tarifa_km'))
                return dadus
            dadus['km_hahu'] = Decimal('1')
            if dadus['aumenta_kada_km'] <= 0:
                dadus['aumenta_kada_km'] = folin
            self.lista_folin = [(Decimal('1'), folin)]
            return dadus
        # Manuál: folin tenke sa'e tuir distánsia depois liña ikus (aumenta kada km = 0 halo folin hela fixu)
        if dadus['aumenta_kada_km'] <= 0:
            self.add_error('aumenta_kada_km', tradus('erro_aumenta_zero'))
        lista = []
        km_lista = self.data.getlist('km')
        for km_teks, unidade, folin_teks in zip(km_lista, _unidade_lista(self.data, 'unidade', len(km_lista)),
                                                self.data.getlist('folin')):
            km, folin = _km_unidade(km_teks, unidade), self._desimal(folin_teks)   # 500 m = 0.50 km
            # KM tenke sa'e (1.50, 3, 5...) no folin pozitivu
            if km <= 0 or folin <= 0 or (lista and km <= lista[-1][0]):
                raise forms.ValidationError(tradus('erro_tarifa_km_kareta'))
            lista.append((km, folin))
        if not 1 <= len(lista) <= MAKS_KM_TARIFA:
            raise forms.ValidationError(tradus('erro_tarifa_km'))
        dadus['km_hahu'] = dadus.get('km_hahu') or Decimal('1')
        self.lista_folin = lista
        return dadus

    @transaction.atomic
    def save(self, commit=True):
        modelu = super().save()
        modelu.tarifa.all().delete()
        tb_modelu_kareta_km.objects.bulk_create([
            tb_modelu_kareta_km(modelu=modelu, km=km, folin=folin) for km, folin in self.lista_folin])
        return modelu


def _km_teks(km):
    """1.00 -> '1', 1.50 -> '1.5' (input KM)."""
    return format(Decimal(km).normalize(), 'f')


class KoinKonfigForm(ErroTetunMixin, forms.ModelForm):
    """Admin: ativa / la ativa menu Premiu (kliente no driver)."""
    class Meta:
        from .models import tb_koin_konfig
        model = tb_koin_konfig
        fields = ['ativu']
        widgets = {
            'ativu': forms.CheckboxInput(attrs={'class': 'custom-control-input'}),
        }


class PremiuForm(ErroTetunMixin, forms.ModelForm):
    """Admin: premiu (naran + foto + viajen hira atu fitun 5 nakonu) ba kliente ka driver."""
    class Meta:
        from .models import tb_premiu
        model = tb_premiu
        fields = ['ba', 'viajen', 'naran', 'deskrisaun', 'foto', 'status']
        widgets = {
            'ba': forms.Select(attrs={'class': 'form-control'}),
            'viajen': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'step': '1'}),
            'naran': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Faru Kaos LIMORIDE'}),
            'deskrisaun': forms.TextInput(attrs={'class': 'form-control'}),
            'foto': forms.ClearableFileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean_viajen(self):
        viajen = self.cleaned_data.get('viajen')
        if not viajen or viajen < 1:
            raise ValidationError(tradus('erro_premiu_viajen'))
        return viajen


def pedidu_ba_komentariu(user):
    """Viajen 20 ikus husi kliente / driver ne'e (bele hili iha komentáriu kona-ba driver / kliente)."""
    from django.db.models import Q
    return (tb_pedidu.objects.filter(Q(kliente=user) | Q(driver__user=user))
            .select_related('kliente', 'driver').order_by('-id')[:20])


def pedidu_label(p, user):
    """'#12 · 13/12/2026 · Naran ema seluk' (driver haree naran kliente, kliente haree naran driver)."""
    from django.utils import timezone
    if p.driver and p.driver.user_id == user.pk:
        ema = (p.kliente.get_full_name() or p.kliente.username) if p.kliente else ''
    else:
        ema = p.driver.naran_kompletu if p.driver else ''
    return f'#{p.pk} · {timezone.localtime(p.data_pedidu).strftime("%d/%m/%Y")} · {ema}'


def tipu_komentariu(user):
    """Tipu komentáriu ne'ebé uza-na'in bele hili: kliente iha 'viajen' (Problema ho driver), driver lae."""
    from .koin import koin_ba
    from .models import tb_komentariu
    tipu = [v for v, _ in tb_komentariu.TIPU]
    if user is None or koin_ba(user) != 'kliente':
        tipu.remove('viajen')
    return tipu


class KomentariuForm(ErroTetunMixin, forms.ModelForm):
    """Kliente / driver haruka komentáriu ka keixa. Viajen: hili husi viajen rasik de'it. Foto kompresa
    (EXIF / GPS hamoos)."""
    class Meta:
        from .models import tb_komentariu
        model = tb_komentariu
        fields = ['tipu', 'pedidu', 'mensajem', 'foto']
        widgets = {
            'tipu': forms.Select(attrs={'class': 'form-control'}),
            'pedidu': forms.Select(attrs={'class': 'form-control'}),
            'mensajem': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'maxlength': 2000}),
            'foto': forms.ClearableFileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        lista = list(pedidu_ba_komentariu(user)) if user else []
        self.fields['pedidu'].queryset = tb_pedidu.objects.filter(pk__in=[p.pk for p in lista])
        self.fields['pedidu'].choices = [('', '---------')] + [(p.pk, pedidu_label(p, user)) for p in lista]
        # 'Problema ho driver' + hili viajen: kliente de'it (driver la fó komentáriu kona-ba driver)
        tipu = tipu_komentariu(user)
        self.fields['tipu'].choices = [(v, tradus(f'komentariu_tipu_{v}')) for v in tipu]
        if 'viajen' not in tipu:
            del self.fields['pedidu']

    def clean_mensajem(self):
        teks = (self.cleaned_data.get('mensajem') or '').strip()
        if not teks:
            raise ValidationError(tradus('komentariu_erro_mamuk'))
        return teks

    def clean(self):
        dadus = super().clean()
        if dadus.get('tipu') != 'viajen':
            dadus['pedidu'] = None          # viajen hili de'it ba 'Problema ho driver'
        return dadus

    def clean_foto(self):
        from PIL import Image, ImageOps
        arkivu = self.cleaned_data.get('foto')
        if not arkivu or not hasattr(arkivu, 'size') or arkivu == self.initial.get('foto'):
            return arkivu
        if arkivu.size > TAMANU_MAKS:
            raise ValidationError(tradus('chat_erro_foto'))
        try:
            arkivu.seek(0)
            img = ImageOps.exif_transpose(Image.open(arkivu)).convert('RGB')
            img.thumbnail((1600, 1600))
        except Exception:
            raise ValidationError(tradus('chat_erro_foto'))
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=80, optimize=True)
        return ContentFile(buf.getvalue(), name='foto.jpg')


class KomentariuRespostaForm(ErroTetunMixin, forms.ModelForm):
    """Admin / Staff: hatán komentáriu no muda status."""
    class Meta:
        from .models import tb_komentariu
        model = tb_komentariu
        fields = ['status', 'resposta']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'resposta': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'maxlength': 2000}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].choices = [(v, tradus(f'komentariu_status_{v}')) for v, _ in self.fields['status'].choices]
