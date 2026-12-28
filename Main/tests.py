from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from account.models import tb_log

KLIEN = {'HTTP_HOST': 'localhost:8000'}
PAINEL = {'HTTP_HOST': 'localhost:8001'}
PAINEL_HOST = {'HTTP_HOST': 'painel.localhost:8000'}


@override_settings(LOGIN_KONFIRMA_EMAIL=False)     # konfirmasaun browser foun: teste iha AparelluTest
class ZonaTest(TestCase):
    """Aplikasaun kliente no painel separa: URL zona seluk = 404, sesaun la bolu malu."""

    def setUp(self):
        cache.clear()
        for naran in ('Superadmin', 'Admin', 'Staff', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.super = self._user('super@x.com', 'Superadmin', superuser=True)
        self.admin = self._user('admin@x.com', 'Admin')
        self.staff = self._user('staff@x.com', 'Staff')
        self.kliente = self._user('kli@x.com', 'Kliente')

    def _masuk(self, user):
        """force_login + salin kookie ba naran kookie painel (middleware zona)."""
        self.client.force_login(user)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value

    def _user(self, email, grupu, superuser=False):
        user = User.objects.create_user(email, email=email, password='Rahasia-Kuat-123',
                                        is_superuser=superuser, is_staff=superuser)
        user.groups.add(Group.objects.get(name=grupu))
        return user

    # ---- Zona kliente ----
    def test_klien_hanya_tampilkan_rejistu(self):
        r = self.client.get('/', **KLIEN)
        self.assertTemplateUsed(r, 'Home/landing.html')      # ema foun: landing page
        for url in (reverse('login'), reverse('lista_driver')):
            self.assertNotIn(url, r.content.decode())     # landing la hatudu link zona painel
        r = self.client.get(reverse('rejistu_kliente'), **KLIEN)
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        for url in (reverse('login'), reverse('lista_driver')):
            self.assertNotIn(url, html)
        self.assertNotIn('menu-okos', html)       # ema seidauk login: la iha menu okos

    def test_tabela_lista_iha_numeru(self):
        # Tabela lista: kolunu "No." ho numeru 1, 2, 3... (forloop); Page kontinua iha pájina tuir mai
        from django.contrib.auth.models import Group, User
        from django.core.paginator import Paginator
        from Main.templatetags.lian_tags import numeru
        admin = User.objects.create_user('adm-nu', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        for i in range(2):
            User.objects.create_user(f'kli-nu{i}', email=f'kli{i}@example.com').groups.add(
                Group.objects.get_or_create(name='Kliente')[0])
        self.client.force_login(admin)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        r = self.client.get(reverse('lista_kliente'), **PAINEL)
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn('>No.</th>', html)
        self.assertIn('<td class="text-muted">1</td>', html)
        self.assertIn('<td class="text-muted">2</td>', html)
        self.assertEqual(numeru(Paginator(list(range(30)), 10).page(2), 1), 11)
        self.assertEqual(numeru([1, 2], 2), 2)

    def test_admin_uza_sidebar(self):
        # Admin: sidebar; kliente/driver: menu okos
        from django.contrib.auth.models import Group, User
        admin = User.objects.create_user('adm-okos', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        html = self.client.get(reverse('lista_driver')).content.decode()
        # Admin: menu hotu iha SIDEBAR (karuk) ho butaun ☰ ba telemóvel; la iha menu okos
        for xave in ('class="sidebar-admin"', 'id="butaun-sidebar"', 'iha-sidebar', reverse('tarifa_km'),
                     reverse('rankin'), reverse('lista_kliente')):
            self.assertIn(xave, html)
        self.assertNotIn('class="menu-okos"', html)

    def test_klien_url_painel_404(self):
        for nama in ('login', 'mapa_admin', 'lista_konta', 'lista_log', 'driver_dashboard'):
            self.assertEqual(self.client.get(reverse(nama), **KLIEN).status_code, 404, nama)
        self.assertEqual(self.client.get('/admin/', **KLIEN).status_code, 404)

    def test_klien_login_staff_la_bele(self):
        self.client.force_login(self.admin)
        r = self.client.get('/', **KLIEN)
        # Staff la tama aplikasaun kliente: logout automátiku
        self.assertRedirects(r, reverse('rejistu_kliente'), fetch_redirect_response=False)
        self.assertNotIn('_auth_user_id', self.client.session)

    # ---- Zona painel ----
    def test_painel_url_kliente_404(self):
        for nama in ('rejistu_kliente', 'konfirma_kodigu', 'bokin', 'driver_detail'):
            args = [1] if nama in ('bokin', 'driver_detail') else []
            self.assertEqual(self.client.get(reverse(nama, args=args), **PAINEL).status_code, 404, nama)

    def test_painel_deteksi_host_dan_porta(self):
        self.assertEqual(self.client.get(reverse('login'), **PAINEL).status_code, 200)
        self.assertEqual(self.client.get(reverse('login'), **PAINEL_HOST).status_code, 200)

    def test_painel_anonim_dialihkan_ke_login(self):
        r = self.client.get(reverse('mapa_admin'), **PAINEL)
        # Depois login fila ba pájina ne'ebé loke (ex: klik notifikasaun push)
        self.assertRedirects(r, reverse('login') + '?next=%2Fmapa-admin%2F', fetch_redirect_response=False)
        r = self.client.get(reverse('mapa_json'), **PAINEL)
        self.assertEqual(r.status_code, 403)

    def test_painel_login_semua_peran(self):
        for email, tujuan in (('super@x.com', '/mapa-admin/'),('admin@x.com', '/mapa-admin/'),
                              ('staff@x.com', '/mapa-admin/')):
            self.client.logout()
            r = self.client.post(reverse('login'), {'username': email, 'password': 'Rahasia-Kuat-123'}, **PAINEL)
            self.assertEqual(r.status_code, 302, email)
            self.assertEqual(self.client.get('/', **PAINEL).url, tujuan, email)
            self.assertTrue(tb_log.objects.filter(aksaun='login', naran_user=email).exists())

    def test_painel_kliente_tidak_bisa_login(self):
        r = self.client.post(reverse('login'), {'username': 'kli@x.com', 'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_dikunci_setelah_gagal_berulang(self):
        for _ in range(5):
            self.client.post(reverse('login'), {'username': 'admin@x.com', 'password': 'salah'}, **PAINEL)
        r = self.client.post(reverse('login'), {'username': 'admin@x.com', 'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertEqual(r.status_code, 429)
        self.assertTrue(tb_log.objects.filter(aksaun='login_bloku').exists())

    def test_sesi_dua_zona_terpisah(self):
        self.client.post(reverse('login'), {'username': 'admin@x.com', 'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertIn('painel_sessionid', self.client.cookies)
        # Zona kliente (host sama 'localhost') tidak ikut login
        r = self.client.get(reverse('lista_pedidu'), **KLIEN)
        self.assertRedirects(r, reverse('rejistu_kliente'), fetch_redirect_response=False)

    # ---- Hak akses per peran ----
    def test_staff_tidak_bisa_kelola(self):
        self._masuk(self.staff)
        for nama in ('lista_konta', 'lista_log', 'konta_foun', 'tarifa_km', 'tarifa_kareta'):
            self.assertEqual(self.client.get(reverse(nama), **PAINEL).status_code, 403, nama)
        # Staff ho munisípiu: relatoriu, depozitu no rejistu driver (munisípiu nian de'it)
        from Ojek.models import tb_munisipiu, tb_staff_munisipiu
        tb_staff_munisipiu.objects.create(user=self.staff, munisipiu=tb_munisipiu.objects.get_or_create(nome='Dili')[0])
        for nama in ('mapa_admin', 'lista_driver', 'lista_kliente', 'lista_pedidu', 'driver_foun', 'relatoriu',
                     'depozitu_lista', 'online_dashboard', 'online_relatoriu'):
            self.assertEqual(self.client.get(reverse(nama), **PAINEL).status_code, 200, nama)
        r = self.client.post(reverse('kliente_bloku', args=[self.kliente.pk]), **PAINEL)
        self.assertEqual(r.status_code, 403)

    def test_admin_tidak_bisa_konta_dan_log_tapi_bisa_relatoriu(self):
        self._masuk(self.admin)
        self.assertEqual(self.client.get(reverse('relatoriu'), **PAINEL).status_code, 200)
        self.assertEqual(self.client.get(reverse('lista_konta'), **PAINEL).status_code, 200)  # Admin kontrola Staff
        r = self.client.post(reverse('konta_foun'), {'naran_kompletu': 'X', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'x@x.com', 'grupu': 'Admin', 'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertEqual(r.status_code, 200)  # Admin la bele kria Admin
        self.assertFalse(User.objects.filter(email='x@x.com').exists())
        r = self.client.post(reverse('konta_foun'), {'naran_kompletu': 'X', 'email': 'x@x.com', 'grupu': 'Staff', 'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertEqual(r.status_code, 200)  # Staff tenke iha munisípiu
        from Ojek.models import tb_munisipiu
        dili = tb_munisipiu.objects.get_or_create(nome='Dili')[0]
        r = self.client.post(reverse('konta_foun'), {'naran_kompletu': 'X', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'x@x.com', 'grupu': 'Staff', 'munisipiu': dili.pk, 'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(User.objects.get(email='x@x.com').staff_munisipiu.munisipiu, dili)
        self.assertEqual(self.client.post(reverse('konta_toggle', args=[self.staff.pk]), **PAINEL).status_code, 302)
        self.assertEqual(self.client.post(reverse('konta_toggle', args=[self.super.pk]), **PAINEL).status_code, 404)
        self.assertEqual(self.client.get(reverse('lista_log'), **PAINEL).status_code, 200)   # Admin: Log no dashboard Owner
        self.assertEqual(self.client.get(reverse('owner_dashboard'), **PAINEL).status_code, 200)
        self.assertEqual(self.client.get('/admin/', **PAINEL).status_code, 302)  # Django admin: Superadmin de'it

    def test_superadmin_kelola_konta(self):
        from Ojek.models import tb_munisipiu
        self._masuk(self.super)
        r = self.client.post(reverse('konta_foun'), {
            'naran_kompletu': 'Ana Staff', 'email': 'ana@x.com', 'grupu': 'Staff',
            'munisipiu': tb_munisipiu.objects.get_or_create(nome='Dili')[0].pk,
            'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertRedirects(r, reverse('lista_konta'), fetch_redirect_response=False)
        ana = User.objects.get(email='ana@x.com')
        self.assertTrue(ana.groups.filter(name='Staff').exists())
        self.assertFalse(ana.is_staff or ana.is_superuser)

        self.client.post(reverse('konta_toggle', args=[ana.pk]), **PAINEL)
        ana.refresh_from_db()
        self.assertFalse(ana.is_active)
        # Superadmin la bele toggle rasik / Superadmin seluk
        r = self.client.post(reverse('konta_toggle', args=[self.super.pk]), **PAINEL)
        self.assertEqual(r.status_code, 404)

        self.assertEqual(self.client.get(reverse('lista_log'), **PAINEL).status_code, 200)
        self.assertEqual(self.client.get('/admin/', **PAINEL).status_code, 200)

    def test_superadmin_masuk_lewat_login_django_admin(self):
        # Halaman login Django aktif di /admin/ (painel de'it), la redirect ba login painel
        r = self.client.get('/admin/', **PAINEL, follow=True)
        self.assertEqual(r.redirect_chain[-1][0].split('?')[0], '/admin/login/')
        self.assertContains(r, 'LIMORIDE Superadmin')
        r = self.client.post('/admin/login/?next=/admin/', {
            'username': 'super@x.com', 'password': 'Rahasia-Kuat-123', 'next': '/admin/'}, **PAINEL)
        self.assertRedirects(r, '/admin/', fetch_redirect_response=False)
        # Superadmin tama pájina sistema (mapa-admin) liuhusi home; Django admin liuhusi /admin/
        self.assertRedirects(self.client.get('/', **PAINEL), '/mapa-admin/', fetch_redirect_response=False)

    def test_pendaftaran_driver_publik_tidak_ada(self):
        self.assertEqual(self.client.get('/rejistu-driver/', **PAINEL).status_code, 404)
        self.assertNotIn('rejistu-driver', self.client.get(reverse('login'), **PAINEL).content.decode())

    def test_admin_bloku_kliente_dan_kliente_tidak_bisa_masuk(self):
        self._masuk(self.admin)
        self.client.post(reverse('kliente_bloku', args=[self.kliente.pk]), **PAINEL)
        self.kliente.refresh_from_db()
        self.assertFalse(self.kliente.is_active)
        self.assertTrue(tb_log.objects.filter(aksaun='kliente_bloku').exists())

    # ---- PWA hamoos ona, media ----
    def test_la_iha_manifest_pwa(self):
        self.assertEqual(self.client.get('/manifest.webmanifest', **KLIEN).status_code, 404)
        self.assertEqual(self.client.get('/manifest.webmanifest', **PAINEL).status_code, 404)

    def test_media_sensitif_tidak_terbuka(self):
        self.assertEqual(self.client.get('/media/driver/sim/x.png', **KLIEN).status_code, 404)
        self.client.force_login(self.kliente)
        self.assertEqual(self.client.get('/media/driver/sim/x.png', **KLIEN).status_code, 404)
        # Foto ojek buka (login kliente), file la iha = 404 husi static, la'ós husi zona
        self.assertEqual(self.client.get('/media/driver/sim/x.png', **PAINEL).status_code, 404)

    def test_painel_noindex(self):
        r = self.client.get(reverse('login'), **PAINEL)
        self.assertIn('noindex', r['X-Robots-Tag'])


class EmailGoogleScriptTest(TestCase):
    """Email gratis liu husi Google Apps Script (Gmail rasik)."""

    def _resposta(self, testu):
        from unittest import mock
        r = mock.MagicMock()
        r.__enter__.return_value.read.return_value = testu.encode()
        return r

    def test_send_mail_liu_google_script(self):
        import json
        from unittest import mock

        from django.core.mail import send_mail
        from django.test import override_settings

        with override_settings(EMAIL_BACKEND='Main.email_google.GoogleScriptBackend',
                               GOOGLE_SCRIPT_URL='https://script.google.com/macros/s/X/exec',
                               GOOGLE_SCRIPT_SEGREDU='seg-123', DEFAULT_FROM_EMAIL='LIMORIDE <a@example.com>'), \
                mock.patch('Main.email_google.urllib.request.urlopen',
                           return_value=self._resposta('{"ok": true, "resta": 99}')) as urlopen:
            n = send_mail('Kodigu', 'Ita-nia kodigu: 123456', None, ['kli@example.com'])
        self.assertEqual(n, 1)
        pedidu = urlopen.call_args[0][0]
        self.assertEqual(pedidu.full_url, 'https://script.google.com/macros/s/X/exec')
        dadus = json.loads(pedidu.data)
        self.assertEqual((dadus['segredu'], dadus['to'], dadus['naran']), ('seg-123', 'kli@example.com', 'LIMORIDE'))
        self.assertIn('123456', dadus['text'])

    def test_script_erro_ka_la_json_falha(self):
        from unittest import mock

        from django.core.mail import send_mail
        from django.test import override_settings

        with override_settings(EMAIL_BACKEND='Main.email_google.GoogleScriptBackend',
                               GOOGLE_SCRIPT_URL='https://script.google.com/macros/s/X/exec',
                               GOOGLE_SCRIPT_SEGREDU='seg'):
            for testu in ('{"ok": false, "erro": "segredu la loos"}', '<html>Sign in</html>'):
                with mock.patch('Main.email_google.urllib.request.urlopen', return_value=self._resposta(testu)):
                    with self.assertRaises(RuntimeError):
                        send_mail('K', 'x', None, ['kli@example.com'])
                    self.assertEqual(send_mail('K', 'x', None, ['kli@example.com'], fail_silently=True), 0)


class EmailBrevoTest(TestCase):
    """Email liu husi Brevo HTTP API (PythonAnywhere gratis la bele SMTP Gmail)."""

    def test_send_mail_liu_brevo_api(self):
        import json
        from unittest import mock

        from django.core.mail import send_mail
        from django.test import override_settings

        class Resposta:
            status = 201

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        with override_settings(EMAIL_BACKEND='Main.email_brevo.BrevoBackend', BREVO_API_KEY='xkeysib-test',
                               DEFAULT_FROM_EMAIL='LIMORIDE <sistema@example.com>'), \
                mock.patch('Main.email_brevo.urllib.request.urlopen', return_value=Resposta()) as urlopen:
            n = send_mail('Kodigu', 'Ita-nia kodigu: 123456', None, ['kli@example.com'])
        self.assertEqual(n, 1)
        pedidu = urlopen.call_args[0][0]
        self.assertEqual(pedidu.full_url, 'https://api.brevo.com/v3/smtp/email')
        self.assertEqual(pedidu.get_header('Api-key'), 'xkeysib-test')
        dadus = json.loads(pedidu.data)
        self.assertEqual(dadus['sender'], {'email': 'sistema@example.com', 'name': 'LIMORIDE'})
        self.assertEqual(dadus['to'], [{'email': 'kli@example.com'}])
        self.assertIn('123456', dadus['textContent'])


class ZonaUrlHotuTest(TestCase):
    """Pájina foun tenke rejista iha Main/zona.py; se lae, iha server (zona ativu) sai 404 maske tes seluk OK."""

    def test_url_hotu_iha_zona(self):
        from django.urls import get_resolver
        from Main import zona

        def naran(lista):
            for p in lista:
                if str(p.pattern).startswith('api/') or getattr(p, 'app_name', None) == 'admin':
                    continue
                if hasattr(p, 'url_patterns'):
                    yield from naran(p.url_patterns)
                elif p.name:
                    yield p.name
        self.assertEqual(set(naran(get_resolver().url_patterns)) - zona.BELE_KLIEN - zona.BELE_PAINEL, set())


class LandingTest(TestCase):
    """Ema seidauk login loke website: landing page (la'ós login), ho link download no tarifa agora."""

    def test_ema_foun_hetan_landing(self):
        r = self.client.get(reverse('home'), **KLIEN)
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, 'Home/landing.html')
        self.assertContains(r, 'id="lp-km"')                       # meter distánsia / folin iha hero
        self.assertContains(r, reverse('rejistu_kliente'))           # uza iha web
        self.assertContains(r, 'lp-btn-lalais')                      # App Store seidauk iha: 'lalais'
        self.assertNotContains(r, 'lp-btn-loja')                     # Admin seidauk upload aplikasaun
        # Painel: ema seidauk login sei ba login (la'ós landing)
        self.assertRedirects(self.client.get(reverse('home'), **PAINEL), reverse('login'), fetch_redirect_response=False)

    def test_link_google_play_no_app_store(self):
        from Ojek.models import tb_aplikasaun
        tb_aplikasaun.objects.create(app='kliente', versaun='1.0.52',
                                     link='https://play.google.com/store/apps/details?id=tl.limoride.limoride_kliente',
                                     link_app_store='https://apps.apple.com/app/limoride/id123')
        r = self.client.get(reverse('home'), **KLIEN)
        self.assertContains(r, 'https://play.google.com/store/apps/details?id=tl.limoride.limoride_kliente')
        self.assertContains(r, 'https://apps.apple.com/app/limoride/id123')
        self.assertNotContains(r, 'lp-btn-lalais')

    def test_tarifa_metru_hatudu(self):
        from Ojek.models import tb_tarifa_aumenta, tb_tarifa_km
        tb_tarifa_km.objects.filter(jenis_kendaraan='ojek').delete()
        tb_tarifa_aumenta.objects.filter(jenis_kendaraan='ojek').update(modu='manual')
        tb_tarifa_km.objects.create(jenis_kendaraan='ojek', km='0.50', folin='0.50')
        tb_tarifa_km.objects.create(jenis_kendaraan='ojek', km='1.00', folin='1.00')
        r = self.client.get(reverse('home'), **KLIEN)
        self.assertContains(r, '<dt>500 m</dt><dd>$0.50</dd>', html=True)
        self.assertContains(r, '<dt>1 km</dt><dd>$1.00</dd>', html=True)

    def test_form_link_app_store_validu(self):
        from Ojek.forms import AplikasaunForm
        dadus = {'link': 'https://play.google.com/store/apps/details?id=x', 'link_app_store': 'https://example.com/x',
                 'versaun': '1.0.1', 'status': 'taka'}
        form = AplikasaunForm(dadus)
        self.assertFalse(form.is_valid())
        self.assertIn('link_app_store', form.errors)
        dadus['link_app_store'] = 'https://apps.apple.com/app/limoride/id123'
        self.assertNotIn('link_app_store', AplikasaunForm(dadus).errors)

    def test_topbar_navbar_slider_faq(self):
        from django.conf import settings
        r = self.client.get(reverse('home'), **KLIEN)
        for kodigu in ('tet', 'id', 'en', 'pt'):                       # lian hili ho bandeira
            self.assertContains(r, f'img/bandeira/{kodigu}.svg')
            self.assertContains(r, reverse('troka_lian', args=[kodigu]))
        self.assertContains(r, 'Dili, Timor-Leste')                    # fatin padraun
        self.assertNotContains(r, 'href="tel:')                         # Admin seidauk hatama telefone
        self.assertContains(r, 'aria-roledescription="slide"', count=3)
        for ancora in ('inisiu', 'folin', 'oinsa', 'driver', 'pergunta', 'kontaktu', 'download'):
            self.assertContains(r, f'id="{ancora}"')
        self.assertContains(r, '<details>', count=5)
        self.assertContains(r, f' {settings.KODIGU_VALIDU_MINUTU};')      # kodigu validu minutu hira

    def test_admin_hatama_kontaktu_website(self):
        from django.contrib.auth.models import Group, User
        from Ojek.models import tb_kontaktu
        admin = User.objects.create_user('adm-k', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        self.assertContains(self.client.get(reverse('kontaktu_website'), **PAINEL), 'name="telefone"')
        r = self.client.post(reverse('kontaktu_website'), {'telefone': 'abc', 'email': '', 'enderesu': 'Dili', 'whatsapp': ''}, **PAINEL)
        self.assertEqual(r.status_code, 200)                            # númeru la loos: la rai
        self.assertEqual(tb_kontaktu.atual().telefone, '')
        r = self.client.post(reverse('kontaktu_website'), {'telefone': '+670 7712 3456', 'email': 'info@dililimodia.com',
                                                           'enderesu': 'Comoro, Dili', 'whatsapp': '+670 7712 3456'}, **PAINEL)
        self.assertRedirects(r, reverse('kontaktu_website'), fetch_redirect_response=False)
        self.client.logout()
        r = self.client.get(reverse('home'), **KLIEN)
        self.assertContains(r, 'href="tel:+67077123456"')
        self.assertContains(r, 'href="https://wa.me/67077123456"')
        self.assertContains(r, 'mailto:info@dililimodia.com')
        self.assertContains(r, 'Comoro, Dili')
        kliente = User.objects.create_user('kli-k', password='x-Kli-12345')
        self.client.force_login(kliente)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        self.assertNotEqual(self.client.get(reverse('kontaktu_website'), **PAINEL).status_code, 200)
