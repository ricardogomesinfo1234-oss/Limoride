from django import forms
from django.contrib.auth.models import User

from Main.forms_tetun import ErroTetunMixin
from Main.lian import tradus
from account.seguransa import email_reservadu
from .models import lokasaun_dadus, tb_driver, tb_kareta_taksi, tb_pedidu, tb_tarifa

TAMANU_MAKS = 5 * 1024 * 1024


class DriverForm(ErroTetunMixin, forms.ModelForm):
    """Login driver = email ativu; password inisiál = settings.DRIVER_PASSWORD_BASE."""

    class Meta:
        model = tb_driver
        fields = [
            'naran_kompletu', 'data_moris', 'sexu', 'municipiu', 'postu', 'suku', 'aldeia',
            'hela_fatin', 'email', 'numeru_telefone',
            'jenis_kendaraan', 'merek_motor', 'naran_motor', 'plat_motor', 'tipu_sim',
            'foto_driver', 'foto_motor', 'foto_sim', 'dokumentu_motor',
            'merek_kareta', 'naran_dono_kareta', 'foto_kareta', 'dokumentu_kareta', 'kadeira_kareta',
        ]
        widgets = {
            'jenis_kendaraan': forms.Select(attrs={'class': 'form-control'}),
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # SIM tenke hili A1 ka A2 (la iha opsaun mamuk "---------")
        self.fields['tipu_sim'].choices = [('A1', 'A1'), ('A2', 'A2')]
        # Jenis kendaraan: la obrigatóriu; se la hili, default = ojek (motor)
        self.fields['jenis_kendaraan'].required = False
        # Field motor & kareta: obrigatóriu tuir jenis_kendaraan, valida iha clean()
        for naran in ('merek_motor', 'naran_motor', 'merek_kareta', 'naran_dono_kareta', 'foto_kareta', 'dokumentu_kareta'):
            self.fields[naran].required = False
        # Kareta: kadeira kareta ida-idak & jumlah kareta hira mak registu (taksi de'it)
        self.fields['kadeira_kareta'] = forms.TypedChoiceField(
            choices=[('', '---')] + [(n, str(n)) for n in range(2, 9)], coerce=int, empty_value=None,
            required=False, label='Kadeira',
        )
        self.fields['jumlah_kareta'] = forms.TypedChoiceField(
            choices=[(n, str(n)) for n in range(1, 11)], coerce=int, required=False, initial=1,
            label='Jumlah Kareta',
        )
        if self.instance.pk and not self.is_bound:
            self.fields['jumlah_kareta'].initial = 1 + self.instance.kareta_tambahan.count()
        for naran in ('kadeira_kareta', 'jumlah_kareta'):
            self.fields[naran].widget.attrs['class'] = 'form-control'
        # Seksu: Mane (por defeitu) ka Feto, tradús tuir lian ne'ebé hili
        self.fields['sexu'].choices = [('Mane', tradus('sexu_Mane')), ('Feto', tradus('sexu_Feto'))]
        self.lokasaun = lokasaun_dadus()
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
        """Dadus kareta tambahan (#2..#N) ba JS: husi POST karik erru, husi database karik edit."""
        if self.is_bound:
            n = _int_ou(self.data.get('jumlah_kareta'), 1)
            return [{
                'numero': i,
                'merek': self.data.get(f'kareta_{i}_merek', ''),
                'kadeira': self.data.get(f'kareta_{i}_kadeira', ''),
                'plat': self.data.get(f'kareta_{i}_plaka', ''),
                'dono': self.data.get(f'kareta_{i}_dono', ''),
                'dok_nome': '',
            } for i in range(2, n + 1)]
        if self.instance.pk:
            return [{
                'numero': k.numero, 'merek': k.merek_kareta, 'kadeira': k.kadeira,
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
                old = existing.get(i)
                merek = self.data.get(f'kareta_{i}_merek', '').strip()
                kadeira_i = self.data.get(f'kareta_{i}_kadeira', '')
                plat = self.data.get(f'kareta_{i}_plaka', '').strip().upper()
                dono = self.data.get(f'kareta_{i}_dono', '').strip()
                foto = self.files.get(f'kareta_{i}_foto') or (old.foto_kareta.name if old and old.foto_kareta else None)
                dok = self.files.get(f'kareta_{i}_dokumentu') or (old.dokumentu_kareta.name if old else None)

                falta = not (merek and kadeira_i in [str(k) for k in range(2, 9)] and plat and dono and dok)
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
                    'numero': i, 'merek': merek, 'kadeira': int(kadeira_i), 'plat': plat, 'dono': dono,
                    'foto': foto, 'dok': dok,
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
        fields = ['foti_lat', 'foti_lng', 'destinu_lat', 'destinu_lng', 'destinu_deskrisaun', 'tipu_viajen']
        widgets = {
            'tipu_viajen': forms.RadioSelect(),
            'foti_lat': forms.HiddenInput(),
            'foti_lng': forms.HiddenInput(),
            'destinu_lat': forms.HiddenInput(),
            'destinu_lng': forms.HiddenInput(),
            'destinu_deskrisaun': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean(self):
        dadus = super().clean()
        for naran, limite in (('foti_lat', 90), ('destinu_lat', 90), ('foti_lng', 180), ('destinu_lng', 180)):
            valor = dadus.get(naran)
            if valor is not None and abs(valor) > limite:
                self.add_error(naran, tradus('erro_koordenada'))
        return dadus


class TarifaForm(ErroTetunMixin, forms.ModelForm):
    class Meta:
        model = tb_tarifa
        fields = ['aluga_loron']
        widgets = {
            'aluga_loron': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
        }

    def clean_aluga_loron(self):
        folin = self.cleaned_data['aluga_loron']
        if folin < 0:
            raise forms.ValidationError('Folin la bele ki\'ik liu 0.')
        return folin

