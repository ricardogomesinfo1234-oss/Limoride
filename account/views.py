import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.models import Group, User
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.core.cache import cache
from django.core.mail import send_mail
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.template.loader import render_to_string
from django.urls import reverse_lazy

from Main.lian import tradus
from .decorators import allowed_users, anauthenticated_user, grupu_user, GRUPU_INTERNU, DRIVER, OWNER
from .forms import EmailKonfirmaForm, KlienteForm, KodigguForm, NadaForm, TamaForm, TrokaPasswordForm
from .aparellu import aparellu_konfia, email_subar, husu_konfirmasaun, presiza_konfirma, tau_kookie
from .models import NADA_LISTA, tb_aparellu, tb_kliente, tb_kodigu, tb_log, tb_nada, tb_notifikasaun_staff
from .seguransa import KOOKIE_SAI, PERANGKAT_SEGUNDU, email_reservadu, ip_kliente, kliente_perangkat, konta_tentativa, liu_limite, tau_perangkat

BACKEND = 'account.backends.EmailBackend'
logger = logging.getLogger(__name__)


def tama_perangkat(request, kliente):
    """Login kliente ho sesaun naruk (tinan 1)."""
    login(request, kliente, backend=BACKEND)
    request.session.set_expiry(settings.SESAUN_KLIENTE_SEGUNDU)
    tb_log.rai(request, 'login_kliente', 'Kliente tama', user=kliente)


def _haruka_kodigu(user):
    """Kria kodigu foun no haruka ba email. Retorna False se email la sai.
    Email: testu + HTML (kodigu iha assuntu): Gmail la tau iha Spam fasil liu."""
    kodigu = tb_kodigu.kria(user)
    isi = tradus('email_kodigu_isi') % {
        'naran': user.first_name or user.email, 'kodigu': kodigu, 'minutu': settings.KODIGU_VALIDU_MINUTU}
    linha = [l for l in isi.splitlines() if l.strip()]
    html = render_to_string('Konta/email_kodigu.html', {
        'kodigu': kodigu,
        'saudasaun': linha[0] if linha else '',
        'testu_kodigu': linha[1].replace(kodigu, '').strip() if len(linha) > 1 else '',
        'testu_validu': ' '.join(linha[2:]),
        'rodape': tradus('email_kodigu_rodape'),
    })
    isi = f"{isi}\n\n{tradus('email_kodigu_rodape')}\n\nLIMORIDE - Timor-Leste"
    try:
        send_mail(
            subject=f"{kodigu} - {tradus('email_kodigu_assuntu')}",
            message=isi,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html,
        )
    except Exception:
        # Email la sai (SMTP sala/internet): la halo kliente hetan erro 500, maibé hakerek iha log server
        logger.exception('Falla haruka email kodigu ba %s', user.email)
        return False
    return True


def mensajem_email_falha():
    """Email kodigu la sai. Kodigu hatudu iha painel (KODIGU_HATUDU_PAINEL=1): kliente husu kodigu ba Admin/Staff."""
    return 'kodigu_husu_admin' if settings.KODIGU_HATUDU_PAINEL else 'email_kodigu_falha'


@anauthenticated_user
def rejistu_kliente(request):
    """Pájina dahuluk: kliente hakerek naran kompletu + email, kodigu haruka automátiku ba email, depois tama.
    Perangkat ne'ebé hatene kliente ona la hatudu formuláriu ne'e fali: ba pájina kodigu kedas
    (?foun=1 = hakarak rejistu ho email seluk)."""
    if request.method == 'GET' and not request.GET.get('foun'):
        kliente = kliente_perangkat(request)
        if kliente:
            if not request.COOKIES.get(KOOKIE_SAI):
                return redirect('home')      # home hatama direta
            request.session['konfirma_user'] = kliente.pk
            return redirect('konfirma_kodigu')
    if request.method == 'POST':
        form = KlienteForm(request.POST)
        # Limite 10 rejistu/oras kada IP: proteje husi spam email no konta falsu
        if liu_limite(request, 'rejistu', 10, 60 * 60):
            form.add_error(None, tradus('erro_limite'))
            return render(request, 'Home/rejistu.html', {'form': form}, status=429)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.filter(email__iexact=email).first() or User.objects.filter(username__iexact=email).first()
            telefone = {
                'nasaun': form.cleaned_data['nasaun'],
                'kodigu_nasaun': form.kodigu_nasaun,
                'numeru_telefone': form.cleaned_data['numeru_telefone'],
            }
            request.session.pop('telefone_foun', None)
            if user is None:
                user = User.objects.create_user(
                    username=email, email=email, first_name=form.cleaned_data['naran_kompletu'][:150])
                user.groups.add(Group.objects.get_or_create(name='Kliente')[0])
                tb_notifikasaun_staff.objects.create(kliente=user)  # staff simu notifikasaun
                tb_kliente.objects.create(user=user, **telefone)
            elif not user.groups.filter(name='Kliente').exists() or not user.is_active:
                # Email konta seluk (driver/admin/blokeadu): la hatudu erro (atu ema la hatene email ne'e iha),
                # la haruka kodigu, la hatama konta ne'e ba sesaun. Pájina konfirmasaun palsu de'it.
                request.session.pop('konfirma_user', None)
                request.session.pop('email_konfirmadu', None)
                request.session['konfirma_palsu'] = email
                return redirect('konfirma_kodigu')
            else:
                # Konta iha ona: telefone foun rai de'it depois kodigu loos (ema seluk la bele troka)
                request.session['telefone_foun'] = telefone
            # Ba kedas pájina kodigu: kodigu haruka automátiku ba email ne'ebé foin hakerek
            request.session.pop('konfirma_palsu', None)
            request.session['konfirma_user'] = user.pk
            request.session['email_konfirmadu'] = user.pk
            return redirect('konfirma_kodigu')
    else:
        form = KlienteForm()
    return render(request, 'Home/rejistu.html', {'form': form})


