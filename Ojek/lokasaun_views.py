from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_INTERNU, GRUPU_KELOLA, allowed_users
from .models import tb_aldeia, tb_munisipiu, tb_postu, tb_suku

# tipu -> (model, nome fiel ba pai, nome relasaun ba pai)
TIPU = {
    'munisipiu': (tb_munisipiu, None),
    'postu': (tb_postu, 'munisipiu_id'),
    'suku': (tb_suku, 'postu_id'),
    'aldeia': (tb_aldeia, 'suku_id'),
}


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def lokasaun_lista(request):
    """Admin haree no jere lista munisipiu -> postu -> suku -> aldeia."""
    return render(request, 'Ojek/lokasaun.html', {
        'munisipiu': tb_munisipiu.objects.prefetch_related('postu__suku__aldeia'),
        'postu_lista': tb_postu.objects.select_related('munisipiu'),
        'suku_lista': tb_suku.objects.select_related('postu__munisipiu'),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
@require_POST
def lokasaun_aumenta(request):
    tipu = request.POST.get('tipu', '')
    nome = request.POST.get('nome', '').strip()
    pai = request.POST.get('pai', '')
    if tipu not in TIPU or not nome:
        messages.error(request, 'Hakerek naran no hili tipu lokasaun.')
        return redirect('lokasaun_lista')

    model, campo_pai = TIPU[tipu]
    dadus = {'nome': nome}
    if campo_pai:
        # Pai tenke iha ona (ex: postu tenke iha munisipiu ida)
        pai_model = {'postu': tb_munisipiu, 'suku': tb_postu, 'aldeia': tb_suku}[tipu]
        if not pai_model.objects.filter(pk=pai).exists():
            messages.error(request, 'Hili lokasaun pai ne\'ebé iha.')
            return redirect('lokasaun_lista')
        dadus[campo_pai] = pai

    try:
        with transaction.atomic():
            model.objects.create(**dadus)
        messages.success(request, f'{nome} rejistu ona.')
    except IntegrityError:
        messages.error(request, f'{nome} iha ona iha fatin ne\'e.')
    return redirect('lokasaun_lista')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def lokasaun_hasai(request):
    tipu = request.POST.get('tipu', '')
    pk = request.POST.get('pk', '')
    if tipu not in TIPU or not pk.isdigit():
        messages.error(request, 'Dadus la validu.')
        return redirect('lokasaun_lista')
    model, _ = TIPU[tipu]
    # Hasai pai hasai mos sira iha kraik (CASCADE). Driver iha ona naran tekstu, la afeta.
    deleted, _ = model.objects.filter(pk=pk).delete()
    messages.success(request, 'Hasai ona.' if deleted else 'La hetan dadus ne\'e.')
    return redirect('lokasaun_lista')
