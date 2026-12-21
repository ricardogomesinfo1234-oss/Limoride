"""Serializer API: input (validasaun DRF) no output (JSON badak no lalais ba aplikasaun Flutter)."""
from django.db.models import Count
from django.urls import reverse
from django.utils import timezone
from rest_framework import serializers

from Main.lian import tradus
from Ojek.chat import parte_chat
from Ojek.models import KATEGORIA_TARIFA, TIPU_VIAJEN, pedidu_limite_segundu, tb_mensajem, tb_pedidu
from Ojek.multa import multa_ba, multa_hein
from Ojek.rankin import bintang, tinan_ne

ONLINE_SEGUNDU = 180     # GPS ikus liu minutu 3 = offline (hanesan mapa web)


# ---------- Input ----------

class DriverLoginSerializer(serializers.Serializer):
    email = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128)


class KlienteTamaSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=150)

    def validate_email(self, valor):
        return valor.strip().lower()


class KlienteKonfirmaSerializer(KlienteTamaSerializer):
    kodigu = serializers.RegexField(r'^\s*\d{6}\s*$', max_length=12)


class DeviceSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=255)
    platforma = serializers.ChoiceField(choices=['android', 'ios'], default='android')


class KoordenadaSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lng = serializers.FloatField(min_value=-180, max_value=180)


class EstimasaunSerializer(serializers.Serializer):
    foti_lat = serializers.FloatField(min_value=-90, max_value=90)
    foti_lng = serializers.FloatField(min_value=-180, max_value=180)
    destinu_lat = serializers.FloatField(min_value=-90, max_value=90)
    destinu_lng = serializers.FloatField(min_value=-180, max_value=180)
    tipu_viajen = serializers.ChoiceField(choices=[k for k, _ in TIPU_VIAJEN], default='ba_deit')

    def validate_tipu_viajen(self, valor):
        return 'ba_deit'   # Kliente: viajen 'Ba de'it' de'it ('Ba no Fila' hasai ona; app tuan mos)
    # Kategoria: ojek_boot (Motor Boot) / ojek (Motor Kiik) / taksi (Kareta)
    jenis = serializers.ChoiceField(choices=[k for k, _ in KATEGORIA_TARIFA], default='ojek')
    # Driver hili ona: tarifa tuir kategoria driver ne'e
    driver = serializers.IntegerField(required=False, allow_null=True)
    # Kareta ne'ebé kliente hili: tarifa tuir merek / modelu kareta (Tarifa Kareta)
    kareta_numero = serializers.IntegerField(required=False, allow_null=True, min_value=1)


class BokinSerializer(EstimasaunSerializer):
    # driver mamuk = sistema hili driver besik liu automatiku (tuir kategoria 'jenis')
    destinu_deskrisaun = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    patokan = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')


class KanselaSerializer(serializers.Serializer):
    razaun = serializers.CharField(max_length=12)
    deskrisaun = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')


class StatusDriverSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=10)
    deskrisaun_halangan = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')


# ---------- Output ----------

def url_abs(request, naran, *args, query=''):
    return request.build_absolute_uri(reverse(naran, args=args)) + query


def url_foto_driver(request, d):
    """Foto driver. ?v= muda bainhira foto troka: aplikasaun (cache) hatudu kedas foto foun."""
    if not d.foto_driver:
        return ''
    versaun = d.foto_driver.name.rsplit('/', 1)[-1].rsplit('.', 1)[0][:12]
    return url_abs(request, 'api_foto_driver', d.pk, query=f'?v={versaun}')


def naran_user(user):
    return user.get_full_name() or user.first_name or user.username


def telefone_kliente(user):
    perfil = getattr(user, 'kliente_perfil', None)
    return perfil.telefone_kompletu if perfil else ''


def viajen_tinan_driver():
    """{driver_id: viajen remata tinan ne'e} ho query ida de'it (bintang ba lista driver)."""
    return dict(tb_pedidu.objects.filter(status='remata', data_remata__year=tinan_ne())
                .values_list('driver').annotate(n=Count('id')))


def driver_online(d):
    return bool(d.lokasaun_data and (timezone.now() - d.lokasaun_data).total_seconds() <= ONLINE_SEGUNDU)


def driver_dict(request, d, km=None, viajen=None, live=True):
    """Driver ba kliente (mapa/lista/detalle pedidu). Koordenada de'it se live=True."""
    n = viajen if viajen is not None else 0
    dadus = {
        'id': d.pk,
        'naran': d.naran_kompletu,
        'jenis': d.jenis_kendaraan,
        'tipu_motor': d.tipu_motor if d.jenis_kendaraan == 'ojek' else '',
        'kategoria': d.kategoria,          # ojek_boot / ojek (Motor Kiik) / taksi
        'plat': d.plat_motor,
        'veikulu': (f'{d.merek_kareta}' if d.jenis_kendaraan == 'taksi' else f'{d.merek_motor} {d.naran_motor}').strip(),
        'kor': d.kor,
        'foto': url_foto_driver(request, d),
        'online': driver_online(d),
        'status': d.status,
        'bintang': bintang(n),
        'viajen_tinan': n,
    }
    if live:
        dadus.update({'lat': d.latitude, 'lng': d.longitude,
                      'km': round(km, 2) if km is not None else None})
    if d.jenis_kendaraan == 'ojek':
        # Motor: foto motor rejistu (kliente klik pontu iha mapa -> naran + foto motor)
        dadus['foto_motor'] = url_abs(request, 'api_foto_driver', d.pk, query='?motor=1') if d.foto_motor else ''
    if d.jenis_kendaraan == 'taksi':
        from Ojek.views import _karetas_driver
        dadus['kareta'] = [{
            'numero': k['numero'], 'merek': k['merek'], 'plat': k['plat'], 'kadeira': k['kadeira'],
            'tarifa': k['tarifa'],
            'foto': url_abs(request, 'api_foto_driver', d.pk, query=f"?kareta={k['numero']}") if k['foto'] else '',
        } for k in _karetas_driver(d)]
    return dadus


