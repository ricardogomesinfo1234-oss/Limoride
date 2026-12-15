from unittest import mock
import re
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from account.models import tb_kodigu

KLIEN = {'HTTP_HOST': 'localhost:8000'}
PAINEL = {'HTTP_HOST': 'localhost:8001'}


class KodigguKlienteTest(TestCase):
    """Kodigu validu minutu 3; hotu = haruka foun automátiku; staff haree no haruka fali husi detalle."""

    def setUp(self):
        cache.clear()
        for naran in ('Staff', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.staff = User.objects.create_user('staff@x.com', email='staff@x.com', password='Rahasia-Kuat-123')
        self.staff.groups.add(Group.objects.get(name='Staff'))

    def _rejistu(self):
        r = self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Ricardo', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'kli@x.com'}, **KLIEN)
        self.assertRedirects(r, reverse('konfirma_kodigu'), fetch_redirect_response=False)
        # Kodigu haruka automátiku bainhira pájina konfirmasaun loke (la hakerek email fali)
        self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        return User.objects.get(email='kli@x.com')

    def test_rejistu_haruka_otp_automatiku_no_tama(self):
        r = self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Ricardo', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'kli@x.com'}, **KLIEN)
        self.assertRedirects(r, reverse('konfirma_kodigu'), fetch_redirect_response=False)
        r = self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        self.assertContains(r, 'id="otp"')               # direta kampu OTP, la husu email fali
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['kli@x.com'])
        kodigu = re.search(r'\b\d{6}\b', mail.outbox[0].body).group()
        r = self.client.post(reverse('konfirma_kodigu'), {'kodigu': kodigu}, **KLIEN)
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertIn('_auth_user_id', self.client.session)

    def test_email_falha_hatudu_mensajem_erro(self):
        self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Ricardo', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'kli@x.com'}, **KLIEN)
        with mock.patch('account.views.send_mail', side_effect=OSError('SMTP la iha')), \
                self.assertLogs('account.views', 'ERROR'), self.settings(KODIGU_HATUDU_PAINEL=False):
            r = self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        self.assertEqual([m.message for m in r.context['messages']], ['email_kodigu_falha'])

    def test_email_falha_kodigu_iha_painel_husu_admin(self):
        # KODIGU_HATUDU_PAINEL=1: email la sai -> mensajem husu kodigu ba Admin/Staff, kampu OTP nafatin
        self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Ricardo', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'kli@x.com'}, **KLIEN)
        with mock.patch('account.views.send_mail', side_effect=OSError('SMTP la iha')), \
                self.assertLogs('account.views', 'ERROR'), self.settings(KODIGU_HATUDU_PAINEL=True):
            r = self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        self.assertEqual([m.message for m in r.context['messages']], ['kodigu_husu_admin'])
        self.assertContains(r, 'id="otp"')

    def test_telefone_konta_antigu_troka_deit_depois_otp_loos(self):
        kliente = self._rejistu()
        self._konfirma(kliente)
        self.client.logout()
        self.client.cookies.clear()
        self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Ema Seluk', 'nasaun': 'Indonesia', 'numeru_telefone': '81111111', 'email': 'kli@x.com'}, **KLIEN)
        kliente.kliente_perfil.refresh_from_db()
        self.assertEqual(kliente.kliente_perfil.numeru_telefone, '77000000')   # seidauk OTP: la troka
        self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        self._konfirma(kliente)
        kliente.kliente_perfil.refresh_from_db()
        self.assertEqual(kliente.kliente_perfil.numeru_telefone, '81111111')

    def test_email_sistema_tulahau25_pengirim_kodigu_no_la_bele_rejistu(self):
        from django.conf import settings
        self.assertEqual(settings.EMAIL_SISTEMA, 'tulahau25@gmail.com')
        self.assertIn('tulahau25@gmail.com', settings.EMAIL_RESERVADU)
        # Kodigu konfirmasaun haruka husi email sistema ba email kliente
        kliente = self._rejistu()
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('tulahau25@gmail.com', mail.outbox[0].from_email)
        self.assertEqual(mail.outbox[0].to, ['kli@x.com'])
        # Email sistema la bele uza hodi rejistu kliente (la kria konta, la haruka kodigu)
        self.client.logout()
        for varia in ('tulahau25@gmail.com', 'TulaHau25@Gmail.com'):
            r = self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Hacker', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': varia}, **KLIEN)
            self.assertEqual(r.status_code, 200)                            # form ho erro, la redirect
            self.assertFalse(User.objects.filter(email__iexact='tulahau25@gmail.com').exists())
        self.assertEqual(len(mail.outbox), 1)
        # Mós la bele uza hodi kria konta staff (KontaForm)
        from account.forms import KontaForm
        form = KontaForm({'naran_kompletu': 'X', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'tulahau25@gmail.com', 'grupu': 'Staff',
                          'password': 'Rahasia-Kuat-123'})
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_tama_kliente_iha_telemovel_seluk_email_deit_no_sesaun_ida_la_afeta(self):
        from django.test import Client
        kliente = self._rejistu()
        self._konfirma(kliente)                      # telemóvel dahuluk: konta ativu ona
        n = len(mail.outbox)
        telemovel2 = Client()
        # Pájina rejistu iha tautan ba Tama; pájina Tama husu email de'it (la husu naran)
        self.assertContains(telemovel2.get(reverse('rejistu_kliente'), **KLIEN), reverse('tama_kliente'))
        r = telemovel2.get(reverse('tama_kliente'), **KLIEN)
        self.assertContains(r, 'name="email"')
        self.assertNotContains(r, 'naran_kompletu')
        self.assertContains(r, 'img/logo-limoride.jpg')
        # Email (huruf boot/espasu la sala) -> pájina kodigu; kodigu haruka ba email kliente
        r = telemovel2.post(reverse('tama_kliente'), {'email': ' KLI@x.com '}, **KLIEN)
        self.assertRedirects(r, reverse('konfirma_kodigu'), fetch_redirect_response=False)
        telemovel2.get(reverse('konfirma_kodigu'), **KLIEN)
        self.assertEqual(len(mail.outbox), n + 1)
        self.assertEqual(mail.outbox[-1].to, ['kli@x.com'])
        kodigu = tb_kodigu.objects.filter(user=kliente, uza_ona=False).first()
        r = telemovel2.post(reverse('konfirma_kodigu'), {'kodigu': kodigu.kodigu_klaru}, **KLIEN)
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(telemovel2.get(reverse('home'), **KLIEN).status_code, 200)
        # Telemóvel dahuluk nafatin tama (sesaun la bolu malu); la kria konta/notifikasaun foun
        self.assertEqual(self.client.get(reverse('home'), **KLIEN).status_code, 200)
        self.assertEqual(User.objects.filter(email='kli@x.com').count(), 1)
        self.assertEqual(kliente.notif_staff.count(), 1)

    def test_tama_email_la_hetan_staff_ka_sistema_la_haruka_kodigu(self):
        from django.test import Client
        for email in ('nunka@x.com', 'staff@x.com', 'tulahau25@gmail.com'):
            c = Client()
            r = c.post(reverse('tama_kliente'), {'email': email}, **KLIEN)
            self.assertRedirects(r, reverse('konfirma_kodigu'), fetch_redirect_response=False)
            self.assertEqual(c.get(reverse('konfirma_kodigu'), **KLIEN).status_code, 200)   # pájina hanesan
            c.post(reverse('konfirma_kodigu'), {'kodigu': '123456'}, **KLIEN)
            self.assertNotIn('_auth_user_id', c.session)
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(User.objects.filter(email='nunka@x.com').exists())   # la kria konta foun

    def test_tama_limite_10_kada_ip(self):
        for i in range(10):
            self.assertEqual(self.client.post(reverse('tama_kliente'), {'email': f'a{i}@x.com'}, **KLIEN).status_code, 302)
        self.assertEqual(self.client.post(reverse('tama_kliente'), {'email': 'b@x.com'}, **KLIEN).status_code, 429)

    def test_logo_la_boot_maske_css_antigu_no_aset_iha_versi(self):
        import re
        from Main.context_processors import versi_aset
        r = self.client.get(reverse('rejistu_kliente'), **KLIEN)
        html = r.content.decode()
        # Tamanu logo fixa iha HTML (la depende ba CSS: CSS antigu/cache la halo logo boot liu)
        self.assertIn('class="logo-kaixa" style="width:170px;max-width:50%', html)
        self.assertRegex(html, r'class="logo-header"[^>]*width="46" height="46"')
        # CSS/JS iha nomor versi (hash isi file): browser telemóvel/PWA la uza CSS antigu
        self.assertRegex(html, r'css/tulahau\.css\?v=[0-9a-f]{8}"')
        self.assertRegex(html, r'js/mapa\.js\?v=[0-9a-f]{8}"')
        self.assertRegex(versi_aset(), r'^[0-9a-f]{8}$')
        self.assertIn(f'?v={versi_aset()}', html)

    def test_logo_tulahau_iha_header_pajina_entrada_no_manifest_kór_logo(self):
        from pathlib import Path
        from django.conf import settings
        # Header (emblem) no pájina rejistu (logo bo'ot) uza logo; fundu metan hanesan logo
        r = self.client.get(reverse('rejistu_kliente'), **KLIEN)
        self.assertContains(r, 'img/logo-limoride.jpg')                   # logo pájina entrada = imajen LIMORIDE (header no logo)
        self.assertNotContains(r, 'logo-emblem.png')
        self.assertContains(r, 'content="#1c1c5e"')                       # theme-color = navy logo (header)
        # PWA hamoos ona (aplikasaun telemovel = Flutter): la iha manifest / service worker
        self.assertNotContains(r, 'rel="manifest"')
        self.assertEqual(self.client.get('/manifest.webmanifest', **KLIEN).status_code, 404)
        self.assertEqual(self.client.get('/sw.js', **KLIEN).status_code, 404)
        self.assertContains(r, 'getRegistrations')      # service worker tuan iha telemovel hamoos
        # File asetu ekziste no CSS uza kór logo
        for arkivu in ('img/logo-limoride.jpg', 'ikon/ikon-192.png', 'ikon/ikon-512.png',
                       'ikon/ikon-maskable-512.png'):
            self.assertTrue((Path(settings.BASE_DIR) / 'static' / arkivu).exists(), arkivu)
        css = (Path(settings.BASE_DIR) / 'static' / 'css' / 'tulahau.css').read_text(encoding='utf-8')
        for kor in ('#1c1c5e', '#121240', '#2b2b8a'):
            self.assertIn(kor, css)

    def test_pajina_instala_pwa_la_iha_ona(self):
        self.assertEqual(self.client.get('/instala/', **KLIEN).status_code, 404)

    def test_depois_konfirma_la_husu_kodigu_fali_no_sesaun_naruk(self):
        kliente = self._rejistu()
        kodigu = tb_kodigu.objects.get(user=kliente)
        r = self.client.post(reverse('konfirma_kodigu'), {'kodigu': kodigu.kodigu_klaru}, **KLIEN)
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertGreater(self.client.session.get_expiry_age(), 300 * 24 * 3600)
        n = len(mail.outbox)
        # Loke aplikasaun fali: tama direta, la husu kodigu
        self.assertEqual(self.client.get(reverse('home'), **KLIEN).status_code, 200)
        self.assertRedirects(self.client.get(reverse('konfirma_kodigu'), **KLIEN), reverse('home'),
                             fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), n)

    def _konfirma(self, kliente):
        kodigu = tb_kodigu.objects.filter(user=kliente, uza_ona=False).first()
        return self.client.post(reverse('konfirma_kodigu'), {'kodigu': kodigu.kodigu_klaru}, **KLIEN)

    def test_email_la_hanesan_la_haruka_kodigu(self):
        self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Ricardo', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'kli@x.com'}, **KLIEN)
        n = len(mail.outbox)
        sesaun = self.client.session
        del sesaun['email_konfirmadu']                              # hanesan perangkat antigu: email seidauk verifika
        sesaun.save()
        r = self.client.post(reverse('konfirma_kodigu'), {'email': 'lain@x.com'}, **KLIEN)
        self.assertEqual(r.status_code, 200)                       # la redirect: seidauk verifika
        self.assertEqual(len(mail.outbox), n)                      # kodigu la haruka
        self.assertEqual(tb_kodigu.objects.count(), 0)
        self.assertNotIn('email_konfirmadu', self.client.session)

    def test_depois_konfirma_loke_fali_la_husu_kodigu(self):
        kliente = self._rejistu()
        self._konfirma(kliente)
        n = len(mail.outbox)
        # Liu tiha oras balu: sei tama, la haruka kodigu fali
        User.objects.filter(pk=kliente.pk).update(last_login=timezone.now() - timedelta(hours=1))
        self.assertEqual(self.client.get(reverse('home'), **KLIEN).status_code, 200)
        self.assertIn('_auth_user_id', self.client.session)
        self.assertEqual(len(mail.outbox), n)

    def test_sesaun_lakon_perangkat_konfirma_tama_direta(self):
        kliente = self._rejistu()
        self._konfirma(kliente)
        n = len(mail.outbox)
        del self.client.cookies['sessionid']
        r = self.client.get(reverse('home'), **KLIEN)
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('home'), **KLIEN).status_code, 200)
        self.assertEqual(len(mail.outbox), n)
        # Kliente blokeadu la bele tama liu husi kookie perangkat
        del self.client.cookies['sessionid']
        User.objects.filter(pk=kliente.pk).update(is_active=False)
        self.assertRedirects(self.client.get(reverse('home'), **KLIEN), reverse('rejistu_kliente'),
                             fetch_redirect_response=False)

    def test_perangkat_hatene_kliente_logout_la_ba_formularia_rejistu(self):
        kliente = self._rejistu()
        self.assertRedirects(self._konfirma(kliente), reverse('home'), fetch_redirect_response=False)
        self.assertIn('tl_perangkat', self.client.cookies)
        # Logout: ba home -> pájina kodigu (la ba formuláriu naran + email)
        r = self.client.get(reverse('logout'), **KLIEN)
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse('home'), **KLIEN), reverse('konfirma_kodigu'),
                             fetch_redirect_response=False)
        # Loke /rejistu/ mós ba pájina kodigu; ?foun=1 = hakarak email seluk
        self.assertRedirects(self.client.get(reverse('rejistu_kliente'), **KLIEN), reverse('konfirma_kodigu'),
                             fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('rejistu_kliente') + '?foun=1', **KLIEN).status_code, 200)
        # Perangkat foun (kookie la iha): husu naran + email
        self.client.cookies.clear()
        self.assertRedirects(self.client.get(reverse('home'), **KLIEN), reverse('rejistu_kliente'),
                             fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('rejistu_kliente'), **KLIEN).status_code, 200)

    def test_kookie_perangkat_falsu_la_vale(self):
        self.client.cookies['tl_perangkat'] = 'xyz:palsu'
        self.assertRedirects(self.client.get(reverse('home'), **KLIEN), reverse('rejistu_kliente'),
                             fetch_redirect_response=False)
    def test_kodigu_validu_10_minutu_no_haruka_email(self):
        kliente = self._rejistu()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(tb_kodigu.objects.filter(user=kliente).count(), 1)
        sei = tb_kodigu.segundu_sei(kliente)
        self.assertTrue(590 < sei <= 600, sei)                 # 10 minutu (email bele tama iha Spam / tarde)
        # Email: rodapé esplika tanba sa simu (ajuda filtru spam) + avizu Spam iha pájina kodigu
        self.assertIn('LIMORIDE', mail.outbox[0].body)
        self.assertIn('Timor-Leste', mail.outbox[0].alternatives[0][0])
        self.assertContains(self.client.get(reverse('konfirma_kodigu'), **KLIEN), 'Spam')

    def test_kodigu_hotu_haruka_foun_automatiku(self):
        kliente = self._rejistu()
        tb_kodigu.objects.filter(user=kliente).update(data_hotu=timezone.now() - timedelta(seconds=1))
        self.assertEqual(tb_kodigu.segundu_sei(kliente), 0)
        self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        self.assertEqual(len(mail.outbox), 2)  # kodigu foun automátiku ba email
        self.assertGreater(tb_kodigu.segundu_sei(kliente), 0)
        # Pájina karga fali la haruka tan (kodigu foun sei validu)
        self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        self.assertEqual(len(mail.outbox), 2)

    def test_kodigu_hotu_post_la_tama(self):
        kliente = self._rejistu()
        kodigu_antigu = tb_kodigu.objects.get(user=kliente)
        tb_kodigu.objects.filter(pk=kodigu_antigu.pk).update(data_hotu=timezone.now() - timedelta(seconds=1))
        r = self.client.post(reverse('konfirma_kodigu'), {'kodigu': kodigu_antigu.kodigu_klaru}, **KLIEN)
        self.assertEqual(r.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(len(mail.outbox), 2)

    def test_staff_haree_detalle_no_haruka_kodigu(self):
        kliente = self._rejistu()
        self.client.logout()
        self.client.force_login(self.staff)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        r = self.client.get(reverse('kliente_detail', args=[kliente.pk]), **PAINEL)
        self.assertContains(r, 'kli@x.com')
        self.assertContains(r, tb_kodigu.objects.get(user=kliente).kodigu_klaru)
        r = self.client.post(reverse('kliente_haruka_kodigu', args=[kliente.pk]), **PAINEL)
        self.assertRedirects(r, reverse('kliente_detail', args=[kliente.pk]), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[-1].to, ['kli@x.com'])

    def test_kliente_haruka_kodigu_fali_masuk_notifikasaun_staff(self):
        kliente = self._rejistu()
        # Kodigu antigu hotu no espera hotu: kliente bele haruka fali
        tb_kodigu.objects.filter(user=kliente).update(
            data_kria=timezone.now() - timedelta(hours=1), data_hotu=timezone.now() - timedelta(seconds=1))
        self.client.post(reverse('haruka_kodigu_fali'), **KLIEN)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(kliente.notif_staff.filter(jenis='kodigu').count(), 1)
        # Staff haree iha notifikasaun (lista JSON)
        self.client.logout()
        self.client.force_login(self.staff)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        j = self.client.get(reverse('notifikasaun_staff_json'), **PAINEL).json()
        self.assertIn('kodigu', [n['jenis'] for n in j['lista']])

    def test_notifikasaun_staff_masuk_bainhira_kliente_rejistu(self):
        kliente = self._rejistu()
        self.client.logout()
        self.client.force_login(self.staff)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        j = self.client.get(reverse('notifikasaun_staff_json'), **PAINEL).json()
        self.assertEqual(j['n'], 1)
        self.assertEqual((j['lista'][0]['naran'], j['lista'][0]['email']), ('Ricardo', 'kli@x.com'))
        # Header painel iha sino notifikasaun
        self.assertContains(self.client.get(reverse('lista_kliente'), **PAINEL), 'id="notif-staff"')
        # Daftar fali ho email hanesan la halo notifikasaun foun
        self.client.logout()
        self._rejistu()
        self.assertEqual(kliente.notif_staff.count(), 1)
        # Marka lee ona
        self.client.force_login(self.staff)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        self.client.post(reverse('notifikasaun_staff_lee'), **PAINEL)
        self.assertEqual(self.client.get(reverse('notifikasaun_staff_json'), **PAINEL).json()['n'], 0)

    def test_email_staff_la_bocor_no_la_bele_tama_liu_kodigu(self):
        r = self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'Hacker', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'staff@x.com'}, **KLIEN)
        self.assertRedirects(r, reverse('konfirma_kodigu'), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 0)                       # la haruka kodigu ba staff
        self.assertEqual(tb_kodigu.objects.count(), 0)
        self.assertNotIn('konfirma_user', self.client.session)      # konta staff la hatama ba sesaun
        r = self.client.get(reverse('konfirma_kodigu'), **KLIEN)
        self.assertContains(r, 'staff@x.com')                       # pájina hanesan ho kliente loos
        self.client.post(reverse('konfirma_kodigu'), {'kodigu': '123456'}, **KLIEN)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(len(mail.outbox), 0)

    def test_rejistu_limite_10_kada_ip(self):
        for i in range(10):
            r = self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'A', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': f'a{i}@x.com'}, **KLIEN)
            self.assertEqual(r.status_code, 302)
            self.client.session.flush()
        r = self.client.post(reverse('rejistu_kliente'), {'naran_kompletu': 'A', 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000000', 'email': 'b@x.com'}, **KLIEN)
        self.assertEqual(r.status_code, 429)
        self.assertFalse(User.objects.filter(email='b@x.com').exists())

    def test_admin_superadmin_uza_logo_no_kór_timoride(self):
        r = self.client.get('/admin/login/', **PAINEL)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'img/logo-limoride.jpg')
        self.assertContains(r, 'css/admin-timoride.css')
        self.assertContains(r, 'LIMORIDE Superadmin')

    def test_painel_no_kliente_uza_tema_timoride(self):
        r = self.client.get(reverse('login'), **PAINEL)
        self.assertContains(r, 'LIMORIDE Painel')
        r = self.client.get(reverse('rejistu_kliente'), **KLIEN)
        self.assertContains(r, 'LIMORIDE')
        self.assertNotContains(r, 'TIMORIDE')
        self.assertContains(r, 'css/tulahau.css')

    def test_login_django_admin_ho_limite(self):
        for i in range(5):
            r = self.client.post('/admin/login/', {'username': 'staff@x.com', 'password': 'sala'}, **PAINEL)
            self.assertEqual(r.status_code, 200)
        r = self.client.post('/admin/login/', {'username': 'staff@x.com', 'password': 'Rahasia-Kuat-123'}, **PAINEL)
        self.assertEqual(r.status_code, 429)

    def test_staff_notifikasaun_kliente_foun(self):
        self._rejistu()
        self.client.logout()
        self.client.force_login(self.staff)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        r = self.client.get(reverse('lista_kliente'), **PAINEL)
        self.assertEqual(r.context['kliente_foun'], 1)


@override_settings(ZONA_FIXU='jalur', LOGIN_KONFIRMA_EMAIL=False)
class JalurDomainIdaTest(TestCase):
    """Domain ida de'it: kliente iha '/', painel (login staff/driver) iha '/painel/'."""

    def setUp(self):
        cache.clear()
        for naran in ('Staff', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.staff = User.objects.create_user('staff@x.com', email='staff@x.com', password='Rahasia-Kuat-123')
        self.staff.groups.add(Group.objects.get(name='Staff'))

    def test_kliente_la_haree_painel_iha_root(self):
        self.assertEqual(self.client.get('/login/').status_code, 404)
        self.assertEqual(self.client.get('/mapa-admin/').status_code, 404)
        self.assertEqual(self.client.get('/rejistu/').status_code, 200)

    def test_painel_iha_jalur_no_la_iha_rejistu_kliente(self):
        self.assertEqual(self.client.get('/painel/login/').status_code, 200)
        self.assertEqual(self.client.get('/painel/rejistu/').status_code, 404)

    def test_login_staff_iha_painel_ho_prefix(self):
        r = self.client.post('/painel/login/', {'username': 'staff@x.com', 'password': 'Rahasia-Kuat-123'})
        self.assertRedirects(r, '/painel/', fetch_redirect_response=False)
        r = self.client.get('/painel/')
        self.assertRedirects(r, '/painel/mapa-admin/', fetch_redirect_response=False)
        self.assertEqual(self.client.get('/painel/mapa-admin/').status_code, 200)
        # Sesaun painel la tama zona kliente ('/'): kookie naran 'painel_sessionid'
        self.assertIn('painel_sessionid', self.client.cookies)
        self.assertNotIn('sessionid', self.client.cookies)

    @override_settings(LOGIN_KONFIRMA_EMAIL=True)
    def test_konfirmasaun_browser_foun_ho_prefix(self):
        from .models import tb_aparellu
        r = self.client.post('/painel/login/', {'username': 'staff@x.com', 'password': 'Rahasia-Kuat-123'})
        self.assertRedirects(r, '/painel/login/hein/', fetch_redirect_response=False)
        self.assertEqual(self.client.get('/painel/login/hein/').status_code, 200)
        token = tb_aparellu.objects.get().token
        self.assertIn(f'/painel/login/konfirma/{token}/', mail.outbox[0].body)     # link iha email ho prefix
        Client().post(f'/painel/login/konfirma/{token}/', {'aksaun': 'aprova'})
        d = self.client.get('/painel/login/hein/status/').json()
        self.assertEqual((d['status'], d['next']), ('aprova', '/painel/'))
        self.assertEqual(self.client.get('/painel/mapa-admin/').status_code, 200)

    def test_pwa_la_iha_ona_iha_painel_no_kliente(self):
        for url in ('/painel/manifest.webmanifest', '/manifest.webmanifest', '/painel/sw.js', '/sw.js'):
            self.assertEqual(self.client.get(url).status_code, 404, url)










class KliantePhoneTest(TestCase):
    def test_telefone_gurda_ho_kodigu_nasaun(self):
        r = self.client.post(reverse('rejistu_kliente'), {
            'naran_kompletu': 'Ana', 'nasaun': 'Indonesia', 'numeru_telefone': '812 3456 789',
            'email': 'ana@x.com'}, **KLIEN)
        self.assertEqual(r.status_code, 302)
        perfil = User.objects.get(email='ana@x.com').kliente_perfil
        self.assertEqual((perfil.nasaun, perfil.kodigu_nasaun, perfil.numeru_telefone),
                         ('Indonesia', '+62', '8123456789'))

    def test_telefone_la_validu_la_rejista(self):
        r = self.client.post(reverse('rejistu_kliente'), {
            'naran_kompletu': 'Ana', 'nasaun': 'Timor-Leste', 'numeru_telefone': 'abc',
            'email': 'ana2@x.com'}, **KLIEN)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(email='ana2@x.com').exists())


class KlienteTelefoneAdminTest(TestCase):
    def setUp(self):
        from django.contrib.auth.models import Group
        from account.models import tb_kliente
        for naran in ('Kliente', 'Admin'):
            Group.objects.get_or_create(name=naran)
        self.admin = User.objects.create_user('adm-tel', password='x-Adm-12345', email='adm-tel@x.com')
        self.admin.groups.add(Group.objects.get(name='Admin'))
        self.kliente = User.objects.create_user('kli-tel@x.com', email='kli-tel@x.com', first_name='Ana')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))
        tb_kliente.objects.create(user=self.kliente, nasaun='Indonesia', kodigu_nasaun='+62', numeru_telefone='8123456789')

    def test_lista_no_detail_hatudu_telefone(self):
        self.client.force_login(self.admin)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value
        lista = self.client.get(reverse('lista_kliente'), **PAINEL)
        self.assertContains(lista, '+628123456789')
        detail = self.client.get(reverse('kliente_detail', args=[self.kliente.pk]), **PAINEL)
        self.assertContains(detail, '+628123456789')