@anauthenticated_user
def tama_kliente(request):
    """Tama (login) ba kliente ne'ebé iha konta ona, bele husi telemóvel seluk: email de'it -> kodigu ba email.
    Email la hetan/konta seluk: pájina hanesan (kodigu la haruka), atu ema la hatene email ida iha ka lae."""
    if request.method == 'POST':
        form = TamaForm(request.POST)
        if liu_limite(request, 'tama', 10, 60 * 60):
            form.add_error(None, tradus('erro_limite'))
            return render(request, 'Home/tama.html', {'form': form}, status=429)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.filter(email__iexact=email).first() or User.objects.filter(username__iexact=email).first()
            kliente_loos = (user is not None and user.is_active and not email_reservadu(email)
                            and user.groups.filter(name='Kliente').exists())
            request.session.pop('konfirma_user', None)
            request.session.pop('konfirma_palsu', None)
            if kliente_loos:
                request.session['konfirma_user'] = user.pk       # kodigu haruka bainhira pájina konfirmasaun loke
                request.session['email_konfirmadu'] = user.pk    # email ne'e hakerek ona iha ne'e: la husu fali
            else:
                request.session['konfirma_palsu'] = email
            return redirect('konfirma_kodigu')
    else:
        form = TamaForm()
    return render(request, 'Home/tama.html', {'form': form})


@anauthenticated_user
def konfirma_kodigu(request):
    user = User.objects.filter(pk=request.session.get('konfirma_user')).first()
    palsu = request.session.get('konfirma_palsu')
    if user is None and palsu:
        # Email konta seluk: pájina hanesan, maibé kodigu la iha no la bele tama
        form = KodigguForm(request.POST or None)
        if request.method == 'POST' and form.is_valid():
            liu_limite(request, 'konfirma', 30, 15 * 60)
            form.add_error('kodigu', tradus('erro_kodigu'))
        return render(request, 'Home/konfirma.html', {
            'form': form, 'email': palsu, 'espera': settings.KODIGU_ESPERA_SEGUNDU,
            'validu_segundu': settings.KODIGU_VALIDU_MINUTU * 60})
    if user is None:
        return redirect('rejistu_kliente')
    # Verifika email molok kodigu haruka: kliente tenke hakerek fila email rejistu (instala/instala fali/perangkat)
    if request.session.get('email_konfirmadu') != user.pk:
        form_email = EmailKonfirmaForm(request.POST if request.method == 'POST' else None)
        if request.method == 'POST':
            if liu_limite(request, 'konfirma_email', 10, 15 * 60):
                form_email.add_error(None, tradus('erro_limite'))
            elif form_email.is_valid():
                if form_email.cleaned_data['email'] == (user.email or '').strip().lower():
                    request.session['email_konfirmadu'] = user.pk
                    return redirect('konfirma_kodigu')
                form_email.add_error('email', tradus('erro_email_la_hanesan'))
        return render(request, 'Home/konfirma_email.html', {'form': form_email})
    # Seidauk iha kodigu ativu: haruka automátiku ba email. Dala dahuluk = kodigu foun; hotu ona (liu minutu 3)
    # = kodigu antigu hotu, haruka foun no kliente tenke konfirma fali.
    if not tb_kodigu.segundu_sei(user):
        dahuluk = not tb_kodigu.objects.filter(user=user).exists()
        if _haruka_kodigu(user):
            messages.success(request, 'kodigu_haruka_ona' if dahuluk else 'kodigu_hotu_foun')
        else:
            messages.error(request, mensajem_email_falha())
        if request.method == 'POST':
            return redirect('konfirma_kodigu')
    if request.method == 'POST':
        form = KodigguForm(request.POST)
        if liu_limite(request, 'konfirma', 30, 15 * 60):
            form.add_error(None, tradus('erro_limite'))
        elif form.is_valid():
            if tb_kodigu.verifika(user, form.cleaned_data['kodigu']):
                request.session.pop('konfirma_user', None)
                request.session.pop('email_konfirmadu', None)
                telefone = request.session.pop('telefone_foun', None)
                if telefone:
                    tb_kliente.objects.update_or_create(user=user, defaults=telefone)
                # Aplikasaun kliente la husu kodigu fali: sesaun naruk no perangkat hatene kliente ne'e
                tama_perangkat(request, user)
                resposta = tau_perangkat(redirect('home'), user)
                resposta.delete_cookie(KOOKIE_SAI)
                return resposta
            form.add_error('kodigu', tradus('erro_kodigu'))
    else:
        form = KodigguForm()
    return render(request, 'Home/konfirma.html', {
        'form': form, 'email': user.email, 'espera': tb_kodigu.sei_espera(user),
        'validu_segundu': tb_kodigu.segundu_sei(user)})


