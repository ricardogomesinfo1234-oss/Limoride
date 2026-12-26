# Deploy ba PythonAnywhere

Python 3.10 ka liu (pilih 3.12 iha tab Web). Django 5.2.

## 1. Upload kódigu
Upload zip/`git clone` ba `/home/NARANUZA/tulahau` (folder ne'ebé iha `manage.py`). **Labele** upload `.venv`, `db.sqlite3` lokál, `__pycache__`.

## 2. Virtualenv no instala
Iha Bash console:
```
mkvirtualenv tulahau --python=python3.12
cd ~/tulahau
pip install -r requirements.txt
```

## 3. File `.env`
```
cp .env.example .env
nano .env        # troka naran uza-na'in, DJANGO_SECRET_KEY, email, password driver
```
Zona web app ne'e: `ZONA_FIXU=klien` (ba kliente) ka `ZONA_FIXU=painel` (ba staff/driver).

## 4. Database, static, konta superadmin
```
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py setup_inisial       # kria grupu no konta admin (password hatudu dala ida de'it, rai!)
```
Se iha db.sqlite3 husi laptop, upload ba `~/tulahau/db.sqlite3` (no folder `media/`) molok `migrate`.

## 5. Web app (tab Web)
- **Add a new web app** -> Manual configuration -> Python 3.12.
- **Source code / Working directory**: `/home/NARANUZA/tulahau`
- **Virtualenv**: `/home/NARANUZA/.virtualenvs/tulahau`
- **WSGI file** (klik link file nia): hamoos hotu, hakerek:
```python
import os, sys
path = '/home/NARANUZA/tulahau'
if path not in sys.path:
    sys.path.insert(0, path)
os.environ['DJANGO_SETTINGS_MODULE'] = 'tulahau.settings'
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```
- **Static files**: hatama de'it ida ne'e
  - URL `/static/` -> Directory `/home/NARANUZA/tulahau/staticfiles`
- **LABELE** hatama `/media/` iha Static files. Media (foto SIM/dokumentu) tenke liu Django atu proteje ho login.
- **Force HTTPS**: ativa. Depois klik **Reload**.

Loke `https://NARANUZA.pythonanywhere.com/`. Se erro, haree **Error log** (iha tab Web).

## 6. Zona kliente no painel (domain rua)
Iha laptop: kliente = `localhost:8000`, painel = `localhost:8001`. Iha PythonAnywhere zona hatene husi **naran domain**.

### Opsaun A (rekomenda): web app ida, domain rua
Presiza akun pagu ne'ebé permite **custom domain** no domain rasik (ex: `tulahau.com`).
1. Tab **Web** -> web app mantein ho domain `NARANUZA.pythonanywhere.com` = **zona kliente**.
2. Tau domain daruak ba **painel**: `painel.tulahau.com` (prefix tenke `painel.`, haree `PREFIX_PAINEL` iha settings).
   Iha provider domain, halo **CNAME**: `painel` -> naran DNS ne'ebé hatudu iha tab Web (`webapp-xxxx.pythonanywhere.com`).
3. Iha tab Web, hatama domain ne'e, ativa HTTPS (Let's Encrypt) ba domain ida-idak.
4. `.env`: **la tau** `ZONA_FIXU` (husik mamuk), no
   ```
   DJANGO_ALLOWED_HOSTS=naranuza.pythonanywhere.com,painel.tulahau.com
   DJANGO_CSRF_ORIGINS=https://naranuza.pythonanywhere.com,https://painel.tulahau.com
   ```
5. Reload. Kliente loke `https://naranuza.pythonanywhere.com/`, staff/driver loke `https://painel.tulahau.com/`.
   Sesaun no kookie separa automátiku (host la hanesan), hanesan localhost 8000 no 8001.

### Opsaun B: web app rua (kódigu hanesan)
Presiza akun ne'ebé permite web app rua. Web app daruak aponta ba **folder, virtualenv no database hanesan**.
Iha **WSGI file** web app daruak, tau liña sira ne'e **antes** `from django.core.wsgi import ...`:
```python
os.environ['ZONA_FIXU'] = 'painel'
os.environ['DJANGO_ALLOWED_HOSTS'] = 'naranuza2.pythonanywhere.com'
os.environ['DJANGO_CSRF_ORIGINS'] = 'https://naranuza2.pythonanywhere.com'
```
Web app dahuluk: `ZONA_FIXU=klien` (iha `.env` ka WSGI file). Hatama mós Static files `/static/` iha web app daruak.

