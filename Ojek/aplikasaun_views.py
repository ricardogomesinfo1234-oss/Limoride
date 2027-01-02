"""Versaun aplikasaun telemovel: Admin upload APK foun (ka link Play Store); aplikasaun tuan hatudu avizu update.
/aplikasaun/ = pájina públiku (link atu haruka ba driver no kliente) hodi download aplikasaun."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from account.models import tb_log
from .aplikasaun_haruka import hahu_fali, haruka_grupu, seidauk_simu
from .update_foun import update_foun
from .forms import AplikasaunForm
from .models import tb_aplikasaun, tb_aplikasaun_avizu


def link_publiku(request):
    """Link ne'ebé haruka ba ema (zona kliente, la ho prefix /painel)."""
    return f'{request.scheme}://{request.get_host()}/aplikasaun/'


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def aplikasaun_admin(request):
    lista = [tb_aplikasaun.objects.get_or_create(app=app)[0] for app, _ in tb_aplikasaun.APP]
    link = link_publiku(request)
    for a in lista:
        a.link_haruka = f'{link}{a.app}/'      # download diretu
        a.n_email, a.n_push = seidauk_simu(a, 'email').count(), seidauk_simu(a, 'push').count()
    # Update foun (tarifa, versaun, premiu...): link + mensajem automátiku atu fahe ba kliente / driver
    return render(request, 'Ojek/aplikasaun_admin.html', {'lista': lista, 'link': link,
                                                           'update_lista': update_foun(request, lista)})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def aplikasaun_edit(request, pk):
    aplikasaun = get_object_or_404(tb_aplikasaun, pk=pk)
    if request.method == 'POST':
        form = AplikasaunForm(request.POST, request.FILES, instance=aplikasaun)
        if form.is_valid():
            a = form.save()
            tb_log.rai(request, 'aplikasaun', f'{a} | avizu {a.status}')
            messages.success(request, 'apl_rai_ona')
            return redirect('aplikasaun_admin')
        aplikasaun = get_object_or_404(tb_aplikasaun, pk=pk)
    else:
        form = AplikasaunForm(instance=aplikasaun)
    return render(request, 'Ojek/aplikasaun_form.html', {'form': form, 'aplikasaun': aplikasaun})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def aplikasaun_haruka(request, pk, kanal):
    """Haruka avizu versaun foun ba ema ida-idak (email / notifikasaun), grupu ki'ik; pájina bolu to'o resta = 0."""
    a = get_object_or_404(tb_aplikasaun, pk=pk)
    if kanal not in dict(tb_aplikasaun_avizu.KANAL) or not a.versaun or not a.iha_download:
        raise Http404
    if request.POST.get('hahu'):
        hahu_fali(a, kanal)
        tb_log.rai(request, 'aplikasaun', f'{a} | haruka {kanal}: {seidauk_simu(a, kanal).count()}')
    return JsonResponse(haruka_grupu(a, kanal, f'{link_publiku(request)}{a.app}/'))


def aplikasaun(request):
    """Públiku: download aplikasaun (kliente no driver)."""
    iha = {a.app: a for a in tb_aplikasaun.objects.all()}
    lista = [iha.get(app) or tb_aplikasaun(app=app) for app, _ in tb_aplikasaun.APP]
    return render(request, 'Ojek/aplikasaun.html', {'lista': lista, 'iha_download': any(a.iha_download for a in lista)})


def aplikasaun_download(request, app):
    """Públiku: Play Store (se iha link) ka file APK ikus."""
    if app not in dict(tb_aplikasaun.APP):
        raise Http404
    a = tb_aplikasaun.objects.filter(app=app).first()
    if not a or not a.iha_download:
        return redirect('aplikasaun')          # Admin seidauk upload: hatudu 'Seidauk iha', la'ós erru 404
    if a.link_loja:
        return HttpResponseRedirect(a.link_loja)
    try:
        return FileResponse(a.arkivu.open('rb'), as_attachment=True, filename=f'LIMORIDE-{app.title()}-{a.versaun}.apk',
                            content_type='application/vnd.android.package-archive')
    except FileNotFoundError:
        raise Http404