@anauthenticated_user
def haruka_kodigu_fali(request):
    user = User.objects.filter(pk=request.session.get('konfirma_user')).first()
    if user is None and request.session.get('konfirma_palsu') and request.method == 'POST':
        messages.error(request, 'kodigu_hein')
        return redirect('konfirma_kodigu')
    if user is None or request.method != 'POST':
        return redirect('rejistu_kliente')
    if request.session.get('email_konfirmadu') != user.pk:       # email seidauk verifika: la haruka kodigu
        return redirect('konfirma_kodigu')
    if tb_kodigu.sei_espera(user) or liu_limite(request, 'haruka_fali', 10, 60 * 60):
        messages.error(request, 'kodigu_hein')
    else:
        haruka = _haruka_kodigu(user)
        tb_notifikasaun_staff.objects.create(jenis='kodigu', kliente=user)   # staff/admin haree: kliente haruka fali
        if haruka:
            messages.success(request, 'kodigu_haruka_ona')
        else:
            messages.error(request, mensajem_email_falha())
    return redirect('konfirma_kodigu')


def logout_view(request):
    if request.user.is_authenticated:
        tb_log.rai(request, 'logout')
    painel = getattr(request, 'zona', '') == 'painel'
    kliente = request.user.is_authenticated and not painel
    logout(request)
    # Kliente: la ba formuláriu rejistu (rejistu ona); home hatudu pájina kodigu ba perangkat ne'ebé hatene ona
    resposta = redirect('login' if painel else 'home')
    if kliente:
        resposta.set_cookie(KOOKIE_SAI, '1', max_age=PERANGKAT_SEGUNDU, httponly=True, samesite='Lax')
    return resposta


class LoginPainelView(LoginView):
    """Login staff/driver (painel de'it). Limite tentativa sala, log, no sesaun kurtu."""
    template_name = 'Home/login.html'
    redirect_authenticated_user = True

    def _kunci(self):
        username = self.request.POST.get('username', '').strip().lower()
        return f'login_sala:{ip_kliente(self.request)}:{username}'

    def post(self, request, *args, **kwargs):
        if konta_tentativa(self._kunci(), settings.LOGIN_BLOKU_SEGUNDU, tambah=False) >= settings.LOGIN_TENTATIVA_MAKS:
            tb_log.rai(request, 'login_bloku', 'Tentativa liu limite', naran=request.POST.get('username', '')[:150])
            return self.render_to_response(self.get_context_data(form=self.get_form(), bloku=True), status=429)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.get_user()
        if grupu_user(user) not in GRUPU_INTERNU + [DRIVER, OWNER]:
            # Kliente ka konta la iha grupu la bele tama painel
            form.add_error(None, tradus('login_sala'))
            return self.form_invalid(form)
        cache.delete(self._kunci())
        if presiza_konfirma(user) and not aparellu_konfia(self.request, user):
            # Browser foun: email ba na'in konta; login kontinua de'it bainhira na'in konfirma
            aparellu = husu_konfirmasaun(self.request, user)
            if aparellu is None:
                tb_log.rai(self.request, 'login_hein', 'Email konfirmasaun la sai', user=user)
                form.add_error(None, tradus('aparellu_email_falha'))
                return self.render_to_response(self.get_context_data(form=form, email_falha=True))
            self.request.session['login_hein'] = aparellu.pk
            self.request.session['login_hein_next'] = self.get_success_url()
            tb_log.rai(self.request, 'login_hein', f'Browser foun hein konfirmasaun: {aparellu.naran_browser()}',
                       user=user)
            return redirect('login_hein')
        resposta = super().form_valid(form)
        _sesaun_painel(self.request, user)
        return resposta

    def form_invalid(self, form):
        konta_tentativa(self._kunci(), settings.LOGIN_BLOKU_SEGUNDU)
        tb_log.rai(self.request, 'login_sala', 'Login sala', naran=self.request.POST.get('username', '')[:150])
        return super().form_invalid(form)