@override_settings(LOGIN_KONFIRMA_EMAIL=False)
class SesaunPainelTest(TestCase):
    def _login(self, grupu):
        user = User.objects.create_user(f'{grupu}@x.com', email=f'{grupu}@x.com', password='x-Pass-12345')
        user.groups.add(Group.objects.get_or_create(name=grupu)[0])
        self.client.post(reverse('login'), {'username': user.email, 'password': 'x-Pass-12345'},
                         **PAINEL)
        kookie = self.client.cookies.get('painel_sessionid') or self.client.cookies['sessionid']
        return int(kookie['max-age'])

    def test_driver_login_rai_naruk(self):
        self.assertGreater(self._login('Driver'), 300 * 24 * 3600)

    def test_staff_sesaun_kurtu(self):
        self.assertEqual(self._login('Staff'), 2 * 60 * 60)


@override_settings(ZONA_PISAH=False)
class NadaTest(TestCase):
    """Kliente no driver hili nada notifikasaun: rai automatiku (fetch), Layout uza nada ne'e iha login tuir mai."""

    def setUp(self):
        for naran in ('Kliente', 'Driver', 'Staff'):
            Group.objects.get_or_create(name=naran)
        self.kliente = User.objects.create_user('k@x.com', email='k@x.com', password='Rahasia-Kuat-123')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))
        self.driver = User.objects.create_user('d@x.com', email='d@x.com', password='Rahasia-Kuat-123')
        self.driver.groups.add(Group.objects.get(name='Driver'))
        self.staff = User.objects.create_user('s@x.com', email='s@x.com', password='Rahasia-Kuat-123')
        self.staff.groups.add(Group.objects.get(name='Staff'))

    def test_hili_nada_rai_automatiku_no_uza_iha_layout(self):
        from account.models import tb_nada
        for user in (self.kliente, self.driver):
            self.client.force_login(user)
            r = self.client.get(reverse('nada_konfigurasaun'))
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, 'name="nada_pedidu" value="klasiku" checked')
            self.assertContains(r, 'data-nada-pedidu="klasiku" data-nada-chat="sinu"')
            # Hili nada (JS fetch): rai kedas, la iha butaun ativa
            r = self.client.post(reverse('nada_konfigurasaun'), {'nada_pedidu': 'marimba', 'nada_chat': 'dijital'},
                                 HTTP_X_REQUESTED_WITH='fetch')
            self.assertEqual(r.json()['ok'], True)
            self.assertEqual((user.nada.nada_pedidu, tb_nada.objects.get(user=user).nada_chat), ('marimba', 'dijital'))
            # Login fali / pajina seluk: nada hili ona uza automatiku
            self.client.logout()
            self.client.force_login(user)
            self.assertContains(self.client.get(reverse('nada_konfigurasaun')),
                                'data-nada-pedidu="marimba" data-nada-chat="dijital"')
        # Nada la validu: la rai
        r = self.client.post(reverse('nada_konfigurasaun'), {'nada_pedidu': 'xxx', 'nada_chat': 'sinu'},
                             HTTP_X_REQUESTED_WITH='fetch')
        self.assertEqual(r.status_code, 400)

    def test_staff_la_iha_menu_nada(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('nada_konfigurasaun')).status_code, 403)


