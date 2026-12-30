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
from Ojek.distansia import tabela_tarifa, tarifa_json
from Ojek.multa import total_deve
from .context_processors import versi_aset
from .lian import LISTA_LIAN, tradus
from .zona import MEDIA_KLIEN, bele_haree_media


def landing(request):
    """Landing page públiku (ema seidauk login): download aplikasaun (Google Play / APK, App Store) no tarifa agora."""
    from Ojek.distansia import folin_kada_km_tabela, folin_tuir_tabela
    from Ojek.models import tb_aplikasaun, tb_kontaktu
    tarifa = []
    for jenis in ('ojek_boot', 'ojek', 'taksi'):
        t = tabela_tarifa(jenis) or json.loads(tarifa_json(jenis))
        kada_km = folin_kada_km_tabela(t)
        if t.get('km_hahu'):
            linhas = [(t['km_hahu'], t['lista'][0][1])]
        else:
            linhas = [tuple(r) for r in t['lista'][:6]]
        tarifa.append({'jenis': jenis, 'linhas': linhas, 'aumenta': t.get('aumenta') or 0,
                       'kada_km': kada_km, 'barak_tan': len(t['lista']) > 6,
                       'hahu': kada_km or linhas[0][1],         # folin 'hahú husi' iha slider
                       'pasu': t.get('pasu'),                    # aumenta kada 500 m ... (la'ós kada km)
                       'aumenta_pasu': (t.get('aumenta') or 0) * (t.get('pasu') or 1)})
    apps = {a.app: a for a in tb_aplikasaun.objects.all()}
    tarifa_motor = json.loads(tarifa_json('ojek'))
    kontaktu = tb_kontaktu.atual()
    return render(request, 'Home/landing.html', {
        'tarifa': tarifa,
        'tarifa_mapa': tarifa_motor,   # meter iha hero: tarifa Motor Kiik agora
        'folin_ezemplu': folin_tuir_tabela(9.6, tarifa_motor),   # slider driver: Comoro -> Cristo Rei 9.6 km
        'kliente_app': apps.get('kliente'),
        'driver_app': apps.get('driver'),
        'kontaktu': kontaktu,
        'whatsapp_link': ''.join(c for c in kontaktu.whatsapp if c.isdigit()),
        'resposta_kodigu': tradus('lp_r3').replace('{minutu}', str(settings.KODIGU_VALIDU_MINUTU)),
    })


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
        if painel:
            return redirect('login')
        return landing(request)      # Ema foun: landing page (download aplikasaun / uza iha web)
    grupu = grupu_user(request.user)
    if painel:
        # Superadmin mós tama pájina sistema; Django admin liu husi menu ka /admin/ (login rasik)
        if grupu == OWNER:
            return redirect('owner_dashboard')    # Owner tama dashboard rezumu uluk (menu hotu iha sidebar)
        if grupu in GRUPU_INTERNU:
            return redirect('mapa_admin')
        if grupu == 'Driver':
            return redirect('driver_dashboard')
        # Kliente ka konta la iha grupu la bele tama painel
        logout(request)
        return redirect('login')
    if grupu != 'Kliente':
        # Staff/driver la tama aplikasaun kliente
        logout(request)
        return redirect('rejistu_kliente')
    return render(request, 'Home/home.html', {
        # Tarifa tuir KM (Admin hatama): motor ba bokin direta iha mapa, kareta ba folin hahú iha kartaun
        'tarifa_ojek_json': tarifa_json('ojek'),            # Motor Kiik
        'tarifa_boot_json': tarifa_json('ojek_boot'),       # Motor Boot
        'tarifa_taksi_json': tarifa_json('taksi'),
        # Multa kansela ne'ebé kliente seidauk selu (selu ba driver iha viajen tuir mai)
        'multa_deve': total_deve(request.user),
    })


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
