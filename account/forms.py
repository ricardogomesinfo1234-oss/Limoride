from django import forms
from django.conf import settings
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User

from Main.forms_tetun import ErroTetunMixin, valida_password
from Main.kodigu_nasaun import KODIGU_BA_NASAUN, NASAUN_KODIGU, bandeira
from Main.lian import tradus

from .models import tb_nada
from .email_temporariu import email_temporariu
from .seguransa import email_reservadu


class KlienteForm(ErroTetunMixin, forms.Form):
    """Kliente de'it hakerek naran kompletu no email ativu; kodigu konfirmasaun haruka ba email."""
    naran_kompletu = forms.CharField(
        label='Naran Kompletu', max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'autofocus': True}))
    email = forms.EmailField(
        label='Email', max_length=150, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    nasaun = forms.ChoiceField(
        label='Kodigu Telefone', initial='Timor-Leste',
        choices=[(nome, f'{bandeira(iso)} {kodigu}') for nome, kodigu, iso in NASAUN_KODIGU],
        widget=forms.Select(attrs={'class': 'form-control'}))
    numeru_telefone = forms.CharField(
        label='Numeru Telefone', max_length=15,
        widget=forms.TextInput(attrs={'class': 'form-control', 'inputmode': 'tel', 'placeholder': '77000000'}))

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email_temporariu(email):
            # Email temporáriu (temp mail / 10minutemail...) la simu: tenke email rasik ne'ebé uza beibeik
            raise forms.ValidationError(tradus('erro_email_temporariu'))
        if email_reservadu(email):
            raise forms.ValidationError(tradus('erro_email_uza'))
        return email

    def clean_numeru_telefone(self):
        numeru = ''.join(self.cleaned_data['numeru_telefone'].split())
        if not numeru.isdigit() or not 6 <= len(numeru) <= 15:
            raise forms.ValidationError('Hakerek numeru telefone ho numeru de\'it (6-15 dígitu).')
        return numeru

    @property
    def kodigu_nasaun(self):
        return KODIGU_BA_NASAUN.get(self.cleaned_data.get('nasaun', ''), '')

    def clean_naran_kompletu(self):
        return ' '.join(self.cleaned_data['naran_kompletu'].split())


class TamaForm(ErroTetunMixin, forms.Form):
    """Kliente ne'ebé iha konta ona (telemóvel seluk): email de'it, depois kodigu konfirmasaun ba email."""
    email = forms.EmailField(
        label='Email', max_length=150,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'autofocus': True, 'autocomplete': 'email',
                                       'autocapitalize': 'none', 'autocorrect': 'off'}))

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class EmailKonfirmaForm(ErroTetunMixin, forms.Form):
    """Kliente hakerek fila email rejistu molok kodigu haruka (verifika email ne'e nian rasik)."""
    email = forms.EmailField(
        label='Email', max_length=150,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'autofocus': True, 'autocomplete': 'off',
                                       'autocapitalize': 'none', 'autocorrect': 'off'}))

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class KontaForm(ErroTetunMixin, forms.Form):
    """Superadmin kria konta Admin ka Staff (login ho email + password inisiál)."""
    naran_kompletu = forms.CharField(
        label='Naran Kompletu', max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'autofocus': True}))
    email = forms.EmailField(
        label='Email', max_length=150, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    grupu = forms.ChoiceField(
        label='Grupu', choices=[('Admin', 'Admin'), ('Staff', 'Staff')],
        widget=forms.Select(attrs={'class': 'form-control'}))
    password = forms.CharField(
        label='Password Inisiál', widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}))
    # Staff: munisípiu ne'ebé nia kaer (haree / jere driver iha munisípiu ne'e de'it). Admin: la presiza (haree hotu)
    munisipiu = forms.ModelChoiceField(
        label='Munisípiu (Staff)', queryset=None, required=False,
        widget=forms.Select(attrs={'class': 'form-control'}))

    def __init__(self, *args, grupu_bele=('Admin', 'Staff'), **kwargs):
        from Ojek.models import tb_munisipiu
        super().__init__(*args, **kwargs)
        # Superadmin bele kria Admin no Staff; Admin bele kria Staff de'it
        self.fields['grupu'].choices = [(g, g) for g in grupu_bele]
        self.fields['munisipiu'].queryset = tb_munisipiu.objects.all()

    def clean(self):
        dadus = super().clean()
        if dadus.get('grupu') == 'Staff' and not dadus.get('munisipiu'):
            self.add_error('munisipiu', tradus('erro_staff_munisipiu'))
        return dadus

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email_reservadu(email) or User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError(tradus('erro_email_uza'))
        return email

    def clean_naran_kompletu(self):
        return ' '.join(self.cleaned_data['naran_kompletu'].split())

    def clean_password(self):
        return valida_password(self.cleaned_data['password'])


class KodigguForm(ErroTetunMixin, forms.Form):
    kodigu = forms.RegexField(
        regex=r'^\s*\d{6}\s*$', label='Kodigu', max_length=12,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg text-center', 'inputmode': 'numeric',
            'autocomplete': 'one-time-code', 'maxlength': 6, 'autofocus': True}))


class TrokaPasswordForm(ErroTetunMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for kampu in self.fields.values():
            kampu.widget.attrs.setdefault('class', 'form-control')
        self.error_messages = {
            **self.error_messages,
            'password_incorrect': tradus('erro_password_tuan'),
            'password_mismatch': tradus('erro_password_la_hanesan'),
        }

    def clean_new_password2(self):
        # Django 5.1+: PasswordChangeForm la iha tan clean_new_password2 (konfirmasaun iha clean())
        password2 = self.cleaned_data.get('new_password2')
        # Password foun la bele hanesan password default (DRIVER_PASSWORD_BASE) ka password tuan
        if password2 and (password2 in {settings.DRIVER_PASSWORD_BASE, settings.DRIVER_PASSWORD_TUAN} - {''}
                          or password2 == self.cleaned_data.get('old_password')):
            raise forms.ValidationError(tradus('erro_password_default'))
        valida_password(password2)
        return password2


class NadaForm(forms.ModelForm):
    """Hili nada notifikasaun (pedidu no chat). Pájina rai automátiku bainhira hili (JS)."""
    class Meta:
        model = tb_nada
        fields = ['nada_pedidu', 'nada_chat']
        widgets = {
            'nada_pedidu': forms.RadioSelect(),
            'nada_chat': forms.RadioSelect(),
        }