@override_settings(ZONA_PISAH=False, LOGIN_KONFIRMA_EMAIL=True)
class AparelluTest(TestCase):
    """Login painel iha browser foun: email ba na'in konta; tama de'it depois na'in konfirma."""
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        Group.objects.get_or_create(name='Admin')
        self.admin = User.objects.create_user('adm-ap', email='adm-ap@example.com', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))

    def _login(self, client):
        return client.post(reverse('login'), {'username': 'adm-ap@example.com', 'password': 'x-Adm-12345'})

    def test_browser_foun_presiza_konfirma_email(self):
        from django.core import mail
        from .models import tb_aparellu
        r = self._login(self.client)
        self.assertRedirects(r, reverse('login_hein'), fetch_redirect_response=False)
        self.assertNotIn('_auth_user_id', self.client.session)          # seidauk tama
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['adm-ap@example.com'])
        aparellu = tb_aparellu.objects.get()
        self.assertIn(aparellu.token, mail.outbox[0].body)
        self.assertEqual(self.client.get(reverse('login_hein_json')).json()['status'], 'hein')
        self.assertContains(self.client.get(reverse('login_hein')), 'ad****@example.com')
        # Link iha email: GET la aprova (programa email bele loke link automátiku)
        na_in = Client()
        na_in.get(reverse('login_konfirma', args=[aparellu.token]))
        aparellu.refresh_from_db()
        self.assertEqual(aparellu.status, 'hein')
        na_in.post(reverse('login_konfirma', args=[aparellu.token]), {'aksaun': 'aprova'})
        aparellu.refresh_from_db()
        self.assertEqual(aparellu.status, 'aprova')
        # Browser ne'ebé hein: tama kedas
        d = self.client.get(reverse('login_hein_json')).json()
        self.assertEqual(d['status'], 'aprova')
        self.assertEqual(int(self.client.session['_auth_user_id']), self.admin.pk)
        # Logout no login fali iha browser hanesan: la husu email tan (client.logout() hamoos kookie hotu)
        self.client.get(reverse('logout'))
        r = self._login(self.client)
        self.assertNotEqual(r.url, reverse('login_hein'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('_auth_user_id', self.client.session)

    def test_na_in_rejeita_login_bloku(self):
        from .models import tb_aparellu
        self._login(self.client)
        aparellu = tb_aparellu.objects.get()
        Client().post(reverse('login_konfirma', args=[aparellu.token]), {'aksaun': 'rejeita'})
        self.assertEqual(self.client.get(reverse('login_hein_json')).json()['status'], 'rejeita')
        self.assertNotIn('_auth_user_id', self.client.session)
        from .models import tb_log
        self.assertTrue(tb_log.objects.filter(aksaun='login_rejeita').exists())

    def test_liu_tempu_la_bele_aprova(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import tb_aparellu
        self._login(self.client)
        aparellu = tb_aparellu.objects.get()
        tb_aparellu.objects.filter(pk=aparellu.pk).update(data=timezone.now() - timedelta(minutes=11))
        Client().post(reverse('login_konfirma', args=[aparellu.token]), {'aksaun': 'aprova'})
        aparellu.refresh_from_db()
        self.assertEqual(aparellu.status, 'hein')
        self.assertEqual(self.client.get(reverse('login_hein_json')).json()['status'], 'liu_tempu')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_kookie_browser_ida_la_valia_ba_konta_seluk(self):
        from .models import tb_aparellu
        seluk = User.objects.create_user('adm-2', email='adm-2@example.com', password='x-Adm-12345')
        seluk.groups.add(Group.objects.get(name='Admin'))
        self._login(self.client)
        Client().post(reverse('login_konfirma', args=[tb_aparellu.objects.get().token]), {'aksaun': 'aprova'})
        self.client.get(reverse('login_hein_json'))
        self.client.get(reverse('logout'))
        r = self.client.post(reverse('login'), {'username': 'adm-2@example.com', 'password': 'x-Adm-12345'})
        self.assertRedirects(r, reverse('login_hein'), fetch_redirect_response=False)
