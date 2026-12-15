import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import ADMIN, allowed_users, grupu_user, GRUPU_INTERNU, GRUPU_KELOLA, SUPERADMIN
from .forms import KontaForm
from .models import tb_kodigu, tb_log, tb_notifikasaun_staff
from .views import _haruka_kodigu
from Main.lian import tradus

GRUPU_KONTA = [SUPERADMIN, 'Admin', 'Staff', 'Owner']


def _grupu_alvu(request):
    """Grupu ne'ebé bele kria/troka: Superadmin = Admin, Staff no Owner; Admin = Staff de'it."""
    return ['Admin', 'Staff', 'Owner'] if grupu_user(request.user) == SUPERADMIN else ['Staff']


# ---------- Kliente (Superadmin, Admin, Staff haree; Superadmin no Admin bele bloku) ----------

@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def lista_kliente(request):
    kliente = (User.objects.filter(groups__name='Kliente')
               .annotate(n_pedidu=Count('pedidu')).order_by('-date_joined'))
    kliente = list(kliente[:2000])   # tabela: buka + paginator + Excel/PDF (DataTables)
    kodigu = tb_kodigu.ativu_klaru([k.pk for k in kliente])
    for k in kliente:
        k.kodigu_klaru = kodigu.get(k.pk, '')
        k.telefone = _telefone(k)
    return render(request, 'Konta/lista_kliente.html', {
        'kliente': kliente, 'hatudu_kodigu': settings.KODIGU_HATUDU_PAINEL})


def _telefone(user):
    """Nomor telefone kliente (nasaun + numeru). '' se seidauk iha."""
    try:
        return user.kliente_perfil.telefone_kompletu
    except ObjectDoesNotExist:
        return ''


def _notif_seidauk_lee(user):
    """Notifikasaun ne'ebé uza-na'in seidauk lee. Driver hein aprovasaun: Superadmin / Admin hotu;
    Staff = driver iha nia munisípiu de'it."""
    qs = tb_notifikasaun_staff.objects.exclude(lee_husi=user).select_related('kliente')
    if grupu_user(user) not in GRUPU_KELOLA:
        from django.db.models import Q
        from Ojek.models import tb_driver
        from Ojek.munisipiu_staff import filtra_driver
        driver_ids = filtra_driver(tb_driver.objects.all(), user).values('pk')
        qs = qs.filter(Q(jenis__in=['kliente', 'kodigu']) | Q(jenis='driver', driver_id__in=driver_ids))
    return qs


def _notif_json(n):
    if n.jenis == 'driver':
        url = reverse('driver_admin_detail', args=[n.driver_id])
        naran, email = n.naran, n.email
    else:
        url = reverse('kliente_detail', args=[n.kliente_id])
        naran = n.kliente.first_name or n.kliente.email
        email = n.kliente.email
    return {
        'id': n.pk, 'jenis': n.jenis, 'naran': naran, 'email': email, 'url': url,
        'data': timezone.localtime(n.data).strftime('%d/%m %H:%M'),
    }


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def notifikasaun_staff_json(request):
    """Notifikasaun ne'ebé uza-na'in ne'e seidauk lee (kliente foun / driver hein aprova). JS polling kada segundu 5."""
    qs = _notif_seidauk_lee(request.user)
    return JsonResponse({'n': qs.count(), 'lista': [_notif_json(n) for n in qs[:10]]})


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
@require_POST
def notifikasaun_staff_lee(request):
    """Marka hotu lee ona ba staff ne'e."""
    for n in _notif_seidauk_lee(request.user):
        n.lee_husi.add(request.user)
    return JsonResponse({'ok': True})


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def kliente_detail(request, pk):
    """Detalle kliente: info, kodigu ativu (se opsaun ativa) no butaun haruka kodigu ba email."""
    kliente = get_object_or_404(User, pk=pk, groups__name='Kliente')
    for n in tb_notifikasaun_staff.objects.filter(kliente=kliente).exclude(lee_husi=request.user):
        n.lee_husi.add(request.user)  # staff loke detalle = notifikasaun ne'e lee ona
    context = {
        'k': kliente,
        'telefone': _telefone(kliente),
        'n_pedidu': kliente.pedidu.count(),
        'kodigu_klaru': tb_kodigu.ativu_klaru([kliente.pk]).get(kliente.pk, ''),
        'validu_segundu': tb_kodigu.segundu_sei(kliente),
        'hatudu_kodigu': settings.KODIGU_HATUDU_PAINEL,
    }
    return render(request, 'Konta/kliente_detail.html', context)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
