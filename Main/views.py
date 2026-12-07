import json

from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.views.static import serve
from django.shortcuts import render, redirect
from django.templatetags.static import static
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from django.views.decorators.http import require_POST

from account.decorators import GRUPU_INTERNU, OWNER, grupu_user
from datetime import timedelta

from django.utils import timezone

from account.models import tb_log
from account.seguransa import KOOKIE_SAI, kliente_perangkat
from account.views import tama_perangkat
from Ojek.distansia import tarifa_json
from Ojek.multa import total_deve
from .context_processors import versi_aset
from .lian import LISTA_LIAN
from .zona import MEDIA_KLIEN, bele_haree_media


def home(request):
    """Kliente: mapa ojek ativu. Admin no Driver direta ba pájina servisu. Ema la login: tenke rejistu/login dahuluk."""
    painel = request.zona == 'painel'
    if not request.user.is_authenticated:
        if not painel:
            if request.session.get('konfirma_user') or request.session.get('konfirma_palsu'):
                return redirect('konfirma_kodigu')   # aplikasaun foun instala: tenke konfirma kodigu
            kliente = kliente_perangkat(request)
            if kliente:
                if not request.COOKIES.get(KOOKIE_SAI):
                    # Perangkat konfirma ona: tama direta ba aplikasaun, la haruka kodigu fali
                    tama_perangkat(request, kliente)
                    return redirect('home')
                # Depois logout: kodigu de'it, la husu naran + email fali
                request.session['konfirma_user'] = kliente.pk
                return redirect('konfirma_kodigu')
        return redirect('login' if painel else 'rejistu_kliente')
    grupu = grupu_user(request.user)
    if painel:
        # Superadmin mós tama pájina sistema; Django admin liu husi menu ka /admin/ (login rasik)
        if grupu in GRUPU_INTERNU:
            return redirect('mapa_admin')
        if grupu == 'Driver':
            return redirect('driver_dashboard')
        if grupu == OWNER:
            return redirect('owner_dashboard')
        # Kliente ka konta la iha grupu la bele tama painel
        logout(request)
        return redirect('login')
    if grupu != 'Kliente':
        # Staff/driver la tama aplikasaun kliente
        logout(request)
        return redirect('rejistu_kliente')
    return render(request, 'Home/home.html', {
        # Tarifa tuir KM (Admin hatama): motor ba bokin direta iha mapa, kareta ba folin hahú iha kartaun
        'tarifa_ojek_json': tarifa_json('ojek'),
        'tarifa_taksi_json': tarifa_json('taksi'),
        # Multa kansela ne'ebé kliente seidauk selu (selu ba driver iha viajen tuir mai)
        'multa_deve': total_deve(request.user),
        # Kliente iha pedidu la'o hela: modal "driver besik liu" la loke automatiku
        'iha_pedidu_ativu': request.user.pedidu.filter(status__in=['pendente', 'simu', 'kaer']).exists(),
    })


def instala_app(request):
    """Depois kliente rejistu naran + email: pájina ida de'it, instala aplikasaun (la iha menu/mapa).
    Instala hotu -> kodigu konfirmasaun (dala ida kada instalasaun) -> aplikasaun."""
    if request.user.is_authenticated:
        if grupu_user(request.user) != 'Kliente':
            return redirect('home')
    elif not (request.session.get('konfirma_user') or request.session.get('konfirma_palsu')):
        return redirect('rejistu_kliente')
    return render(request, 'Home/instala.html', {'sembunyi_menu': True})


@require_POST
def instala_ok(request):
    """Browser hatudu 'appinstalled'. Kliente ne'ebé tama ona ba direta aplikasaun, la husu kodigu fali."""
    if request.user.is_authenticated:
        return JsonResponse({'ba': reverse('home')})
    if request.session.get('konfirma_user') or request.session.get('konfirma_palsu'):
        return JsonResponse({'ba': reverse('konfirma_kodigu')})
    return JsonResponse({'ba': reverse('rejistu_kliente')})


def media_aman(request, path):
    """Sirvi file media ho login. Zona kliente haree foto ojek de'it; dokumentu/SIM = painel de'it.
    Produsaun (PythonAnywhere): la tau /media/ iha Static files, tenke liu iha ne'e."""
    if request.zona != 'painel' and not path.startswith(MEDIA_KLIEN):
        raise Http404
    # Dokumentu pesoál (SIM, STNK): Admin/Staff ka driver na'in de'it (haree Main/zona.py)
    if not bele_haree_media(request.user, path):
        raise Http404
    return serve(request, path, document_root=settings.MEDIA_ROOT)


def troka_lian(request, kodigu):
    """Rai lian ne'ebé hili iha session, depois fila ba pájina molok."""
    if kodigu in dict(LISTA_LIAN):
        request.session['lian'] = kodigu
    tujuan = request.META.get('HTTP_REFERER', '')
    if not url_has_allowed_host_and_scheme(tujuan, allowed_hosts={request.get_host()}):
        tujuan = '/'
    return redirect(tujuan)


