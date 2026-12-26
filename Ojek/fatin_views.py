"""Fatin LIMORIDE (Admin): database fatin rasik (merkadu, kampus, ospitál, otél...) ho koordenada loos.
Kliente buka naran fatin: fatin LIMORIDE mosu uluk, depois rezultadu OpenStreetMap."""
from collections import Counter
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from Main import google_mapa
from .distansia import kalkula_distansia_dalan_km, kalkula_distansia_km
from .forms import FatinForm
from .models import tb_fatin, tb_pedidu

SUJERE_LORON = 180      # pedidu loron hira ikus ba sujestaun fatin
SUJERE_KLIENTE = 3      # minimu kliente la hanesan (uma ema ida nian la mosu)
SUJERE_METRU = 150      # besik fatin ne'ebé rejista ona: la sujere tan


def buka_fatin(teks, maks=5):
    """Fatin LIMORIDE (status loke) ne'ebé naran / naran seluk iha 'teks'. Naran hahú ho teks mosu uluk."""
    teks = ' '.join((teks or '').split())
    if len(teks) < 2:
        return []
    lista = tb_fatin.objects.filter(status='loke').filter(Q(naran__icontains=teks) | Q(naran_seluk__icontains=teks))
    lista = sorted(lista, key=lambda f: (not f.naran.lower().startswith(teks.lower()), f.naran.lower()))
    return [{'naran': f.naran, 'detalle': f.patokan, 'lat': f.latitude, 'lng': f.longitude} for f in lista[:maks]]


def resposta_buka(request, teks):
    """Fatin LIMORIDE + (?google=1, aplikasaun / pájina foun) fatin Google. google_ativu = False: uza OpenStreetMap."""
    dadus = {'fatin': buka_fatin(teks)}
    if request.GET.get('google'):
        ativu = google_mapa.ativu() and not google_mapa.liu_limite(request.user, 'buka', 120)
        dadus['google_ativu'] = ativu
        dadus['google'] = google_mapa.buka(teks, getattr(request, 'LANGUAGE_CODE', 'tet')) if ativu else []
    return dadus


def _koordenada(request, *naran):
    try:
        valor = [float(request.GET[n]) for n in naran]
    except (KeyError, ValueError):
        return None
    return valor if all(-180 <= v <= 180 for v in valor) else None


def resposta_naran(request):
    """Naran fatin husi koordenada (Google). google_ativu = False: uza OpenStreetMap."""
    p = _koordenada(request, 'lat', 'lng')
    ativu = bool(p) and google_mapa.ativu() and not google_mapa.liu_limite(request.user, 'naran', 200)
    return {'google_ativu': ativu, 'naran': google_mapa.naran(*p, getattr(request, 'LANGUAGE_CODE', 'tet')) if ativu else ''}


@login_required
def fatin_json(request):
    return JsonResponse(resposta_buka(request, request.GET.get('q')))


@login_required
def fatin_naran_json(request):
    return JsonResponse(resposta_naran(request))


@login_required
def distansia_json(request):
    """Km tuir dalan hanesan server sura tarifa (pájina hatudu folin loos ne'ebé kliente sei selu)."""
    p = _koordenada(request, 'lat1', 'lng1', 'lat2', 'lng2')
    if not p or google_mapa.liu_limite(request.user, 'km', 300):
        return JsonResponse({'km': None})
    return JsonResponse({'km': round(kalkula_distansia_dalan_km(*p), 2)})


def sujere_fatin(maks=10):
    """Fatin ne'ebé kliente barak (minimu 3 la hanesan) uza beibeik no seidauk rejista: Admin bele aumenta."""
    hahu = timezone.now() - timedelta(days=SUJERE_LORON)
    grupu = {}
    for kliente, flat, flng, dlat, dlng, naran in tb_pedidu.objects.filter(
            status='remata', data_pedidu__gte=hahu).values_list(
            'kliente_id', 'foti_lat', 'foti_lng', 'destinu_lat', 'destinu_lng', 'destinu_deskrisaun'):
        for lat, lng, n in ((flat, flng, ''), (dlat, dlng, naran)):
            g = grupu.setdefault((round(lat, 3), round(lng, 3)), {'kliente': set(), 'pontu': [], 'naran': Counter()})
            g['kliente'].add(kliente)
            g['pontu'].append((lat, lng))
            if n:
                g['naran'][n] += 1
    iha_ona = list(tb_fatin.objects.values_list('latitude', 'longitude'))
    lista = []
    for g in grupu.values():
        if len(g['kliente']) < SUJERE_KLIENTE:
            continue
        lat = round(sum(p[0] for p in g['pontu']) / len(g['pontu']), 6)
        lng = round(sum(p[1] for p in g['pontu']) / len(g['pontu']), 6)
        if any(kalkula_distansia_km(lat, lng, a, b) * 1000 < SUJERE_METRU for a, b in iha_ona):
            continue
        lista.append({'naran': g['naran'].most_common(1)[0][0] if g['naran'] else '', 'lat': str(lat), 'lng': str(lng),
                      'total': len(g['pontu']), 'kliente': len(g['kliente'])})
    return sorted(lista, key=lambda x: -x['total'])[:maks]


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def fatin_lista(request):
    return render(request, 'Ojek/fatin.html', {'lista': tb_fatin.objects.all(), 'sujere': sujere_fatin()})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def fatin_tambah(request):
    if request.method == 'POST':
        form = FatinForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'fatin_rai_ona')
            return redirect('fatin_lista')
    else:
        # Husi sujestaun: koordenada no naran prense ona
        form = FatinForm(initial={'latitude': request.GET.get('lat'), 'longitude': request.GET.get('lng'),
                                  'naran': request.GET.get('naran', '')[:100]})
    return render(request, 'Ojek/fatin_form.html', {'form': form})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def fatin_edit(request, pk):
    fatin = get_object_or_404(tb_fatin, pk=pk)
    if request.method == 'POST':
        form = FatinForm(request.POST, instance=fatin)
        if form.is_valid():
            form.save()
            messages.success(request, 'fatin_rai_ona')
            return redirect('fatin_lista')
    else:
        form = FatinForm(instance=fatin)
    return render(request, 'Ojek/fatin_form.html', {'form': form, 'fatin': fatin})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def fatin_hamoos(request, pk):
    get_object_or_404(tb_fatin, pk=pk).delete()
    messages.success(request, 'fatin_hamoos_ona')
    return redirect('fatin_lista')
