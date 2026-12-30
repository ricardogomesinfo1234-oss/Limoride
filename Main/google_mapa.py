"""Google Maps Platform liu husi SERVER (API key iha .env de'it: la iha aplikasaun, AndroidManifest ka browser).
  - buka(teks)      : Places API (New) Text Search -> fatin iha Timor-Leste
  - naran(lat, lng) : Geocoding API -> naran fatin / dalan husi koordenada
  - distansia_km()  : Routes API -> km tuir dalan (tarifa)
GOOGLE_MAPS_KEY mamuk ka Google falla: return [] / '' / None -> sistema uza OpenStreetMap / OSRM hanesan uluk.
Rezultadu rai iha cache (poupa osan: Google sura kada pedidu)."""
import hashlib
import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.cache import cache

log = logging.getLogger(__name__)

PLACES_URL = 'https://places.googleapis.com/v1/places:searchText'
GEOCODE_URL = 'https://maps.googleapis.com/maps/api/geocode/json'
ROUTES_URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'
# Timor-Leste tomak (inklui Oecusse no Atauro): rezultadu buka la sai husi rai ne'e
TIMOR = {'low': {'latitude': -9.55, 'longitude': 124.0}, 'high': {'latitude': -8.1, 'longitude': 127.4}}
LIAN_GOOGLE = {'tet': 'pt', 'pt': 'pt', 'id': 'id', 'en': 'en'}   # Google seidauk iha Tetun
CACHE_BUKA = 60 * 60 * 24 * 7      # loron 7
CACHE_NARAN = 60 * 60 * 24 * 30    # loron 30
CACHE_KM = 60 * 60 * 24            # loron 1


def ativu():
    return bool(getattr(settings, 'GOOGLE_MAPS_KEY', ''))