def manifest(request):
    """PWA: bele instala aplikasaun ne'e iha telemóvel (Add to Home screen)."""
    painel = request.zona == 'painel'
    return JsonResponse({
        'name': 'LIMORIDE Painel' if painel else 'LIMORIDE',
        'short_name': 'LR Painel' if painel else 'LIMORIDE',
        'description': 'Painel interna LIMORIDE' if painel else 'Ojek online Timor-Leste',
        'start_url': reverse('home'),   # mode jalur: '/painel/' iha painel
        'scope': reverse('home'),
        'display': 'standalone',
        'background_color': '#ffffff',                    # fundu mutin hanesan logo (splash)
        'theme_color': '#1c1c5e',                         # navy logo LIMORIDE (hanesan header)
        'icons': [
            {'src': static('ikon/ikon-192.png') + '?v=' + versi_aset(), 'sizes': '192x192', 'type': 'image/png'},
            {'src': static('ikon/ikon-512.png') + '?v=' + versi_aset(), 'sizes': '512x512', 'type': 'image/png'},
            {'src': static('ikon/ikon-maskable-512.png') + '?v=' + versi_aset(), 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
    }, content_type='application/manifest+json')


def service_worker(request):
    """Service worker minimu (presiza atu bele instala). La rai pájina iha cache: dadus lokasaun sensivel."""
    js = (
        "self.addEventListener('install', function () { self.skipWaiting(); });\n"
        "self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });\n"
        "self.addEventListener('fetch', function () { /* hotu liuhusi rede */ });\n"
        # Web Push: notifikasaun mosu iha ekran maske aplikasaun taka (hanesan WhatsApp)
        # IKON = logo LIMORIDE (kór); BADGE = logo mutin ki'ik iha status bar telemóvel; LOGO = imajen boot (pedidu foun)
        "var IKON = '" + static('ikon/ikon-192.png') + "', BADGE = '" + static('ikon/badge-96.png') + "';\n"
        "var LOGO = '" + static('ikon/ikon-512.png') + "';\n"
        "self.addEventListener('push', function (e) {\n"
        "  var d = {};\n"
        "  try { d = e.data ? e.data.json() : {}; } catch (x) { d = { teks: e.data ? e.data.text() : '' }; }\n"
        "  var op = {\n"
        "    body: d.teks || '', icon: IKON, badge: BADGE, tag: d.tag || 'limoride', renotify: true,\n"
        # silent: false = telemóvel toka nada notifikasaun (hanesan WhatsApp); pedidu foun: vibra naruk liu
        "    silent: false, requireInteraction: !!d.penting,\n"
        "    vibrate: d.penting ? [700, 200, 700, 200, 700, 200, 700] : [400, 150, 400],\n"
        "    data: { url: d.url || self.registration.scope }\n"
        "  };\n"
        "  if (d.penting) { op.image = LOGO; op.actions = [{ action: 'haree', title: 'Haree pedidu' }]; }\n"
        "  e.waitUntil(self.registration.showNotification(d.titulu || 'LIMORIDE', op));\n"
        "});\n"
        # Klik notifikasaun: loke aplikasaun (se loke ona: foku no ba pájina loos)
        "self.addEventListener('notificationclick', function (e) {\n"
        "  e.notification.close();\n"
        "  var url = (e.notification.data && e.notification.data.url) || self.registration.scope;\n"
        "  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (lista) {\n"
        "    for (var i = 0; i < lista.length; i++) {\n"
        "      var c = lista[i];\n"
        "      if (c.url.indexOf(self.registration.scope) === 0 && 'focus' in c) {\n"
        "        return c.focus().then(function (w) { return (w || c).navigate ? (w || c).navigate(url) : null; })\n"
        "          .catch(function () { return self.clients.openWindow(url); });\n"
        "      }\n"
        "    }\n"
        "    return self.clients.openWindow(url);\n"
        "  }));\n"
        "});\n"
    )
    resposta = HttpResponse(js, content_type='application/javascript')
    resposta['Service-Worker-Allowed'] = '/'
    return resposta


@login_required
@require_POST
def push_rejistu(request):
    """Rai subskrisaun Web Push telemóvel ida (endpoint unique: telemóvel troka konta = troka na'in)."""
    from account.models import tb_push
    try:
        d = json.loads(request.body)
        endpoint, xave, baze = d['endpoint'], d['keys'], d.get('baze', '')
        p256dh, auth = xave['p256dh'], xave['auth']
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'erro': 'dadus la loos'}, status=400)
    if (not isinstance(endpoint, str) or not endpoint.startswith('https://') or len(endpoint) > 500
            or not isinstance(baze, str) or not baze.startswith(('https://', 'http://'))):
        return JsonResponse({'erro': 'dadus la loos'}, status=400)
    tb_push.objects.update_or_create(endpoint=endpoint, defaults={
        'user': request.user, 'p256dh': str(p256dh)[:200], 'auth': str(auth)[:100], 'baze': baze[:200]})
    return JsonResponse({'ok': True})




