"""Tes API (DRF) ba aplikasaun Flutter: autentikasaun, mapa, bokin, alur driver, chat, kansela, permisaun."""
from decimal import Decimal
from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from account.models import tb_device, tb_kodigu
from Ojek.depozitu import aumenta_depozitu
from Ojek.models import tb_driver, tb_mensajem, tb_pedidu

API = '/api/v1/'


@override_settings(KODIGU_HATUDU_PAINEL=True)
class ApiTest(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()       # limite pedidu (throttle) la tuir tes seluk
        for naran in ('Superadmin', 'Admin', 'Staff', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.api = APIClient()

    # ---------- helper ----------
    def _driver(self, username='budi', lat=-8.551, lng=125.571, jenis='ojek', troka_password=False, online=True):
        user = User.objects.create_user(username, email=f'{username}@example.com', password='Rahasia-Kuat-123')
        user.groups.add(Group.objects.get(name='Driver'))
        return tb_driver.objects.create(
            troka_password=troka_password, user=user, naran_kompletu=username.title(), data_moris='1990-01-01',
            hela_fatin='Dili', email=f'{username}@example.com', numeru_telefone='77123456', merek_motor='Honda',
            naran_motor='Beat', plat_motor=f'DILI {username[:3].upper()}', tipu_sim='A1', numeru_sim=f'S-{username}',
            foto_driver='driver/foto/x.png', status='aktivu', latitude=lat, longitude=lng, kor='#e6194b',
            jenis_kendaraan=jenis, lokasaun_data=timezone.now() if online else None)

    def _token_kliente(self, email='ana@example.com'):
        r = self.api.post(API + 'auth/kliente/rejistu/', {
            'naran_kompletu': 'Ana Maria', 'email': email, 'nasaun': 'Timor-Leste', 'numeru_telefone': '77000001'},
            format='json')
        self.assertEqual(r.status_code, 200, r.content)
        user = User.objects.get(email=email)
        kodigu = tb_kodigu.objects.filter(user=user, uza_ona=False).first().kodigu_klaru
        r = self.api.post(API + 'auth/kliente/konfirma/', {'email': email, 'kodigu': kodigu}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()['token'], user

    def _client(self, token):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Token {token}', HTTP_X_LIAN='tet')
        return c

    def _token_driver(self, driver):
        r = self.api.post(API + 'auth/driver/login/', {'email': driver.email, 'password': 'Rahasia-Kuat-123'},
                          format='json')
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()['token']

    def _bokin(self, kc, **extra):
        dadus = {'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.56, 'destinu_lng': 125.58,
                 'destinu_deskrisaun': 'Pasar Comoro', 'tipu_viajen': 'ba_deit', 'jenis': 'ojek'}
        dadus.update(extra)
        return kc.post(API + 'kliente/bokin/', dadus, format='json')

    def test_patokan_no_buka_fatin_limoride(self):
        from Ojek.models import tb_fatin
        tb_fatin.objects.create(naran='Merkadu Test', patokan='Portaun boot', latitude=-8.556, longitude=125.579)
        driver = self._driver()
        kc = self._client(self._token_kliente()[0])
        self.assertEqual(kc.get(API + 'kliente/fatin/', {'q': 'merkadu'}).json()['fatin'],
                         [{'naran': 'Merkadu Test', 'detalle': 'Portaun boot', 'lat': -8.556, 'lng': 125.579}])
        self.assertEqual(self.api.get(API + 'kliente/fatin/', {'q': 'merkadu'}).status_code, 401)
        r = self._bokin(kc, patokan='Kios azul')
        self.assertEqual((r.status_code, r.json()['patokan']), (201, 'Kios azul'))
        kd = self._client(self._token_driver(driver))
        self.assertIn('Kios azul', kd.get(API + 'driver/pedidu/').content.decode())

    # ---------- autentikasaun ----------
    def test_email_falha_kodigu_iha_painel_app_ba_ekran_kodigu(self):
        # Email la sai: KODIGU_HATUDU_PAINEL=1 -> 200 + email_falha (kliente husu kodigu ba Admin); lae -> 503
        dadus = {'naran_kompletu': 'Ana Maria', 'email': 'ana@example.com', 'nasaun': 'Timor-Leste',
                 'numeru_telefone': '77000001'}
        with mock.patch('account.views.send_mail', side_effect=OSError('SMTP')), \
                self.assertLogs('account.views', 'ERROR'), override_settings(KODIGU_HATUDU_PAINEL=True):
            r = self.api.post(API + 'auth/kliente/rejistu/', dadus, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['email_falha'])
        self.assertIn('mensajem', r.json())
        user = User.objects.get(email='ana@example.com')
        kodigu = tb_kodigu.objects.filter(user=user, uza_ona=False).first().kodigu_klaru   # Admin haree iha painel
        r = self.api.post(API + 'auth/kliente/konfirma/', {'email': 'ana@example.com', 'kodigu': kodigu}, format='json')
        self.assertIn('token', r.json())
        tb_kodigu.objects.all().delete()
        with mock.patch('account.views.send_mail', side_effect=OSError('SMTP')), \
                self.assertLogs('account.views', 'ERROR'), override_settings(KODIGU_HATUDU_PAINEL=False):
            r = self.api.post(API + 'auth/kliente/tama/', {'email': 'ana@example.com'}, format='json')
        self.assertEqual(r.status_code, 503)

    def test_rejistu_email_temporariu_la_simu(self):
        from account.email_temporariu import email_temporariu
        for e in ('x@mailinator.com', 'a@b.yopmail.com', 'z@temp-mail.org', 'q@my-tempmail-box.net', 'k@10minutemail.com'):
            self.assertTrue(email_temporariu(e), e)
        for e in ('ana@gmail.com', 'b@yahoo.com', 'c@outlook.com', 'd@gov.tl'):
            self.assertFalse(email_temporariu(e), e)
        r = self.api.post(API + 'auth/kliente/rejistu/', {
            'naran_kompletu': 'Temp Mail', 'email': 'teste@yopmail.com', 'nasaun': 'Timor-Leste',
            'numeru_telefone': '77000099'}, format='json', HTTP_X_LIAN='id')
        self.assertEqual(r.status_code, 400)
        self.assertIn('sementara', r.json()['erro'])
        self.assertFalse(User.objects.filter(email='teste@yopmail.com').exists())
        self.assertEqual(len(mail.outbox), 0)                         # la haruka OTP

    def test_kliente_rejistu_kodigu_email_no_token(self):
        token, user = self._token_kliente()
        self.assertEqual(len(mail.outbox), 1)                         # kodigu haruka ba email
        self.assertTrue(user.groups.filter(name='Kliente').exists())
        self.assertEqual(user.kliente_perfil.numeru_telefone, '77000001')
        r = self._client(token).get(API + 'ime/')
        self.assertEqual((r.json()['rola'], r.json()['naran'], r.json()['telefone']), ('kliente', 'Ana Maria', '+67077000001'))
        # Kodigu sala la fó token
        r = self.api.post(API + 'auth/kliente/tama/', {'email': 'ana@example.com'}, format='json')
        self.assertEqual(r.status_code, 200)
        r = self.api.post(API + 'auth/kliente/konfirma/', {'email': 'ana@example.com', 'kodigu': '000000'}, format='json')
        self.assertEqual((r.status_code, r.json()['kodigu']), (400, 'kodigu_sala'))
        self.assertIn('erro', r.json())
        # Email konta driver: resposta hanesan maibé kodigu la haruka (ema la hatene email ne'e iha)
        driver = self._driver()
        n = len(mail.outbox)
        r = self.api.post(API + 'auth/kliente/tama/', {'email': driver.email}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), n)
        self.assertFalse(tb_kodigu.objects.filter(user=driver.user).exists())

    def test_kodigu_hotu_aplikasaun_haruka_foun_automatiku(self):
        """Kodigu hotu: aplikasaun haruka kodigu foun rasik (auto) -> email foun, staff la simu notifikasaun."""
        from datetime import timedelta
        from django.utils import timezone
        from account.models import tb_notifikasaun_staff
        token, user = self._token_kliente()
        tb_kodigu.objects.filter(user=user).update(data_kria=timezone.now() - timedelta(minutes=11),
                                                   data_hotu=timezone.now() - timedelta(minutes=1))
        n = len(mail.outbox)
        r = self.api.post(API + 'auth/kliente/haruka-fali/', {'email': user.email, 'auto': True}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertGreater(r.json()['validu'], 500)
        self.assertEqual(len(mail.outbox), n + 1)
        self.assertFalse(tb_notifikasaun_staff.objects.filter(jenis='kodigu', kliente=user).exists())
        # Kliente klik 'Haruka fali' rasik (depois segundu 60): staff simu notifikasaun hanesan uluk
        tb_kodigu.objects.filter(user=user).update(data_kria=timezone.now() - timedelta(minutes=2))
        self.api.post(API + 'auth/kliente/haruka-fali/', {'email': user.email}, format='json')
        self.assertTrue(tb_notifikasaun_staff.objects.filter(jenis='kodigu', kliente=user).exists())

    def test_driver_login_password_no_troka_password(self):
        driver = self._driver(troka_password=True)
        r = self.api.post(API + 'auth/driver/login/', {'email': driver.email, 'password': 'sala'}, format='json')
        self.assertEqual((r.status_code, r.json()['kodigu']), (400, 'login_sala'))
        token = self._token_driver(driver)
        dc = self._client(token)
        self.assertTrue(dc.get(API + 'ime/').json()['troka_password'])
        # Seidauk troka password: aksaun driver bloku
        r = dc.get(API + 'driver/pedidu/')
        self.assertEqual((r.status_code, r.json()['kodigu']), (403, 'troka_password'))
        r = dc.post(API + 'auth/troka-password/', {'password_tuan': 'Rahasia-Kuat-123',
                                                    'password_foun': 'Foun-Seguru-2026x'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(dc.get(API + 'driver/pedidu/').status_code, 200)
        # Kliente la bele login ho endpoint driver
        token_k, kliente = self._token_kliente()
        kliente.set_password('Kliente-Pw-12345')
        kliente.save()
        r = self.api.post(API + 'auth/driver/login/', {'email': kliente.email, 'password': 'Kliente-Pw-12345'},
                          format='json')
        self.assertEqual(r.status_code, 400)

    def test_la_iha_token_401_no_permisaun_rola(self):
        self.assertEqual(self.api.get(API + 'ime/').status_code, 401)
        token_k, _ = self._token_kliente()
        kc = self._client(token_k)
        r = kc.get(API + 'driver/pedidu/')
        self.assertEqual((r.status_code, r.json()['kodigu']), (403, 'la_driver'))
        driver = self._driver()
        dc = self._client(self._token_driver(driver))
        self.assertEqual(dc.post(API + 'kliente/bokin/', {}, format='json').status_code, 403)

    @override_settings(ZONA_PISAH=True, ZONA_FIXU='jalur')
    def test_api_la_depende_ba_zona_web(self):
        token, _ = self._token_kliente()
        self.assertEqual(self._client(token).get(API + 'ime/').status_code, 200)

    # ---------- alur tomak ----------
    def test_alur_bokin_otomatiku_simu_kaer_remata(self):
        besik = self._driver('besik', lat=-8.5505, lng=125.5705)
        self._driver('dook', lat=-8.70, lng=125.90)
        self._driver('offline', online=False)
        aumenta_depozitu(besik, Decimal('5.00'))
        token_k, kliente = self._token_kliente()
        kc = self._client(token_k)
        # Mapa: driver online de'it, besik liu uluk, ho bintang
        lista = kc.get(API + 'kliente/driver/?lat=-8.55&lng=125.57').json()['driver']
        self.assertEqual([d['naran'] for d in lista], ['Besik', 'Dook'])
        self.assertIn('bintang', lista[0])
        self.assertIn(f'/api/v1/foto/driver/{besik.pk}/?v=', lista[0]['foto'])
        # Estimasaun (tarifa hanesan bokin)
        est = kc.post(API + 'kliente/estimasaun/', {'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.56,
                                                    'destinu_lng': 125.58}, format='json').json()
        self.assertGreater(est['tarifa'], 0)
        # Bokin otomatiku (la hili driver): sistema hili driver besik liu
        r = self._bokin(kc)
        self.assertEqual(r.status_code, 201, r.content)
        p = r.json()
        self.assertEqual((p['driver']['naran'], p['status'], p['tarifa']), ('Besik', 'pendente', est['tarifa']))
        self.assertLessEqual(p['resta'], 120)
        self.assertEqual(self._bokin(kc).status_code, 409)                   # pedidu la'o hela: la bele dala rua
        # Driver: pedidu foun tama, simu, kaer, remata
        dc = self._client(self._token_driver(besik))
        j_notif = dc.get(API + 'driver/notifikasaun/?pajina=1').json()
        self.assertEqual((j_notif['pajina'], j_notif['total_pajina']), (1, 1))
        notif = j_notif['notifikasaun']
        self.assertTrue(notif[0]['foun'] and notif[0]['teks'].startswith('Pedidu foun husi'))
        j = dc.get(API + 'driver/pedidu/').json()
        self.assertEqual((len(j['pendente']), j['pendente'][0]['kliente']['naran']), (1, 'Ana Maria'))
        self.assertIsNotNone(j['pendente'][0]['ba_kliente_km'])
        pk = p['id']
        self.assertEqual(dc.post(API + f'driver/pedidu/{pk}/kaer/').status_code, 409)   # seidauk simu
        r = dc.post(API + f'driver/pedidu/{pk}/simu/')
        self.assertEqual(r.json()['status'], 'simu')
        # Kliente haree driver mai (pozisaun live + telefone) no bele chat
        d = kc.get(API + f'pedidu/{pk}/').json()
        self.assertEqual((d['status'], d['driver']['telefone'], d['chat']), ('simu', '77123456', True))
        self.assertIsNotNone(d['driver']['lat'])
        # GPS besik fatin foti: to_o (driver to'o ona, prontu antar)
        dc.post(API + 'driver/lokasaun/', {'lat': -8.5501, 'lng': 125.5701}, format='json')
        self.assertTrue(kc.get(API + f'pedidu/{pk}/').json()['to_o'])
        self.assertEqual(dc.post(API + f'driver/pedidu/{pk}/kaer/').json()['status'], 'kaer')
        self.assertEqual(dc.post(API + f'driver/pedidu/{pk}/remata/').json()['status'], 'remata')
        dep = dc.get(API + 'driver/depozitu/').json()
        self.assertLess(dep['saldo'], 5.0)                                     # aplikasi kurangu ona
        self.assertEqual(dep['transasaun'][0]['tipu'], 'tarifa')
        self.assertEqual(kc.get(API + 'pedidu/').json()['pedidu'][0]['status'], 'remata')

    def test_driver_rejeita_no_liu_minutu_2_pasa_ba_driver_seluk(self):
        d1 = self._driver('d1', lat=-8.5505, lng=125.5705)
        d2 = self._driver('d2', lat=-8.552, lng=125.572)
        token_k, _ = self._token_kliente()
        kc = self._client(token_k)
        pk = self._bokin(kc, driver=d1.pk).json()['id']
        r = self._client(self._token_driver(d1)).post(API + f'driver/pedidu/{pk}/rejeita/')
        self.assertEqual(r.json()['pasa_ba'], 'D2')
        foun = kc.get(API + f'pedidu/{pk}/').json()['pedidu_foun']
        self.assertEqual(tb_pedidu.objects.get(pk=foun).driver, d2)
        # Driver 2 la simu iha minutu 2: kansela automatiku (la iha driver seluk -> rejeita)
        tb_pedidu.objects.filter(pk=foun).update(data_pedidu=timezone.now() - timedelta(seconds=125))
        self.assertEqual(kc.get(API + f'pedidu/{foun}/').json()['status'], 'rejeita')

    def test_tempu_simu_minutu_husi_admin(self):
        from Ojek.models import tb_tempu_simu
        konfig = tb_tempu_simu.atual()
        konfig.minutu = 5
        konfig.save()
        d1 = self._driver('d1', lat=-8.5505, lng=125.5705)
        kc = self._client(self._token_kliente()[0])
        pk = self._bokin(kc, driver=d1.pk).json()['id']
        # Minutu 3 liu ona, maibé Admin hatama minutu 5: seidauk kansela
        tb_pedidu.objects.filter(pk=pk).update(data_pedidu=timezone.now() - timedelta(minutes=3))
        d = kc.get(API + f'pedidu/{pk}/').json()
        self.assertEqual(d['status'], 'pendente')
        self.assertTrue(110 <= d['resta'] <= 120)
        # Liu minutu 5: kansela automatiku
        tb_pedidu.objects.filter(pk=pk).update(data_pedidu=timezone.now() - timedelta(minutes=5, seconds=5))
        self.assertEqual(kc.get(API + f'pedidu/{pk}/').json()['status'], 'rejeita')

    def test_kansela_chat_status_lokasaun_device(self):
        driver = self._driver()
        token_k, kliente = self._token_kliente()
        kc = self._client(token_k)
        dc = self._client(self._token_driver(driver))
        pk = self._bokin(kc, driver=driver.pk).json()['id']
        # Chat seidauk loke (driver seidauk simu)
        self.assertEqual(kc.post(API + f'pedidu/{pk}/chat/', {'teks': 'Halo'}, format='json').status_code, 403)
        dc.post(API + f'driver/pedidu/{pk}/simu/')
        r = kc.post(API + f'pedidu/{pk}/chat/', {'tipu': 'teks', 'teks': 'Hau hein iha oin loja'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        msg = dc.get(API + f'pedidu/{pk}/chat/').json()['mensajem']
        self.assertEqual((msg[0]['teks'], msg[0]['ita']), ('Hau hein iha oin loja', False))
        self.assertTrue(tb_mensajem.objects.get().lee_ona)                     # driver lee ona
        # Kansela: razaun tenke husi lista
        razaun = kc.get(API + 'razaun-kansela/').json()['razaun']
        self.assertTrue(razaun)
        self.assertEqual(kc.post(API + f'pedidu/{pk}/kansela/', {'razaun': 'xxx'}, format='json').status_code, 400)
        r = kc.post(API + f'pedidu/{pk}/kansela/', {'razaun': razaun[0]['xave'], 'deskrisaun': 'Muda planu'}, format='json')
        self.assertEqual(r.json()['status'], 'kansela')
        # Driver: GPS no status
        self.assertEqual(dc.post(API + 'driver/lokasaun/', {'lat': -8.5, 'lng': 125.6}, format='json').json(), {'ok': True})
        self.assertEqual(dc.post(API + 'driver/lokasaun/', {'lat': 99, 'lng': 1}, format='json').status_code, 400)
        r = dc.post(API + 'driver/status/', {'status': 'moras'}, format='json')
        self.assertEqual(r.status_code, 400)                                    # moras presiza deskrisaun
        r = dc.post(API + 'driver/status/', {'status': 'moras', 'deskrisaun_halangan': 'Isin manas'}, format='json')
        self.assertEqual(r.json()['status'], 'moras')
        # Token FCM: rejistu ba app tuir rola
        kc.post(API + 'device/', {'token': 'fcm-k', 'platforma': 'ios'}, format='json')
        dc.post(API + 'device/', {'token': 'fcm-d'}, format='json')
        self.assertEqual(tb_device.objects.get(token='fcm-k').app, 'kliente')
        self.assertEqual(tb_device.objects.get(token='fcm-d').app, 'driver')
        kc.post(API + 'auth/logout/', {'device': 'fcm-k'}, format='json')
        self.assertFalse(tb_device.objects.filter(token='fcm-k').exists())

    def test_driver_troka_foto_profile(self):
        import io
        import shutil
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (900, 900), 'red').save(buf, 'JPEG')
        arkivu = lambda b=None: {'foto_driver': SimpleUploadedFile('a.jpg', b or buf.getvalue(), 'image/jpeg')}
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media, True)
        with override_settings(MEDIA_ROOT=media):
            dc = self._client(self._token_driver(self._driver()))
            uluk = dc.get(API + 'ime/').json()['foto']
            r = dc.post(API + 'driver/foto/', arkivu(), format='multipart')
            self.assertEqual(r.status_code, 200, r.content)
            foun = dc.get(API + 'ime/').json()['foto']
            self.assertEqual(r.json()['foto'], foun)
            self.assertNotEqual(uluk, foun)                # URL muda: aplikasaun la hatudu foto tuan (cache)
            imajen = dc.get(foun)
            self.assertEqual(imajen.status_code, 200)
            imajen.close()
            self.assertEqual(dc.post(API + 'driver/foto/', arkivu(b'x'), format='multipart').status_code, 400)
            kc = self._client(self._token_kliente()[0])
            self.assertEqual(kc.post(API + 'driver/foto/', arkivu(), format='multipart').status_code, 403)

    def test_hamoos_mensajem_ba_hau_no_ba_hotu(self):
        driver = self._driver()
        kc, dc = self._client(self._token_kliente()[0]), self._client(self._token_driver(driver))
        pk = self._bokin(kc, driver=driver.pk).json()['id']
        dc.post(API + f'driver/pedidu/{pk}/simu/')
        url = API + f'pedidu/{pk}/chat/'
        a = kc.post(url, {'teks': 'Alamat sala'}, format='json').json()['id']
        b = kc.post(url, {'teks': 'Alamat loos'}, format='json').json()['id']

        def hamoos(c, m, modu):
            return c.post(API + f'chat/mensajem/{m}/hamoos/', {'modu': modu}, format='json').status_code
        self.assertEqual(hamoos(dc, a, 'hotu'), 400)            # mensajem ema seluk nian: la bele ba hotu
        self.assertEqual(hamoos(kc, a, 'xxx'), 400)
        self.assertEqual(hamoos(self._client(self._token_kliente('seluk@example.com')[0]), a, 'hau'), 403)
        self.assertEqual(hamoos(kc, a, 'hotu'), 200)
        self.assertEqual(dc.get(API + 'chat/foun/').json()['n'], 1)
        j = dc.get(url).json()
        self.assertEqual([(m['id'], m['hamoos']) for m in j['mensajem']], [(a, True), (b, False)])
        self.assertNotIn('Alamat sala', str(j))
        self.assertEqual(hamoos(dc, b, 'hau'), 200)             # driver de'it la haree tan
        j = dc.get(url, {'depois': b}).json()
        self.assertEqual((j['hamoos'], j['subar']), ([a], [b]))
        self.assertEqual([m['id'] for m in dc.get(url).json()['mensajem']], [a])
        self.assertEqual([m['id'] for m in kc.get(url).json()['mensajem']], [a, b])

    def test_depozitu_bloku_la_bele_simu_no_pedidu_ema_seluk_la_bele_haree(self):
        driver = self._driver()
        token_k, _ = self._token_kliente()
        kc = self._client(token_k)
        pk = self._bokin(kc, driver=driver.pk).json()['id']
        aumenta_depozitu(driver, Decimal('0'))                                  # saldo 0 = bloku
        r = self._client(self._token_driver(driver)).post(API + f'driver/pedidu/{pk}/simu/')
        self.assertEqual((r.status_code, r.json()['kodigu']), (403, 'bloku'))
        token_k2, _ = self._token_kliente('seluk@example.com')
        self.assertEqual(self._client(token_k2).get(API + f'pedidu/{pk}/').status_code, 403)

    def test_hanesan_web_driver_hotu_chat_nada_lian_multa_depozitu(self):
        # Driver hotu ho status (lista ojek / lista status / lenda), lista chat + badge, nada, lian, multa, total depozitu
        livre = self._driver('livre', lat=-8.5505, lng=125.5705)
        self._driver('offline', online=False)
        okupadu = self._driver('okupadu', lat=-8.552, lng=125.572)
        token_k, kliente = self._token_kliente()
        kc = self._client(token_k)
        pk = self._bokin(kc, driver=okupadu.pk).json()['id']
        lista = kc.get(API + 'kliente/driver/hotu/?lat=-8.55&lng=125.57').json()['driver']
        estadu = {d['naran']: (d['bele'], d['estadu'], d['status_pedidu'], d['lat'] is None) for d in lista}
        self.assertEqual(estadu['Livre'], (True, 'bebas', None, False))
        self.assertEqual(estadu['Okupadu'], (False, 'order', 'pendente', True))   # iha order: la hatudu iha mapa
        self.assertFalse(estadu['Offline'][0])
        self.assertEqual(lista[0]['naran'], 'Livre')                              # bele bokin uluk
        # Chat: lista + badge
        dc = self._client(self._token_driver(okupadu))
        dc.post(API + f'driver/pedidu/{pk}/simu/')
        dc.post(API + f'pedidu/{pk}/chat/', {'teks': 'Hau mai ona'}, format='json')
        j = kc.get(API + 'chat/foun/').json()
        self.assertEqual((j['n'], j['hatudu']), (1, True))
        # Avizu iha aplikasaun (loke hela): naran + testu + pedidu
        self.assertEqual({k: j['ikus'][k] for k in ('pedidu', 'naran', 'teks')},
                         {'pedidu': pk, 'naran': 'Okupadu', 'teks': 'Hau mai ona'})
        chat = kc.get(API + 'chat/').json()['chat'][0]
        self.assertEqual((chat['pedidu'], chat['naran'], chat['teks'], chat['foun']), (pk, 'Okupadu', 'Hau mai ona', 1))
        # Nada (7 opsaun, rai)
        j = kc.get(API + 'nada/').json()
        self.assertEqual(len(j['opsaun']), 7)
        self.assertEqual(kc.post(API + 'nada/', {'nada_pedidu': 'alarme'}, format='json').json()['nada_pedidu'], 'alarme')
        self.assertEqual(kc.post(API + 'nada/', {'nada_chat': 'xxx'}, format='json').status_code, 400)
        # Lian: disionáriu hanesan web (la presiza login)
        j = self.api.get(API + 'lian/?kodigu=id').json()
        self.assertEqual((j['kodigu'], j['teks']['bokin']), ('id', 'Pesan'))
        self.assertEqual(len(j['lista']), 4)
        tar = kc.get(API + 'tarifa/').json()
        self.assertIn('lista', tar['ojek'])
        self.assertIn('lista', tar['taksi'])
        # Kansela depois simu: multa + kansela_husi (hanesan tabela detalle web)
        razaun = kc.get(API + 'razaun-kansela/').json()['razaun'][0]['xave']
        d = kc.post(API + f'pedidu/{pk}/kansela/', {'razaun': razaun}, format='json').json()
        self.assertIn('multa_estadu', d)
        self.assertTrue(d['kansela_husi_teks'])
        self.assertTrue(d['tipu_viajen_teks'])
        self.assertIn('multa_deve', kc.get(API + 'ime/').json())
        # Depozitu: total viajen / km / tarifa
        dep = self._client(self._token_driver(livre)).get(API + 'driver/depozitu/').json()
        self.assertEqual((dep['viajen_n'], dep['viajen_km'], dep['viajen_tarifa']), (0, 0.0, 0.0))

    def test_kategoria_motor_boot_kiik(self):
        # Kliente hili kategoria: lista / bokin otomatiku tuir Motor Boot ka Motor Kiik; tarifa tuir tabela kategoria
        from decimal import Decimal as D
        from Ojek.models import tb_tarifa_km
        tb_tarifa_km.objects.filter(jenis_kendaraan__in=['ojek', 'ojek_boot']).delete()
        for km, folin in ((1, '1.00'), (2, '1.50'), (3, '2.00')):
            tb_tarifa_km.objects.create(jenis_kendaraan='ojek_boot', km=km, folin=folin)
        for km, folin in ((1, '0.50'), (2, '0.75'), (3, '1.00')):
            tb_tarifa_km.objects.create(jenis_kendaraan='ojek', km=km, folin=folin)
        boot = self._driver('boot', lat=-8.5505, lng=125.5705)
        boot.tipu_motor = 'boot'
        boot.save()
        self._driver('kiik', lat=-8.5504, lng=125.5704)
        token_k, _ = self._token_kliente()
        kc = self._client(token_k)
        nomes = lambda jenis: [d['naran'] for d in kc.get(API + f'kliente/driver/?lat=-8.55&lng=125.57&jenis={jenis}').json()['driver']]
        self.assertEqual((nomes('ojek_boot'), nomes('ojek')), (['Boot'], ['Kiik']))
        self.assertEqual(kc.get(API + 'tarifa/').json()['ojek_boot']['lista'][1], [2, 1.5])
        dest = {'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.56, 'destinu_lng': 125.58}
        with mock.patch('api.Kviews.kalkula_distansia_dalan_km', return_value=2.0):
            e_boot = kc.post(API + 'kliente/estimasaun/', {**dest, 'driver': boot.pk}, format='json').json()
            e_kiik = kc.post(API + 'kliente/estimasaun/', {**dest, 'jenis': 'ojek'}, format='json').json()
            p = self._bokin(kc, jenis='ojek_boot').json()
        self.assertEqual((e_boot['tarifa'], e_kiik['tarifa']), (1.5, 0.75))
        self.assertEqual((p['driver']['naran'], p['tarifa']), ('Boot', 1.5))



class DadusTestApiTest(TestCase):
    """Layar Dadus Test iha HP kliente: KLIENTE TEST de'it; tarifa tuir kategoria kadeira + driver test."""

    def setUp(self):
        for naran in ('Superadmin', 'Admin', 'Staff', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)

    def _client(self, user):
        from rest_framework.authtoken.models import Token
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Token {Token.objects.get_or_create(user=user)[0].key}', HTTP_X_LIAN='tet')
        return c

    def test_kliente_test_de_it(self):
        from Ojek.dadus_test import kria_kliente_test
        seluk = User.objects.create_user('ana@example.com', email='ana@example.com')
        seluk.groups.add(Group.objects.get(name='Kliente'))
        self.assertEqual(self._client(seluk).get(API + 'kliente/dadus-test/').status_code, 403)
        kria_kliente_test()
        kliente = User.objects.get(username='kliente.test@limoride.tl')
        r = self._client(kliente).get(API + 'kliente/dadus-test/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['km'], [1, 2, 3, 5, 10])

    def test_tarifa_kadeira_no_driver_online(self):
        from Ojek.dadus_test import kria_driver_test, kria_kliente_test
        from Ojek.models import tb_modelu_kareta, tb_modelu_kareta_km
        m = tb_modelu_kareta.objects.create(merek_modelu='Kareta Kiik', tipu='kadeira', kadeira_hahu=1, kadeira_to=5,
                                            modu='otomatiku', km_hahu=Decimal('1'), aumenta_kada_km=Decimal('3'))
        tb_modelu_kareta_km.objects.create(modelu=m, km=Decimal('1'), folin=Decimal('3'))
        kria_driver_test('kareta')
        kria_kliente_test()
        c = self._client(User.objects.get(username='kliente.test@limoride.tl'))
        j = c.post(API + 'kliente/dadus-test/').json()     # driver test hotu online
        self.assertEqual(j['kategoria'][0]['naran'], 'Kareta Kiik')
        self.assertEqual(j['kategoria'][0]['kadeira'], '1 - 5')
        kareta = next(d for d in j['driver'] if d['tipu'] == 'kareta')
        self.assertTrue(kareta['iha'] and kareta['online'])
        self.assertEqual(kareta['veikulu'][0]['tarifa_naran'], 'Kareta Kiik')   # Agya 5 kadeira
        self.assertFalse(next(d for d in j['driver'] if d['tipu'] == 'motor_kiik')['iha'])


class ServerUtamaTest(TestCase):
    """Aplikasaun husu server utama (pindah ba domain rasik, ex. dililimodia.com)."""

    def test_server(self):
        c = APIClient()
        self.assertEqual(c.get('/api/v1/server/').json(), {'ok': True, 'api': ''})
        with override_settings(SERVER_API_FOUN='https://dililimodia.com/api/v1/'):
            self.assertEqual(c.get('/api/v1/server/').json(), {'ok': True, 'api': 'https://dililimodia.com/api/v1/'})
        for sala in ('http://dililimodia.com/api/v1/', 'https://dililimodia.com/', 'javascript:x'):
            with override_settings(SERVER_API_FOUN=sala):
                self.assertEqual(c.get('/api/v1/server/').json()['api'], '', sala)


class PasangGoogleTest(TestCase):
    """python manage.py pasang_google: rai key iha .env, liña seluk la muda, key la mosu iha ekran."""

    def test_pasang(self):
        import io
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        env = Path(tempfile.mkdtemp()) / '.env'
        env.write_text('DJANGO_DEBUG=0\n# GOOGLE_MAPS_KEY=komentariu\nGOOGLE_TILES_KEY_WEB=AIzaTuan00000000000000000000000000000000\n',
                       encoding='utf-8')
        server = 'AIza' + 'S' * 35
        android = 'AIza' + 'A' * 35
        out = io.StringIO()
        with mock.patch('getpass.getpass', side_effect=[server, 'sala', android, '']):
            call_command('pasang_google', file=str(env), stdout=out)
        self.assertEqual(env.read_text(encoding='utf-8').splitlines(), [
            'DJANGO_DEBUG=0', '# GOOGLE_MAPS_KEY=komentariu', 'GOOGLE_TILES_KEY_WEB=AIzaTuan00000000000000000000000000000000',
            '', '# Google Maps (python manage.py pasang_google)', f'GOOGLE_MAPS_KEY={server}', f'GOOGLE_TILES_KEY_ANDROID={android}'])
        self.assertNotIn(server, out.getvalue())                 # ekran hatudu key subar de'it
        self.assertIn('AIzaSS...SSSS', out.getvalue())
        self.assertIn('Key la loos', out.getvalue())
        # Troka key ne'ebé iha ona: liña hanesan, la aumenta liña foun
        with mock.patch('getpass.getpass', side_effect=['', '', 'AIza' + 'W' * 35]):
            call_command('pasang_google', file=str(env), stdout=io.StringIO())
        linha = env.read_text(encoding='utf-8').splitlines()
        self.assertEqual(linha[2], 'GOOGLE_TILES_KEY_WEB=AIza' + 'W' * 35)
        self.assertEqual(len(linha), 7)
        out = io.StringIO()
        call_command('pasang_google', file=str(env), haree=True, stdout=out)
        self.assertIn('GOOGLE_TILES_KEY_ANDROID = AIzaAA...AAAA', out.getvalue())
        self.assertNotIn('LA LOOS', out.getvalue())

    def test_key_ezemplu_la_uza(self):
        """Key ezemplu iha .env ('key-server') = mamuk: sistema uza OpenStreetMap / OSRM, la bolu Google."""
        import io
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        from tulahau.settings import key_google_loos
        self.assertEqual(key_google_loos('key-server'), '')
        self.assertEqual(key_google_loos(''), '')
        self.assertEqual(key_google_loos(None), '')
        self.assertEqual(key_google_loos(' AIza' + 'k' * 35 + ' '), 'AIza' + 'k' * 35)
        self.assertEqual(key_google_loos('AIza' + 'k' * 34), '')
        env = Path(tempfile.mkdtemp()) / '.env'
        env.write_text('GOOGLE_MAPS_KEY=key-server\n', encoding='utf-8')
        out = io.StringIO()
        call_command('pasang_google', file=str(env), haree=True, stdout=out)
        self.assertIn('LA LOOS', out.getvalue())
