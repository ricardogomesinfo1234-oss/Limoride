"""Kartaun membru driver (tamanu CR80 85.6 x 54 mm), imprime barak dala ida iha A4. La iha model foun."""
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, redirect
from django.utils import timezone

from account.decorators import allowed_users, GRUPU_INTERNU
from Ojek.models import tb_driver, JENIS_KENDARAAN

# lipat: oin + kotuk sorin-sorin (dobra), 5 driver kada A4
# duplex: pájina oin 10, depois pájina kotuk 10 (imprime sorin rua)
MODU = {'lipat': 5, 'duplex': 10}


def numeru_membru(driver):
    return f'LMR-{driver.pk:05d}'


def qr_svg(teks):
    """QR hanesan SVG (reportlab). Import iha laran: kartaun de'it mak depende ba library ne'e."""
    from reportlab.graphics.barcode import qr
    kode = qr.QrCodeWidget(teks).qr
    kode.make()
    n = kode.getModuleCount()
    dalan = ''.join(f'M{c} {r}h1v1h-1z' for r in range(n) for c in range(n) if kode.isDark(r, c))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 {n + 4} {n + 4}" shape-rendering="crispEdges">'
            f'<rect x="-2" y="-2" width="{n + 4}" height="{n + 4}" fill="#fff"/><path d="{dalan}" fill="#000"/></svg>')


def _driver_aprovadu(user):
    from Ojek.munisipiu_staff import filtra_driver   # Staff: driver munisípiu nian de'it
    return filtra_driver(tb_driver.objects.filter(user__is_active=True).prefetch_related('kareta_tambahan'), user)


def _dadus_kartaun(driver):
    numeru = numeru_membru(driver)
    plat = ', '.join([driver.plat_motor] + [k.plat_kareta for k in driver.kareta_tambahan.all()])
    teks_qr = f'LIMORIDE\n{numeru}\n{driver.naran_kompletu}\nPlat: {plat}'
    return {'driver': driver, 'numeru': numeru, 'plat': plat, 'qr': qr_svg(teks_qr),
            'servisu': 'Taksi Kareta' if driver.jenis_kendaraan == 'taksi' else 'Ojek Motor'}


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def kartaun_lista(request):
    jenis = request.GET.get('jenis', '')
    buka = request.GET.get('buka', '').strip()
    driver = _driver_aprovadu(request.user).order_by('naran_kompletu')
    if jenis:
        driver = driver.filter(jenis_kendaraan=jenis)
    if buka:
        driver = driver.filter(Q(naran_kompletu__icontains=buka) | Q(plat_motor__icontains=buka))
    for d in driver:
        d.numeru = numeru_membru(d)
    context = {'driver': driver, 'jenis_hili': jenis, 'jenis_lista': JENIS_KENDARAAN, 'buka': buka}
    return render(request, 'Kartaun/lista.html', context)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def kartaun_imprime(request):
    ids = [i for i in request.GET.getlist('id') if i.isdigit()]
    driver = list(_driver_aprovadu(request.user).filter(pk__in=ids).order_by('naran_kompletu'))
    if not driver:
        return redirect('kartaun_lista')
    modu = request.GET.get('modu') if request.GET.get('modu') in MODU else 'lipat'
    kartaun = [_dadus_kartaun(d) for d in driver]
    kada = MODU[modu]
    pajina = [kartaun[i:i + kada] for i in range(0, len(kartaun), kada)]
    context = {'pajina': pajina, 'modu': modu, 'total': len(kartaun), 'ohin': timezone.localdate()}
    return render(request, 'Kartaun/imprime.html', context)