@require_POST
def kliente_haruka_kodigu(request, pk):
    """Staff haruka kodigu foun ba email kliente (validu minutu 3)."""
    kliente = get_object_or_404(User, pk=pk, groups__name='Kliente', is_active=True)
    _haruka_kodigu(kliente)
    tb_log.rai(request, 'kliente_kodigu', f'Haruka kodigu ba kliente: {kliente.email}')
    messages.success(request, 'kodigu_haruka_ona')
    return redirect('kliente_detail', pk=pk)


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def kliente_bloku(request, pk):
    """Bloku/loke fali kliente (is_active). Kliente blokeadu la bele simu kodigu no la bele tama."""
    kliente = get_object_or_404(User, pk=pk, groups__name='Kliente')
    kliente.is_active = not kliente.is_active
    kliente.save(update_fields=['is_active'])
    tb_log.rai(request, 'kliente_bloku' if not kliente.is_active else 'kliente_loke',
               f'{"Bloku" if not kliente.is_active else "Loke"} kliente: {kliente.email}')
    messages.success(request, 'kliente_bloku_ok' if not kliente.is_active else 'kliente_loke_ok')
    return redirect('lista_kliente')


# ---------- Konta internu (Superadmin: Admin+Staff; Admin: Staff de'it) ----------

@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def lista_konta(request):
    grupu = GRUPU_KONTA if grupu_user(request.user) == SUPERADMIN else ['Staff']
    from Ojek.models import tb_munisipiu
    konta = (User.objects.filter(groups__name__in=grupu).select_related('staff_munisipiu__munisipiu')
             .prefetch_related('groups').order_by('groups__name', 'first_name'))
    return render(request, 'Konta/lista_konta.html', {'konta': konta, 'munisipiu_lista': tb_munisipiu.objects.all()})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def konta_foun(request):
    if request.method == 'POST':
        form = KontaForm(request.POST, grupu_bele=_grupu_alvu(request))
        if form.is_valid():
            with transaction.atomic():
                user = User.objects.create_user(
                    username=form.cleaned_data['email'], email=form.cleaned_data['email'],
                    password=form.cleaned_data['password'],
                    first_name=form.cleaned_data['naran_kompletu'][:150])
                user.groups.add(Group.objects.get_or_create(name=form.cleaned_data['grupu'])[0])
                if form.cleaned_data['grupu'] == 'Staff':
                    from Ojek.models import tb_staff_munisipiu
                    tb_staff_munisipiu.objects.create(user=user, munisipiu=form.cleaned_data['munisipiu'])
            tb_log.rai(request, 'konta_foun', f'Konta foun {form.cleaned_data["grupu"]}: {user.email}')
            messages.success(request, 'konta_foun_ok')
            return redirect('lista_konta')
    else:
        form = KontaForm(grupu_bele=_grupu_alvu(request))
    return render(request, 'Konta/konta_form.html', {'form': form})


def _konta_alvu(request, pk):
    """Konta Admin/Staff ne'ebé Superadmin bele troka (la bele ba rasik no ba Superadmin seluk)."""
    return get_object_or_404(
        User.objects.exclude(pk=request.user.pk), pk=pk, groups__name__in=_grupu_alvu(request))


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def konta_toggle(request, pk):
    user = _konta_alvu(request, pk)
    user.is_active = not user.is_active
    user.save(update_fields=['is_active'])
    tb_log.rai(request, 'konta_ativu' if user.is_active else 'konta_la_ativu',
               f'{"Ativa" if user.is_active else "Desativa"} konta: {user.email}')
    messages.success(request, 'konta_ativu_ok' if user.is_active else 'konta_la_ativu_ok')
    return redirect('lista_konta')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def konta_reset_password(request, pk):
    """Password foun aleatóriu; hatudu dala ida de'it iha mensajem."""
    user = _konta_alvu(request, pk)
    password = secrets.token_urlsafe(9)
    user.set_password(password)
    user.save(update_fields=['password'])
    tb_log.rai(request, 'konta_reset_pw', f'Reset password konta: {user.email}')
    messages.success(request, f'Password foun ba {user.email}: {password}')
    return redirect('lista_konta')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def konta_munisipiu(request, pk):
    """Troka munisípiu Staff ida (Staff haree / jere driver iha munisípiu ne'e de'it)."""
    from Ojek.models import tb_munisipiu, tb_staff_munisipiu
    user = _konta_alvu(request, pk)
    if grupu_user(user) != 'Staff':
        return redirect('lista_konta')
    mun = get_object_or_404(tb_munisipiu, pk=request.POST.get('munisipiu') or 0)
    tb_staff_munisipiu.objects.update_or_create(user=user, defaults={'munisipiu': mun})
    tb_log.rai(request, 'konta_munisipiu', f'Munisípiu Staff {user.email}: {mun}')
    messages.success(request, f"{tradus('konta_munisipiu_ok')} {user.email}: {mun}")
    return redirect('lista_konta')


# ---------- Log aktividade (Superadmin no Admin) ----------

@login_required
@allowed_users(allowed_roles=[SUPERADMIN, ADMIN])
def lista_log(request):
    aksaun = request.GET.get('aksaun', '')
    log = tb_log.objects.select_related('user')
    if aksaun:
        log = log.filter(aksaun=aksaun)
    context = {
        'log': log[:1000],
        'aksaun_hili': aksaun,
        'aksaun_lista': tb_log.objects.order_by().values_list('aksaun', flat=True).distinct(),
    }
    return render(request, 'Konta/lista_log.html', context)