def _pedidu(url, dadus=None, headers=None, timeout=6):
    """JSON husi Google ka None. Erro la hatudu URL (geocode iha key iha URL)."""
    pedidu = urllib.request.Request(
        url, data=json.dumps(dadus).encode('utf-8') if dadus is not None else None,
        headers={'Content-Type': 'application/json', **(headers or {})}, method='POST' if dadus is not None else 'GET')
    try:
        with urllib.request.urlopen(pedidu, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        log.warning('Google Maps %s: %s', e.code, e.read()[:300].decode('utf-8', 'replace'))
    except (OSError, ValueError) as e:
        log.warning('Google Maps falla: %s', type(e).__name__)
    return None


def liu_limite(user, naran, maks, segundu=3600):
    """Uza-na'in ida la bele husu Google barak liu (poupa osan): True = liu ona."""
    from account.seguransa import konta_tentativa
    xave = f'limite:google:{naran}:{user.pk}'
    if konta_tentativa(xave, segundu, tambah=False) >= maks:
        return True
    konta_tentativa(xave, segundu)
    return False


def _xave(*parte):
    return 'google:' + hashlib.sha1('|'.join(str(p) for p in parte).encode()).hexdigest()


def buka(teks, lian='tet'):
    """Fatin husi Google (Timor-Leste de'it): [{'naran', 'detalle', 'lat', 'lng'}]."""
    teks = ' '.join((teks or '').split())[:100]
    if not ativu() or len(teks) < 2:
        return []
    lingua = LIAN_GOOGLE.get(lian, 'pt')
    xave = _xave('buka', teks.lower(), lingua)
    lista = cache.get(xave)
    if lista is not None:
        return lista
    j = _pedidu(PLACES_URL, {'textQuery': teks, 'languageCode': lingua, 'regionCode': 'TL', 'pageSize': 6,
                             'locationRestriction': {'rectangle': TIMOR}},
                {'X-Goog-Api-Key': settings.GOOGLE_MAPS_KEY,
                 'X-Goog-FieldMask': 'places.displayName,places.formattedAddress,places.location'})
    if j is None:
        return []
    lista = []
    for p in j.get('places', []):
        loc = p.get('location') or {}
        if 'latitude' not in loc:
            continue
        naran = ((p.get('displayName') or {}).get('text') or '')[:100]
        enderesu = p.get('formattedAddress') or ''
        lista.append({'naran': naran or enderesu.split(',')[0], 'detalle': enderesu[:150],
                      'lat': round(loc['latitude'], 6), 'lng': round(loc['longitude'], 6)})
    cache.set(xave, lista, CACHE_BUKA)
    return lista


def naran(lat, lng, lian='tet'):
    """Naran fatin husi koordenada (ex. 'Rua de Comoro, Dili') ka ''."""
    if not ativu():
        return ''
    lingua = LIAN_GOOGLE.get(lian, 'pt')
    lat, lng = round(float(lat), 5), round(float(lng), 5)
    xave = _xave('naran', lat, lng, lingua)
    testu = cache.get(xave)
    if testu is not None:
        return testu
    q = urllib.parse.urlencode({'latlng': f'{lat},{lng}', 'language': lingua, 'key': settings.GOOGLE_MAPS_KEY})
    j = _pedidu(f'{GEOCODE_URL}?{q}')
    if j is None or j.get('status') not in ('OK', 'ZERO_RESULTS'):
        if j is not None:
            log.warning('Google Geocoding: %s', j.get('status'))
        return ''
    testu = ''
    for r in j.get('results', []):
        if 'plus_code' in r.get('types', []):     # 'QH4G+2X Dili' la di'ak ba ema
            continue
        parte = [p.strip() for p in (r.get('formatted_address') or '').split(',') if p.strip() and '+' not in p]
        testu = ', '.join(parte[:2])[:100]
        if testu:
            break
    cache.set(xave, testu, CACHE_NARAN)
    return testu


def distansia_km(lat1, lng1, lat2, lng2):
    """Km tuir dalan (Google Routes) ka None (sistema uza OSRM / liña-lurus)."""
    if not ativu():
        return None
    pontu = [round(float(x), 4) for x in (lat1, lng1, lat2, lng2)]     # ~11 m: cache la sala
    xave = _xave('km', *pontu)
    km = cache.get(xave)
    if km is not None:
        return km
    j = _pedidu(ROUTES_URL, {
        'origin': {'location': {'latLng': {'latitude': pontu[0], 'longitude': pontu[1]}}},
        'destination': {'location': {'latLng': {'latitude': pontu[2], 'longitude': pontu[3]}}},
        'travelMode': 'DRIVE', 'routingPreference': 'TRAFFIC_UNAWARE',
    }, {'X-Goog-Api-Key': settings.GOOGLE_MAPS_KEY, 'X-Goog-FieldMask': 'routes.distanceMeters'})
    try:
        km = j['routes'][0]['distanceMeters'] / 1000
    except (TypeError, KeyError, IndexError):
        return None
    cache.set(xave, km, CACHE_KM)
    return km


# ---------- Peta Google (Map Tiles API): satelite no mapa foun liu (Esri satelite Dili = 2020) ----------
# Tile presiza key iha aplikasaun / browser: key ESPESIAL ba Map Tiles API de'it, kunci ba aplikasaun LIMORIDE
# (Android: pakote + SHA-1) ka domain (web). Key mai husi server kada aplikasaun loke (la iha APK, troka la presiza APK foun).
TILES_URL = 'https://tile.googleapis.com/v1/createSession'
TILE_URL = 'https://tile.googleapis.com/v1/2dtiles/{z}/{x}/{y}'
PAKOTE_ANDROID = 'tl.limoride.limoride_kliente'
SESAUN_TIPU = {
    'mapa': {'mapType': 'roadmap', 'language': 'pt-PT', 'region': 'TL'},
    'satelite': {'mapType': 'satellite', 'layerTypes': ['layerRoadmap'], 'language': 'pt-PT', 'region': 'TL'},
}


def _key_peta(kanal):
    return settings.GOOGLE_TILES_KEY_ANDROID if kanal == 'android' else settings.GOOGLE_TILES_KEY_WEB


def sesaun_peta(kanal, tipu, host=''):
    """Sesaun Map Tiles (validu ~semana 2) rai iha cache. None = la iha key / Google falla (koko fali minutu 5)."""
    import time
    key = _key_peta(kanal)
    if not key:
        return None
    xave = _xave('peta', kanal, tipu, host if kanal == 'web' else '')
    sesaun = cache.get(xave)
    if sesaun is not None:
        return sesaun or None
    headers = ({'X-Android-Package': PAKOTE_ANDROID, 'X-Android-Cert': settings.GOOGLE_ANDROID_SHA1}
               if kanal == 'android' else {'Referer': f'https://{host}/'})
    j = _pedidu(f'{TILES_URL}?key={urllib.parse.quote(key)}', SESAUN_TIPU[tipu], headers)
    if not j or not j.get('session'):
        cache.set(xave, '', 300)
        return None
    try:
        expiry = int(j.get('expiry') or 0)
    except (TypeError, ValueError):
        expiry = 0
    resta = expiry - time.time() if expiry else 86400 * 7
    sesaun = {'sesaun': j['session'], 'expiry': expiry or int(time.time() + resta)}
    cache.set(xave, sesaun, int(max(60, min(resta - 86400, 86400 * 7))))     # troka loron ida molok hotu
    return sesaun


MAPBOX_SATELITE = ('https://api.mapbox.com/styles/v1/mapbox/satellite-streets-v12/tiles/256/{z}/{x}/{y}@2x'
                   '?access_token=')


def peta_mapbox():
    """Satelite Mapbox (ho naran dalan) bainhira Google la iha. Mapa normal hela OpenStreetMap."""
    import time
    if not settings.MAPBOX_TOKEN:
        return {'google': False}
    return {'google': True, 'expiry': int(time.time()) + 86400 * 7, 'atribuisaun': '© Mapbox © OpenStreetMap',
            'satelite': MAPBOX_SATELITE + urllib.parse.quote(settings.MAPBOX_TOKEN)}


def peta_konfig(kanal, host=''):
    """Konfigurasaun peta foun ba aplikasaun ('android') ka web: Google, ka Mapbox (satelite de'it).
    {'google': False} = uza OpenStreetMap / Esri."""
    mapa = sesaun_peta(kanal, 'mapa', host)
    satelite = sesaun_peta(kanal, 'satelite', host) if mapa else None
    if not (mapa and satelite):
        return peta_mapbox()
    key = urllib.parse.quote(_key_peta(kanal))
    dadus = {'google': True, 'expiry': min(mapa['expiry'], satelite['expiry']),
             'mapa': f"{TILE_URL}?session={mapa['sesaun']}&key={key}",
             'satelite': f"{TILE_URL}?session={satelite['sesaun']}&key={key}",
             'atribuisaun': 'Google'}
    if kanal == 'android':
        dadus['android_cert'] = settings.GOOGLE_ANDROID_SHA1
    return dadus