def _sesaun_painel(request, user):
    request.session.set_expiry(
        settings.SESAUN_DRIVER_SEGUNDU if grupu_user(user) == DRIVER else settings.SESAUN_PAINEL_SEGUNDU)
    tb_log.rai(request, 'login', f'Login {grupu_user(user)}', user=user)


def _aparellu_hein(request):
    pk = request.session.get('login_hein')
    return tb_aparellu.objects.select_related('user').filter(pk=pk).first() if pk else None


def login_hein(request):
    """Browser foun hein na'in konta konfirma iha email (pájina husu status kada segundu 3)."""
    aparellu = _aparellu_hein(request)
    if aparellu is None:
        return redirect('login')
    return render(request, 'Home/login_hein.html', {
        'aparellu': aparellu, 'email': email_subar(aparellu.user.email),
        'minutu': settings.APARELLU_KONFIRMA_MINUTU,
    })


def login_hein_json(request):
    """Status konfirmasaun. Aprova: login kedas, tau kookie browser konfia, fila 'next'."""
    aparellu = _aparellu_hein(request)
    if aparellu is None:
        return JsonResponse({'status': 'la_iha'})
    status = aparellu.status
    if status == 'hein' and aparellu.liu_tempu():
        status = 'liu_tempu'
    if status != 'aprova':
        if status != 'hein':
            request.session.pop('login_hein', None)
        return JsonResponse({'status': status})
    user = aparellu.user
    if not user.is_active:
        request.session.pop('login_hein', None)
        return JsonResponse({'status': 'rejeita'})
    next_url = request.session.get('login_hein_next') or '/'
    login(request, user, backend=BACKEND)
    request.session.pop('login_hein', None)
    request.session.pop('login_hein_next', None)
    _sesaun_painel(request, user)
    return tau_kookie(JsonResponse({'status': 'aprova', 'next': next_url}), aparellu)


def login_konfirma(request, token):
    """Link iha email: na'in konta hili 'Sin, ha'u mak tama' ka 'La'ós ha'u' (POST; GET hatudu pergunta de'it,
    nune'e programa email ne'ebé loke link automátiku la aprova)."""
    aparellu = get_object_or_404(tb_aparellu.objects.select_related('user'), token=token)
    if request.method == 'POST' and aparellu.status == 'hein' and not aparellu.liu_tempu():
        aprova = request.POST.get('aksaun') == 'aprova'
        aparellu.status = 'aprova' if aprova else 'rejeita'
        aparellu.data_konfirma = timezone.now()
        aparellu.save(update_fields=['status', 'data_konfirma'])
        tb_log.rai(request, 'login_konfirma' if aprova else 'login_rejeita',
                   f"{'Aprova' if aprova else 'Rejeita'} browser: {aparellu.naran_browser()} ({aparellu.ip})",
                   user=aparellu.user)
        return redirect('login_konfirma', token=token)
    return render(request, 'Home/login_konfirma.html', {
        'aparellu': aparellu, 'liu_tempu': aparellu.status == 'hein' and aparellu.liu_tempu(),
    })


class TrokaPasswordView(PasswordChangeView):
    form_class = TrokaPasswordForm
    template_name = 'Home/troka_password.html'
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        messages.success(self.request, 'password_troka_ok')
        tb_log.rai(self.request, 'troka_password', 'Troka password rasik')
        resposta = super().form_valid(form)
        # Driver troka ona password rasik: menu no butaun ativu fali, ba dashboard
        driver = getattr(self.request.user, 'driver', None)
        if driver and driver.troka_password:
            driver.troka_password = False
            driver.save(update_fields=['troka_password'])
            return redirect('driver_dashboard')
        return resposta


@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
def nada_konfigurasaun(request):
    """Hili nada notifikasaun. Hili de'it = rai automátiku (JS haruka fetch); la presiza klik butaun ativa."""
    nada, _ = tb_nada.objects.get_or_create(user=request.user)
    auto = request.headers.get('X-Requested-With') == 'fetch'
    if request.method == 'POST':
        form = NadaForm(request.POST, instance=nada)
        if form.is_valid():
            form.save()
            if auto:
                return JsonResponse({'ok': True, 'nada_pedidu': nada.nada_pedidu, 'nada_chat': nada.nada_chat})
            messages.success(request, 'nada_rai_ona')
            return redirect('nada_konfigurasaun')
        if auto:
            return JsonResponse({'erro': tradus('nada_erro')}, status=400)
    else:
        form = NadaForm(instance=nada)
    return render(request, 'Konta/nada.html', {'form': form, 'nada_lista': NADA_LISTA, 'nada': nada})
