# LIMORIDE

Sistema ojek online (Django, function-based views, tema matak/hijau). Lian: Tetun (bazeia), Indonesia, English, Português; troka liuhusi menu globe iha kanan leten.

Database (naran kolom, label, status), template, no mensajem erro form hotu uza Tetun. Lian seluk hotu mai husi `Main/disionariu.py`.

## Hala'o

```
.venv\Scripts\activate
python manage.py migrate
python manage.py setup_inisial       # kria grupu Admin/Driver/Kliente + konta admin (password hatudu dala ida de'it)
python manage.py runserver
```

Loke http://127.0.0.1:8000/. Test: `python manage.py test`.

## Aplikasaun rua (zona)

Sistema ida de'it maibé hatudu aplikasaun rua tuir host/porta:

| Zona | Hala'o | Loke | Ba se |
|---|---|---|---|
| **Kliente** | `python manage.py runserver 8000` | http://localhost:8000/ | Kliente (rejistu + mapa + bokin). La iha menu/link ba login staff. |
| **Painel** | `python manage.py runserver 8001` | http://localhost:8001/ (ka http://painel.localhost:8000/) | Superadmin, Admin, Staff, Driver |

- URL zona seluk simu **404** (la 403): iha 8000 la iha `/login/`, `/admin/`, `/mapa-admin/`; iha 8001 la iha `/rejistu/`.
- Sesaun separa (kookie painel naran `painel_sessionid`), nune'e login iha zona ida la afeta seluk.
- Instala PWA husi zona ida-idak: aplikasaun rua ho naran/kór la hanesan.
- Troka porta/prefix iha `settings.py`: `PORTA_PAINEL`, `PREFIX_PAINEL`. `ZONA_PISAH = False` hodi taka separasaun (mode tes).

## Role

| Role | Asesu |
|---|---|
| **Superadmin** | Hotu: konta Admin/Staff (kria, desativa, reset password), log aktividade, Django admin (`/admin/`), relatoriu, driver, kliente |
| **Admin** | Driver (rejistu/edit/aprova/reset password), relatoriu osan, bloku kliente, mapa, pedidu |
| **Staff** | Haree de'it: mapa, lista driver, kliente, pedidu; bele troka status driver. La bele edit/aprova/haree osan total |
| **Driver** | Dashboard, status, pedidu rasik |
| **Kliente** | Mapa ojek, bokin, pedidu rasik (zona kliente de'it) |

`python manage.py setup_inisial` kria grupu hotu no halo konta `admin` sai **Superadmin**.

## Seguransa

- Login painel: limite 5 tentativa sala (kada konta+IP) -> bloku minutu 15; sesaun painel hotu iha oras 2.
- Log aktividade (login, logout, aprova driver, bloku kliente, konta foun...) iha `/log/` (Superadmin de'it).
- Foto SIM/dokumentu iha `media/` bele asesu de'it husi painel ho login; zona kliente haree foto ojek de'it.
- Painel hatama header `noindex` (la tama Google).
- Produsaun: `DEBUG=False`, SECRET_KEY foun, HTTPS (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`), `ALLOWED_HOSTS` espesífiku.

## Alur

1. **Kliente** rejistu/login, haree mapa ojek ativu (ojek ida-idak iha kór pontu rasik), klik ojek -> detalle -> hili destinu iha mapa -> **Bokin**. Distansia no tarifa hatudu molok bokin.
2. Sistema kria **notifikasaun** iha dashboard ojek no haruka **email** (durante development sai iha terminal).
3. Ojek loke mensajem -> direta ba **Google Maps** fatin kliente. Ojek klik **OK/Simu** -> kliente haree rota ojek ba foti (pozisaun ojek atualiza kada segundu 4).
4. Ojek hatudu *pasajeiru kaer* no *remata*. Pagamentu = distansia (km) x tarifa.
5. **Admin** haree mapa ojek hotu (kór la hanesan), rejistu/edit driver, troka status, no haree relatoriu osan tuir ojek.

Status ojek: Aktivu, La Aktivu, Moras, Antar Pasajeiru (automátiku), Halangan Seluk. Ba *Moras* no *Halangan Seluk*, deskrisaun halangan tenke prense.

## Naran kolom database

| Tabela | Kolom ne'ebé importante |
|---|---|
| `tb_driver` | `kor` (kór mapa), `latitude`, `longitude`, `status`, `deskrisaun_halangan`, `plat_motor`, `tipu_sim`, `numeru_sim` |
| `tb_pedidu` | `foti_lat`/`foti_lng` (fatin foti), `destinu_lat`/`destinu_lng`/`destinu_deskrisaun`, `distansia_km`, `tarifa`, `status` |
| `tb_notifikasaun` | `mensajem`, `lee_ona` |

## Konfigurasaun

- Tarifa: `TARIFA_PER_KM` no `TARIFA_MINIMU` iha `tulahau/settings.py` (USD). Distansia kalkula liña-lurus husi fatin foti ba destinu.
- Email: `EMAIL_BACKEND` console ba development; troka ba SMTP ba produsaun.
- Aumenta testu/lian: `Main/disionariu.py` (xave, Tetun, Indonesia, English, Português), uza liuhusi `{% t 'xave' %}`.

## Nota produsaun

- Foto SIM/motor/dokumentu rai iha `media/` no sirvi durante `DEBUG=True`. Ba produsaun, uza view ne'ebé limita asesu ba admin no driver nain.
- Mapa uza OpenStreetMap no rota OSRM públiku (la presiza API key).
- GPS browser presiza HTTPS (kuando la'ós localhost).