### Opsaun C (rekomenda ba akun gratis): domain ida, jalur rua
Web app ida, domain ida (`tulahau.pythonanywhere.com`), maibé aksesu rua:

| Aksesu | Enderesu |
|---|---|
| Kliente (rejistu, mapa, bokin) | `https://tulahau.pythonanywhere.com/` |
| Login staff/admin/driver (painel) | `https://tulahau.pythonanywhere.com/painel/` |

`.env`:
```
ZONA_FIXU=jalur
DJANGO_ALLOWED_HOSTS=tulahau.pythonanywhere.com
```
- Iha `/` la iha `/login/`, `/admin/` ka `/mapa-admin/` (404). Iha `/painel/` la iha `/rejistu/`.
- Sesaun separa (kookie `painel_sessionid` ba painel), PWA ida-idak ho scope rasik (`/` no `/painel/`).
- Django admin iha `/painel/<DJANGO_ADMIN_URL>`, ex: `/painel/ruang-xave-9f3k/`.
- Laran seguru liu ho domain rua (opsaun A), maibé funsiona di'ak ba akun gratis. Proteje ho login, limite tentativa no 404.

### Opsaun D: akun gratis, zona ida de'it
`ZONA_FIXU=klien` ka `ZONA_FIXU=painel` (la rekomenda; uza opsaun C).
## 7. Email sistema (tulahau25@gmail.com)
Email ne'e mak **haruka kodigu konfirmasaun** ba email kliente depois aplikasaun instala. Email ne'e unik: la bele rejistu
hanesan kliente, driver ka staff (sistema tau iha `EMAIL_RESERVADU`).