def pedidu_dict(request, p, parte):
    """Pedidu ida ba kliente ka driver (parte = 'kliente' / 'driver')."""
    from django.conf import settings
    d = p.driver
    ativu = p.status in ('simu', 'kaer')
    dadus = {
        'id': p.pk,
        'status': p.status,
        'status_teks': tradus(f'pedidu_{p.status}'),
        'data': timezone.localtime(p.data_pedidu).strftime('%d/%m/%Y %H:%M'),
        'tipu_viajen': p.tipu_viajen,
        'distansia_km': float(p.distansia_km),
        'distansia_total_km': float(p.distansia_total_km),
        'tarifa': float(p.tarifa),
        'foti': {'lat': p.foti_lat, 'lng': p.foti_lng},
        'destinu': {'lat': p.destinu_lat, 'lng': p.destinu_lng, 'naran': p.destinu_deskrisaun},
        'patokan': p.patokan,        # marka ba driver (ex. "kios azul nia oin")
        'plat': p.plat_hili,
        'kareta_numero': p.kareta_numero,
        'driver': {
            'id': d.pk, 'naran': d.naran_kompletu, 'jenis': d.jenis_kendaraan, 'kor': d.kor,
            'foto': url_foto_driver(request, d),
            # Pozisaun live driver: kliente haree driver mai foti / la'o hamutuk ba destinu
            'lat': d.latitude if p.ativu else None, 'lng': d.longitude if p.ativu else None,
            'telefone': d.numeru_telefone if ativu else '',
        },
        # Pendente: segundu hira sei iha atu driver simu (liu: kansela no pasa ba driver besik seluk)
        'resta': (max(0, int(pedidu_limite_segundu() - (timezone.now() - p.data_pedidu).total_seconds()))
                  if p.status == 'pendente' else None),
        'pedidu_foun': p.pedidu_foun_id,
        'kansela_husi': p.kansela_husi,
        'kansela_razaun': p.teks_kansela,
        'multa_hein': float(multa_hein(p)),
        'chat': bool(parte_chat(request.user, p)),
        'bele_kansela': p.status in ('pendente', 'simu'),
        'tipu_viajen_teks': tradus(p.tipu_viajen),
        # Multa kansela (hanesan kolom multa iha lista pedidu web): lunas / depozitu driver / seidauk selu
        'multa': float(p.multa),
        'multa_lunas': p.multa_lunas,
        'multa_estadu': ('' if not p.multa else 'lunas' if p.multa_lunas
                         else 'depozitu' if p.kansela_husi == 'driver' else 'seidauk'),
        'kansela_husi_teks': tradus(f'kansela_husi_{p.kansela_husi}') if p.kansela_husi else '',
        'data_kansela': timezone.localtime(p.data_kansela).strftime('%d/%m/%Y %H:%M') if p.data_kansela else '',
        # Kansela agora (depois driver simu): multa ne'ebé sei aplika (hanesan avizu formuláriu kansela web)
        'multa_kansela_agora': float(multa_ba(d.jenis_kendaraan, parte)) if p.status == 'simu' else 0.0,
        # Driver to'o ona fatin foti (prontu antar kliente ba destinu)
        'to_o': bool(p.data_to_o) and p.status == 'simu',
    }
    if parte == 'driver':
        dadus['kliente'] = {'naran': naran_user(p.kliente),
                            'telefone': telefone_kliente(p.kliente) if (ativu or p.status == 'pendente') else ''}
        dadus['chat_foun'] = p.mensajem.filter(husi='kliente', lee_ona=False).count()
    else:
        dadus['chat_foun'] = p.mensajem.filter(husi='driver', lee_ona=False).count()
    return dadus


def mensajem_dict(request, m, parte):
    return {
        'id': m.pk,
        'ita': m.husi == parte,
        'husi': m.husi,
        'tipu': 'teks' if m.hamoos_hotu else m.tipu,
        'teks': tradus('chat_hamoos_ona') if m.hamoos_hotu else m.teks,
        'hamoos': m.hamoos_hotu,
        'duru': m.duru,
        'arkivu': url_abs(request, 'api_chat_arkivu', m.pk) if m.arkivu else '',
        'ora': timezone.localtime(m.data).strftime('%d/%m %H:%M'),
        'lee_ona': m.lee_ona,
    }


def mensajem_ikus(pedidu):
    return tb_mensajem.objects.filter(pedidu=pedidu).order_by('-pk').first()