Atu bele haruka husi Gmail, presiza **App password** (la'ós password Gmail nian):
1. Login iha akun Google `tulahau25@gmail.com` -> https://myaccount.google.com/security
2. Ativa **2-Step Verification** (verifikasaun 2 tahap) se seidauk.
3. Loke https://myaccount.google.com/apppasswords -> hakerek naran app "LIMORIDE" -> **Create** -> kopia kodigu 16 dígitu.
4. Iha server, hatama iha `.env` (LABELE hakerek iha chat, git ka kódigu):
   ```
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_HOST_USER=tulahau25@gmail.com
   EMAIL_HOST_PASSWORD=kodigu16digitu_sein_espasu
   DEFAULT_FROM_EMAIL=LIMORIDE <tulahau25@gmail.com>
   ```
   Troka hodi `nano ~/tulahau/.env`, depois **Reload** iha tab Web.
5. Tes haruka (troka `email.tujuan@gmail.com`):
   ```
   cd ~/tulahau
   python manage.py shell -c "from django.core.mail import send_mail; print(send_mail('Tes LIMORIDE', 'Email sistema funsiona.', None, ['email.tujuan@gmail.com']))"
   ```
   Se sai `1` = susesu. Se falla, haree **Error log** (kodigu `Falla haruka email kodigu`).
- Batas Gmail gratis: sai 500 email/loron. Kliente sira simu kodigu iha **Inbox** ka **Spam**.
- Kliente hetan kodigu bainhira aplikasaun instala no loke dahuluk (haree alur instalasaun).
## 8. HTTPS, GPS no instala app
PythonAnywhere fó HTTPS automátiku, nune'e GPS, instala aplikasaun (PWA) no notifikasaun funsiona iha telemóvel.

## 9. Update kódigu
```
cd ~/tulahau && git pull    # ka upload fali
workon tulahau
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```
Depois **Reload** iha tab Web.

## 10. Backup
`db.sqlite3` no folder `media/` mak dadus hotu. Download regular (tab Files) ka `cp db.sqlite3 backup-$(date +%F).sqlite3`.


## 11. Seguransa produsaun (haree mós .env.example)
Tuir ordem:
1. **Static files**: hatama de'it `/static/` -> `.../tulahau/staticfiles`. **Labele** aponta ba folder proyetu, `media/` ka `db.sqlite3`.
2. **Update static**: kada upload kódigu foun, tenke `collectstatic --noinput` no **Reload**. Karik la halo, file JS/CSS antigu
   (inklui koreksaun CSRF ba GPS) sei uza.
3. **Proteje file sensivel** (Bash console):
   ```
   chmod 600 ~/tulahau/.env ~/tulahau/db.sqlite3
   chmod 700 ~/tulahau/media
   ```
4. `.env`: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY` foun (jere ho komandu iha `.env.example`), `DJANGO_ALLOWED_HOSTS` espesífiku.
5. **Enderesu Django admin**: troka `DJANGO_ADMIN_URL=naran-susar-9f3k/` (admin la iha iha `/admin/`). Login admin iha limite
   5 tentativa sala/IP, depois bloku minutu 15.
6. **Password**: troka password `admin` (superadmin) no `DRIVER_PASSWORD_BASE`. Uza password naruk (12+ karakter).
7. **HTTPS**: ativa "Force HTTPS" iha tab Web. Bainhira HTTPS di'ak hotu, bele hatama `DJANGO_HSTS=31536000` iha `.env`.
8. **Kodigu kliente**: husik `KODIGU_HATUDU_PAINEL=0` bainhira produsaun (staff la bele haree kodigu kliente nian).
9. **Backup**: download `db.sqlite3` no `media/` regular. **Update pakote**: `pip install -U -r requirements.txt` kada fulan.
10. Haree **Error log** no **Access log** regularmente (login sala, 429, 403 barak = ema koko hack).

Proteje ne'ebé iha ona iha kódigu: CSRF ba POST hotu (GPS mós, token husi `<meta csrf-token>`), kookie HttpOnly+Secure+SameSite,
limite rejistu 10/oras/IP, limite tentativa kodigu/login/admin, kodigu 3 minutu (hash, 5 tentativa), email konta seluk la hatudu iha
rejistu, SRI ba JS/CSS CDN, media ho login, GPS limite 40/minutu/driver, sesaun painel 2 oras, header `noindex` iha painel.




## 12. Pindah ba domain rasik (https://dililomidia.com)
Aplikasaun Kliente (1.0.39+) no Driver (1.0.33+) hatene ona domain `dililomidia.com`. Kada loke, aplikasaun husu
`/api/v1/server/` ba server ne'ebé nia uza agora; se server hatán `api` foun no server foun hatán loos, aplikasaun muda
automátiku (la presiza APK foun). Server tuan mate: aplikasaun koko `dililomidia.com`, maibé muda de'it se server foun
rasik hateten nia mak utama (`SERVER_API_FOUN` iha nia `.env`). Server foun ne'ebé seidauk prontu (dadus mamuk) la simu ema.

Ordem:
1. Sosa domain `dililomidia.com` (status **Active**) no prepara server (PythonAnywhere selu ka VPS Asia/Singapura).
2. Iha provider domain: DNS `A` (VPS) ka `CNAME` (PythonAnywhere: `webapp-xxxx.pythonanywhere.com`) ba `dililomidia.com`
   no `www`. Ativa HTTPS (Let's Encrypt).
3. Instala proyetu iha server foun (bagian 1-5). `.env` server foun:
   ```
   DJANGO_ALLOWED_HOSTS=dililomidia.com,www.dililomidia.com
   DJANGO_CSRF_ORIGINS=https://dililomidia.com,https://www.dililomidia.com
   ZONA_FIXU=jalur
   ```
   Kopia `.env` seluk (email, Firebase, SECRET_KEY hanesan) husi server tuan. **Labele** haruka `.env` iha chat/git.
4. Kopia dadus: `db.sqlite3`, `media/` no `privadu/` husi server tuan ba server foun (token login hanesan: ema la presiza login fali).
   Kopia dahuluk atu koko; **kopia fali ikus liu** (oras kalma, ex. kalan) momentu molok pasu 6, atu dadus foun la lakon.
5. Koko `https://dililomidia.com/` no `https://dililomidia.com/painel/` (login Admin).
6. Bainhira hotu di'ak: hatama iha `.env` server foun **no** server tuan, depois Reload rua-rua:
   ```
   SERVER_API_FOUN=https://dililomidia.com/api/v1/
   ```
   Hahú momentu ne'e, labele uza server tuan ona ba dadus foun (ema hotu muda ba server foun).
7. Husik server tuan moris semana balun: aplikasaun versaun tuan (molok Kliente 1.0.39 / Driver 1.0.33) la muda automátiku;
   haruka sira update (menu **Update Aplikasaun**). Depois mak taka server tuan.

## 13. Google Maps (buka fatin, naran fatin, km tarifa)
Server mak husu Google (Main/google_mapa.py); key **la iha** aplikasaun, AndroidManifest ka browser. Mapa (tile) kontinua
OpenStreetMap / satelite. `GOOGLE_MAPS_KEY` mamuk ka Google falla: sistema uza OpenStreetMap + OSRM hanesan uluk.

1. https://console.cloud.google.com -> projetu foun (ex. `limoride`) -> **Billing** (kartaun).
2. **APIs & Services -> Library**, ativa: **Places API (New)**, **Geocoding API**, **Routes API**.
3. **Credentials -> Create credentials -> API key**. Edit key:
   - **API restrictions**: hili de'it API 3 iha leten.
   - **Application restrictions**: VPS ho IP fixu = **IP addresses** (IP server). PythonAnywhere gratis la iha IP fixu: husik
     "None", maibé API restrictions + limite iha pasu 4 tenke iha.
4. **Quotas** (kada API) no **Billing -> Budgets & alerts**: tau limite kada loron no avizu email (ex. $10 / fulan).
5. Iha server (Bash console, la'ós chat): `workon tulahau`, `cd ~/tulahau`, `python manage.py pasang_google` -> tempel key
   (la mosu iha ekran) -> Reload. Haree: `python manage.py pasang_google --haree`.
6. Koko: buka "Timor Plaza" iha mapa kliente. Rezultadu mosu: Google la'o.

Poupa osan: rezultadu rai iha cache (buka loron 7, naran fatin loron 30, km loron 1), no uza-na'in ida maksimu
buka 120 / naran 200 / km 300 kada oras.

## 14. Peta Google foun liu (satelite no mapa)
Satelite Esri ba Dili mai husi 2020. Peta Google (Map Tiles API) hatudu iha leten mapa grátis iha aplikasaun Kliente
(1.0.41+), Driver (1.0.34+) no web; tile Google falla -> OpenStreetMap / Esri iha okos mak mosu. Key mai husi server
(la iha APK), troka key la presiza APK foun.

Tile presiza key iha telemovel / browser, entaun kria key **rua foun**, Map Tiles API de'it (la'ós `GOOGLE_MAPS_KEY`):
1. Google Cloud -> **APIs & Services -> Library** -> ativa **Map Tiles API**.
2. **Key Android** (`GOOGLE_TILES_KEY_ANDROID`): Credentials -> Create credentials -> API key -> Edit:
   - Application restrictions: **Android apps** -> aumenta rua:
     `tl.limoride.limoride_kliente` no `tl.limoride.limoride_driver`, SHA-1 `CE:E8:65:D6:39:81:17:F7:01:99:6B:A4:DC:69:D6:53:8B:4A:D7:36`
   - API restrictions: **Map Tiles API** de'it.
   - Play Store (Play App Signing): Play Console -> App integrity -> kopia SHA-1 "App signing key" no aumenta mós
     (pakote rua). Iha `.env`, `GOOGLE_ANDROID_SHA1` = SHA-1 ne'ebé APK ema uza (APK husi website: valór default).
3. **Key Web** (`GOOGLE_TILES_KEY_WEB`): API key foun -> Application restrictions: **Websites** ->
   `https://tulahau.pythonanywhere.com/*` (no domain foun, ex. `https://dililomidia.com/*`). API restrictions: Map Tiles API.
4. **Budgets & alerts** no **Quotas** ba Map Tiles API (ex. limite tile kada loron).
5. Server (Bash console, la'ós chat): `python manage.py pasang_google` -> tempel key Android no Web -> Reload.
6. Koko: loke aplikasaun (taka no loke fali) -> mapa iha "Google" iha kanto karuk okos; troka Satelite.
