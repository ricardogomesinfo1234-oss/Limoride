import io
import shutil
import tempfile
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import tb_driver, tb_kareta_taksi, tb_pedidu, tb_notifikasaun

MEDIA_TEST = tempfile.mkdtemp()


def foto(naran='x.png'):
    buf = io.BytesIO()
    Image.new('RGB', (10, 10), 'green').save(buf, 'PNG')
    return SimpleUploadedFile(naran, buf.getvalue(), content_type='image/png')


def _lokasaun_ids():
    """ID lokasaun ba tes: Dili > Dom Aleixo > Comoro > Becora (kria se seidauk iha)."""
    from .models import tb_aldeia, tb_munisipiu, tb_postu, tb_suku
    mun, _ = tb_munisipiu.objects.get_or_create(nome='Dili')
    postu, _ = tb_postu.objects.get_or_create(munisipiu=mun, nome='Dom Aleixo')
    suku, _ = tb_suku.objects.get_or_create(postu=postu, nome='Comoro')
    ald, _ = tb_aldeia.objects.get_or_create(suku=suku, nome='Becora')
    return {'municipiu': mun.pk, 'postu': postu.pk, 'suku': suku.pk, 'aldeia': ald.pk}


def dadus_driver(**extra):
    dadus = {
        'username': 'budi', 'password': 'Rahasia-Kuat-123',
        'naran_kompletu': 'Budi Santos', 'data_moris': '1995-05-05', 'sexu': 'Mane', **_lokasaun_ids(),
        'hela_fatin': 'Dili', 'email': 'budi@example.com', 'numeru_telefone': '77000000',
        'merek_motor': 'Honda', 'naran_motor': 'Beat', 'plat_motor': 'dili 123',
        'tipu_sim': 'A1', 'numeru_sim': 'SIM-1',
        'foto_driver': foto('d.png'), 'foto_motor': foto('m.png'), 'foto_sim': foto('s.png'),
    }
    dadus.update(extra)
    return dadus


@override_settings(MEDIA_ROOT=MEDIA_TEST, ZONA_PISAH=False)  # tes alur la tuir zona (haree Main/tests.py ba zona)
class AlurOjekTest(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEST, ignore_errors=True)

    def setUp(self):
        for naran in ('Superadmin', 'Admin', 'Staff', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.admin = User.objects.create_user('adm', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))
        self.staff = User.objects.create_user('stf', password='x-Stf-12345')
        self.staff.groups.add(Group.objects.get(name='Staff'))
        self.super = User.objects.create_user('sup', password='x-Sup-12345', is_superuser=True, is_staff=True)
        self.super.groups.add(Group.objects.get(name='Superadmin'))
        self.kliente = User.objects.create_user('ana', password='x-Kli-12345', first_name='Ana')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))

    def _driver(self, username='budi', plat='DILI 1', sim='S1', lat=-8.55, lng=125.57, status='aktivu'):
        user = User.objects.create_user(username, password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        return tb_driver.objects.create(
            user=user, naran_kompletu=username.title(), data_moris='1990-01-01', hela_fatin='Dili',
            email=f'{username}@example.com', numeru_telefone='1', merek_motor='Honda', naran_motor='Beat',
            plat_motor=plat, tipu_sim='A1', numeru_sim=sim, foto_driver='driver/foto/x.png',
            status=status, latitude=lat, longitude=lng, kor='#e6194b')

    def _bokin(self, driver, **extra):
        dadus = {'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.60, 'destinu_lng': 125.60,
                 'destinu_deskrisaun': 'Pasar', 'tipu_viajen': 'ba_deit'}
        dadus.update(extra)
        self.client.force_login(self.kliente)
        return self.client.post(reverse('bokin', args=[driver.pk]), dadus)

    def _simu(self, driver, pedidu):
        """Driver klik Simu (husi notifikasaun)."""
        self.client.force_login(driver.user)
        return self.client.post(reverse('pedidu_simu', args=[pedidu.pk]))

    # ---- Registrasi & kor ----
    def test_daftar_driver_hanya_admin_dan_warna_beda(self):
        # Pendaftaran publik sudah dihapus; staff boleh mendaftar tapi menunggu persetujuan Admin
        self.client.logout()
        self.assertEqual(self.client.post(reverse('driver_foun'), dadus_driver()).status_code, 302)  # ke login
        self.assertFalse(tb_driver.objects.exists())
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse('driver_foun'), dadus_driver(username='stf', email='s@example.com', plat_motor='S 1', numeru_sim='S-1')).status_code, 302)
        d0 = tb_driver.objects.get()
        self.assertFalse(d0.user.is_active)
        self.assertEqual(d0.lokasaun_nomes + (d0.aldeia.nome,), ('Dili', 'Dom Aleixo', 'Comoro', 'Becora'))
        d0.delete()
        self.client.logout()

        self.client.force_login(self.admin)
        r = self.client.post(reverse('driver_foun'), dadus_driver())
        self.assertEqual(r.status_code, 302)
        d1 = tb_driver.objects.get()
        self.assertEqual(d1.plat_motor, 'DILI 123')
        self.assertTrue(d1.user.groups.filter(name='Driver').exists())

        r = self.client.post(reverse('driver_foun'), dadus_driver(
            username='joao', plat_motor='DILI 456', numeru_sim='SIM-2', email='j@example.com'))
        self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
        kor = list(tb_driver.objects.values_list('kor', flat=True))
        self.assertEqual(len(set(kor)), 2)

    def test_notifikasaun_driver_hein_aprova_ba_superadmin_no_admin(self):
        # Staff rejistu driver -> notifikasaun automátiku ba Superadmin no Admin (la ba Staff rasik)
        self.client.force_login(self.staff)
        self.client.post(reverse('driver_foun'), dadus_driver(
            username='stf', email='s@example.com', plat_motor='S 1', numeru_sim='S-1'))
        driver = tb_driver.objects.get()
        self.assertEqual(self.client.get(reverse('notifikasaun_staff_json')).json()['n'], 0)
        for user in (self.super, self.admin):
            self.client.force_login(user)
            j = self.client.get(reverse('notifikasaun_staff_json')).json()
            self.assertEqual(j['n'], 1)
            self.assertEqual((j['lista'][0]['jenis'], j['lista'][0]['email']), ('driver', 's@example.com'))
            self.assertEqual(j['lista'][0]['url'], reverse('driver_admin_detail', args=[driver.pk]))
        # Superadmin loke detalle = lee ona; Admin sei haree
        self.client.force_login(self.super)
        self.client.get(reverse('driver_admin_detail', args=[driver.pk]))
        self.assertEqual(self.client.get(reverse('notifikasaun_staff_json')).json()['n'], 0)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('notifikasaun_staff_json')).json()['n'], 1)
        # Aprova: notifikasaun hotu
        self.client.post(reverse('driver_aprova', args=[driver.pk]))
        self.assertEqual(self.client.get(reverse('notifikasaun_staff_json')).json()['n'], 0)

    def test_aprova_status_aktivu_otomatis_dan_warna_hijau_kuning_di_peta(self):
        # Staff rejistu: la ativu. Admin aprova -> status Aktivu automátiku
        self.client.force_login(self.staff)
        self.client.post(reverse('driver_foun'), dadus_driver(
            username='stf', email='s@example.com', plat_motor='S 1', numeru_sim='S-1'))
        driver = tb_driver.objects.get()
        self.assertEqual((driver.user.is_active, driver.status), (False, 'la_aktivu'))
        self.client.force_login(self.admin)
        self.client.post(reverse('driver_aprova', args=[driver.pk]))
        driver.refresh_from_db()
        self.assertEqual((driver.user.is_active, driver.status), (True, 'aktivu'))
        from Ojek.depozitu import aumenta_depozitu
        aumenta_depozitu(driver, 10)

        def peta(sama='?semua=1'):
            return self.client.get(reverse('mapa_json') + sama).json()['driver']

        # Kliente: tama lista kedas (seidauk iha GPS = lat/lng null), seidauk bele bokin
        self.client.force_login(self.kliente)
        j = peta()
        self.assertEqual(len(j), 1)
        self.assertIsNone(j[0]['lat'])
        self.assertFalse(j[0]['bele'])
        # GPS ativu, seidauk iha pedidu = HIJAU
        driver.latitude, driver.longitude = -8.55, 125.57
        driver.save()
        j = peta()[0]
        self.assertEqual((j['estadu'], j['warna'], j['bele']), ('bebas', '#22c55e', True))
        # Kliente order = KUNING, kliente seluk la bele bokin fali
        self.assertEqual(self._bokin(driver).status_code, 302)
        j = peta()[0]
        self.assertEqual((j['estadu'], j['warna'], j['bele']), ('order', '#facc15', False))
        outru = User.objects.create_user('beto', password='x-Bet-12345')
        outru.groups.add(Group.objects.get(name='Kliente'))
        self.client.force_login(outru)
        self.client.post(reverse('bokin', args=[driver.pk]), {
            'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.6, 'destinu_lng': 125.6,
            'destinu_deskrisaun': 'X', 'tipu_viajen': 'ba_deit'})
        self.assertEqual(tb_pedidu.objects.count(), 1)
        # Driver simu (antar) = nafatin KUNING; remata = fila HIJAU
        pedidu = tb_pedidu.objects.get()
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_simu', args=[pedidu.pk]))
        self.client.force_login(self.kliente)
        self.assertEqual(peta()[0]['estadu'], 'order')
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]))
        self.client.post(reverse('pedidu_remata', args=[pedidu.pk]))
        self.client.force_login(self.kliente)
        self.assertEqual((peta()[0]['estadu'], peta()[0]['bele']), ('bebas', True))
        # Admin: kór seluk tuir status
        self.client.force_login(self.admin)
        for status, estadu, warna in (('la_aktivu', 'la_aktivu', '#9ca3af'), ('moras', 'moras', '#ef4444'),
                                      ('halangan', 'halangan', '#f97316')):
            tb_driver.objects.filter(pk=driver.pk).update(status=status)
            j = peta()[0]
            self.assertEqual((j['estadu'], j['warna']), (estadu, warna))

    def test_peta_kliente_iha_bokin_direta_no_pesanan_tama(self):
        driver = self._driver()
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('home'))
        self.assertContains(r, 'id="form-bokin-mapa"')              # painel bokin iha mapa
        self.assertContains(r, 'data-bokin')                        # butaun Bokin (popup/lista) hakerek husi JS
        self.assertContains(r, reverse('bokin', args=[0]))          # URL bokin (id troka husi JS)
        self.assertContains(r, 'TARIFA_BA_DEIT')
        # Pesanan husi formuláriu mapa (hanesan formuláriu painel) hatama pedidu kedas
        r = self.client.post(reverse('bokin', args=[driver.pk]), {
            'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.60, 'destinu_lng': 125.60,
            'destinu_deskrisaun': 'Pasar', 'tipu_viajen': 'ba_fila'})
        pedidu = tb_pedidu.objects.get()
        self.assertRedirects(r, reverse('pedidu_detail', args=[pedidu.pk]), fetch_redirect_response=False)
        self.assertEqual(pedidu.tipu_viajen, 'ba_fila')

    def test_hapus_driver_hanya_superadmin_admin_ho_konta_no_viajen(self):
        driver = self._driver()
        self._bokin(driver)                      # iha pedidu ida
        self.assertEqual(tb_pedidu.objects.count(), 1)
        user_id = driver.user_id
        # Staff la bele hamoos, la hatudu butaun
        self.client.force_login(self.staff)
        self.client.post(reverse('driver_hapus', args=[driver.pk]))
        self.assertTrue(tb_driver.objects.filter(pk=driver.pk).exists())
        self.assertNotContains(self.client.get(reverse('lista_driver')), reverse('driver_hapus', args=[driver.pk]))
        # Admin: butaun iha lista no detalle (ho edit), GET la hamoos, POST hamoos
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('lista_driver')), reverse('driver_hapus', args=[driver.pk]))
        detalle = self.client.get(reverse('driver_admin_detail', args=[driver.pk]))
        self.assertContains(detalle, reverse('driver_hapus', args=[driver.pk]))
        self.assertContains(detalle, reverse('driver_edit', args=[driver.pk]))
        self.assertEqual(self.client.get(reverse('driver_hapus', args=[driver.pk])).status_code, 405)
        r = self.client.post(reverse('driver_hapus', args=[driver.pk]))
        self.assertRedirects(r, reverse('lista_driver'), fetch_redirect_response=False)
        self.assertFalse(tb_driver.objects.filter(pk=driver.pk).exists())
        self.assertFalse(User.objects.filter(pk=user_id).exists())
        self.assertEqual(tb_pedidu.objects.count(), 0)
        # Superadmin mós bele
        outru = self._driver(username='joao', plat='DILI 9', sim='S9')
        self.client.force_login(self.super)
        self.assertContains(self.client.get(reverse('driver_admin_detail', args=[outru.pk])), reverse('driver_edit', args=[outru.pk]))
        self.client.post(reverse('driver_hapus', args=[outru.pk]))
        self.assertFalse(tb_driver.objects.filter(pk=outru.pk).exists())

    def test_email_sistema_la_bele_uza_ba_driver(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse('driver_foun'), dadus_driver(email='tulahau25@gmail.com'))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(tb_driver.objects.exists())

    def test_tipu_sim_hanya_a1_a2(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse('driver_foun'), dadus_driver(tipu_sim='B1'))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(tb_driver.objects.exists())

    def test_plat_dan_sim_unik(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('driver_foun'), dadus_driver())
        r = self.client.post(reverse('driver_foun'), dadus_driver(username='lain', numeru_sim='SIM-9'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(tb_driver.objects.count(), 1)

    # ---- Peta ----
    def test_peta_publik_hanya_ojek_aktif_admin_semua(self):
        self._driver('a', plat='P1', sim='1', status='aktivu')
        self._driver('b', plat='P2', sim='2', status='moras')
        self.assertEqual(self.client.get(reverse('mapa_json')).status_code, 403)  # peta tenke login
        self.client.force_login(self.kliente)
        # Kliente haree ojek hotu ho konta ativu no iha GPS (la depende ba status); status de'it ba bele bokin
        publik = {d['naran']: d for d in self.client.get(reverse('mapa_json')).json()['driver']}
        self.assertEqual(sorted(publik), ['A', 'B'])
        self.assertTrue(publik['A']['bele'])
        self.assertFalse(publik['B']['bele'])
        self.assertEqual(publik['B']['estadu'], 'moras')         # kór mean, la bele bokin
        # Konta seidauk aprova (la ativu) la tama mapa kliente
        pendente = self._driver('c', plat='P3', sim='3', status='aktivu')
        pendente.user.is_active = False
        pendente.user.save()
        self.assertEqual(sorted(d['naran'] for d in self.client.get(reverse('mapa_json')).json()['driver']), ['A', 'B'])
        self.client.force_login(self.admin)
        semua = self.client.get(reverse('mapa_json')).json()['driver']
        self.assertEqual(len(semua), 3)

    def test_menu_ita_nia_lokasaun_driver_mapa_direta_ba_ojek_ativu_ho_rota(self):
        driver = self._driver('d', plat='PD', sim='D', lat=-8.5601, lng=125.5302)
        self.client.force_login(driver.user)
        # Menu driver iha "Ita-nia Lokasaun"
        dash = self.client.get(reverse('driver_dashboard'))
        self.assertContains(dash, reverse('driver_mapa'))
        self.assertContains(dash, 'Ita-nia Lokasaun')
        # La kria lokasaun ho klik iha mapa dashboard (ona hasai)
        for xave in ("mapaDriver.on('click'", 'harukaLokasaun(e.latlng'):
            self.assertNotContains(dash, xave)
        # Pájina "Ita-nia lokasaun": pontu driver nian (GPS live husi akun/email ne'e), rota OSRM ba pedidu ativu
        r = self.client.get(reverse('driver_mapa'))
        for xave in ('id="mapa"', '[-8.5601, 125.5302]', 'new RotaOSRM', 'watchPosition', 'id="btn-ba-ita"',
                     reverse('driver_pedidu_json'), reverse('driver_lokasaun')):
            self.assertContains(r, xave)
        self.assertNotContains(r, '.on(\'click\'')            # la iha klik atu kria lokasaun
        # Pedidu ativu: JSON fó foti/destinu ba rota
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_simu', args=[pedidu.pk]))
        a = self.client.get(reverse('driver_pedidu_json')).json()['aktivu']
        self.assertEqual((a['status'], a['foti'], a['destinu']), ('simu', [-8.55, 125.57], [-8.6, 125.6]))
        # Hak asesu: de'it driver; kliente/staff la bele
        for user in (self.kliente, self.staff, self.admin):
            self.client.force_login(user)
            self.assertNotEqual(self.client.get(reverse('driver_mapa')).status_code, 200)

    def test_driver_rejistu_tama_mapa_ho_fatin_perkiraan_tuir_alamat_to_o_gps_mai(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('driver_foun'), dadus_driver())     # Dili / Dom Aleixo / Comoro, seidauk GPS
        driver = tb_driver.objects.get()
        self.assertFalse(driver.iha_lokasaun)
        self.client.force_login(self.kliente)
        d = self.client.get(reverse('mapa_json') + '?semua=1').json()['driver'][0]
        # Pontu perkiraan iha area Dom Aleixo (la null), maibé GPS loos (lat/lng) seidauk iha, la bele bokin
        self.assertIsNone(d['lat'])
        self.assertAlmostEqual(d['area'][0], -8.5580, delta=0.01)
        self.assertAlmostEqual(d['area'][1], 125.5350, delta=0.01)
        self.assertEqual(d['area_naran'], 'Comoro, Dom Aleixo, Dili')
        self.assertFalse(d['bele'])
        # Pájina kliente iha kódigu atu hatudu fatin perkiraan
        r = self.client.get(reverse('home'))
        for xave in ('d.perkiraan', 'd.pos', 'data-perkiraan'):
            self.assertContains(r, xave)
        # Admin mós haree (mapa admin)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('mapa_admin')), 'var perkiraan')
        # Ojek ho alamat la kompletu: sentru Dili (default); ojek diferente la tuun malu iha pontu hanesan
        outru = self._driver('baru', plat='PB', sim='B', lat=None, lng=None)
        self.client.force_login(self.kliente)
        lista = {x['id']: x for x in self.client.get(reverse('mapa_json') + '?semua=1').json()['driver']}
        self.assertAlmostEqual(lista[outru.pk]['area'][0], -8.5586, delta=0.01)
        self.assertNotEqual(lista[driver.pk]['area'], lista[outru.pk]['area'])
        # GPS loos mai: area la uza tan (null), pontu loos
        self.client.force_login(driver.user)
        self.client.post(reverse('driver_lokasaun'), '{"lat": -8.5601, "lng": 125.5302}', content_type='application/json')
        self.client.force_login(self.kliente)
        d = [x for x in self.client.get(reverse('mapa_json') + '?semua=1').json()['driver'] if x['id'] == driver.pk][0]
        self.assertEqual((d['lat'], d['lng'], d['area']), (-8.5601, 125.5302, None))

    def test_rota_osrm_leaflet_routing_machine_iha_peta_kliente_driver_no_pedidu(self):
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        # Layout karga Leaflet Routing Machine ho SRI; peta kliente uza RotaOSRM (ojek->kliente, kliente->destinu)
        r = self.client.get(reverse('home'))
        self.assertContains(r, 'leaflet-routing-machine.min.js')
        self.assertContains(r, 'leaflet-routing-machine.css')
        self.assertContains(r, 'sha384-zrm1q65LH2XNQGGAMh01YoazIXTG9/85F1roc3oVY/fnVsX8S9LaDuf3eEIGsuWl')
        for xave in ('new RotaOSRM', 'id="bokin-eta"', 'id="bokin-rota"', 'rotaOjek.tau'):
            self.assertContains(r, xave)
        # Pájina pedidu (kliente no driver) uza rota OSRM
        self.assertContains(self.client.get(reverse('pedidu_detail', args=[pedidu.pk])), 'new RotaOSRM')
        # Driver simu -> 'aktivu' ho foti/destinu ba rota iha mapa
        self._simu(driver, pedidu)
        a = self.client.get(reverse('driver_pedidu_json')).json()['aktivu']
        self.assertEqual((a['id'], a['status'], a['foti'], a['destinu']),
                         (pedidu.pk, 'simu', [-8.55, 125.57], [-8.6, 125.6]))
        d = self.client.get(reverse('driver_dashboard'))
        for xave in ('atualizaRotaDriver', 'new RotaOSRM', 'id="driver-rota"'):
            self.assertContains(d, xave)
        self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]))
        self.assertEqual(self.client.get(reverse('driver_pedidu_json')).json()['aktivu']['status'], 'kaer')
        self.client.post(reverse('pedidu_remata', args=[pedidu.pk]))
        self.assertIsNone(self.client.get(reverse('driver_pedidu_json')).json()['aktivu'])

    def test_kiriman_gps_lolos_csrf_ho_token_husi_meta_no_la_ho_token_ditolak(self):
        import re
        from django.test import Client
        driver = self._driver('d', plat='PD', sim='D', lat=None, lng=None)
        c = Client(enforce_csrf_checks=True)       # tes seluk la hakbit CSRF
        c.force_login(driver.user)
        html = c.get(reverse('driver_dashboard')).content.decode()
        token = re.search(r'name="csrf-token" content="([^"]+)"', html).group(1)
        corpo = '{"lat": -8.56, "lng": 125.58}'
        r = c.post(reverse('driver_lokasaun'), corpo, content_type='application/json')
        self.assertEqual(r.status_code, 403)                        # la ho token = ditolak
        r = c.post(reverse('driver_lokasaun'), corpo, content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 200)                        # ho token meta = tama
        driver.refresh_from_db()
        self.assertEqual((driver.latitude, driver.longitude), (-8.56, 125.58))

    def test_diagnostiku_gps_server_hatete_razaun_pontu_seidauk_tama(self):
        from django.core.cache import cache
        cache.clear()
        driver = self._driver('d', plat='PD', sim='D', lat=None, lng=None)
        driver.user.last_login = None
        driver.user.save()

        def diag(user=None):
            self.client.force_login(user or self.admin)
            return [d for d in self.client.get(reverse('mapa_json') + '?semua=1').json()['driver']
                    if d['id'] == driver.pk][0]['diag']

        # 1) Driver seidauk nunka login iha server ne'e
        self.assertIn('seidauk login', diag())
        # 2) Login maibé dashboard la loke (seidauk iha sinál)
        self.client.force_login(driver.user)
        self.assertIn('Dashboard driver la loke', diag())
        # 3) Dashboard loke (sinál husi driver_pedidu_json) maibé GPS seidauk mai
        self.client.force_login(driver.user)
        self.client.get(reverse('driver_pedidu_json'))
        self.assertIn('hein pozisaun GPS', diag())
        # 4) Browser relata erro (izin la fó): staff haree razaun loloos
        self.client.force_login(driver.user)
        r = self.client.post(reverse('driver_gps_erro'), '{"kode": 1, "msg": "izin lokasaun la fó (browser) [1]"}',
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.assertIn('Erro GPS: izin lokasaun la fó', diag())
        # Lista Driver mós hatudu razaun
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('lista_driver')), 'Erro GPS: izin lokasaun la fó')
        # 5) GPS tama: razaun mamuk
        self.client.force_login(driver.user)
        self.client.post(reverse('driver_lokasaun'), '{"lat": -8.56, "lng": 125.58}', content_type='application/json')
        self.assertEqual(diag(), '')
        # Kliente la simu diag (staff de'it)
        self.client.force_login(self.kliente)
        self.assertNotIn('diag', self.client.get(reverse('mapa_json')).json()['driver'][0])
        # Kliente la bele relata erro GPS
        self.assertNotEqual(self.client.post(reverse('driver_gps_erro'), '{}', content_type='application/json').status_code, 200)

    def test_driver_la_aktivu_haruka_gps_no_tama_mapa_kliente(self):
        # Driver foun (La Aktivu): dashboard haruka GPS (la depende ba status), pontu tama mapa kliente kedas
        driver = self._driver('d', plat='PD', sim='D', status='la_aktivu', lat=None, lng=None)
        self.client.force_login(driver.user)
        r = self.client.get(reverse('driver_dashboard'))
        for xave in ('id="gps-agora"', 'id="mapa-driver"', 'watchPosition'):
            self.assertContains(r, xave)
        self.assertNotContains(r, 'txt.off')
        self.client.post(reverse('driver_lokasaun'), '{"lat": -8.56, "lng": 125.58}', content_type='application/json')
        self.client.force_login(self.kliente)
        d = self.client.get(reverse('mapa_json')).json()['driver'][0]
        self.assertEqual((d['lat'], d['lng'], d['estadu'], d['bele']), (-8.56, 125.58, 'la_aktivu', False))

    # ---- Alur bokin sampai selesai ----
    def test_alur_lengkap(self):
        driver = self._driver()
        r = self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self.assertRedirects(r, reverse('pedidu_detail', args=[pedidu.pk]), fetch_redirect_response=False)
        self.assertEqual(pedidu.status, 'pendente')      # hein driver simu ka rejeita
        self.assertGreater(pedidu.tarifa, 0)

        # Notifikasi + email ba ojek
        notif = tb_notifikasaun.objects.get()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['budi@example.com'])
        self.assertIn(reverse('notifikasaun_loke', args=[notif.pk]), mail.outbox[0].body)

        # Ojek loke mensajem -> pedidu iha aplikasaun (la'ós Google Maps)
        self.client.force_login(driver.user)
        r = self.client.get(reverse('notifikasaun_loke', args=[notif.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r['Location'], reverse('pedidu_detail', args=[pedidu.pk]))
        notif.refresh_from_db()
        self.assertTrue(notif.lee_ona)

        # Driver simu -> ojek antar, klien bisa lihat posisi ojek
        self.assertRedirects(self._simu(driver, pedidu), reverse('pedidu_detail', args=[pedidu.pk]),
                             fetch_redirect_response=False)
        pedidu.refresh_from_db(); driver.refresh_from_db()
        self.assertEqual(pedidu.status, 'simu')
        self.assertEqual(driver.status, 'antar')
        self.client.force_login(self.kliente)
        j = self.client.get(reverse('pedidu_json', args=[pedidu.pk])).json()
        self.assertEqual(j['status'], 'simu')
        self.assertEqual(j['driver']['lat'], -8.55)

        # Ojek yang sedang antar tidak bisa dipesan lagi
        self.assertFalse(tb_driver.objects.get(pk=driver.pk).bele_bokin)

        # Jemput lalu selesai -> ojek ativu lagi
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]))
        self.client.post(reverse('pedidu_remata', args=[pedidu.pk]))
        pedidu.refresh_from_db(); driver.refresh_from_db()
        self.assertEqual(pedidu.status, 'remata')
        self.assertEqual(driver.status, 'aktivu')

        # Laporan pembayaran per distansia
        self.client.force_login(self.admin)
        r = self.client.get(reverse('relatoriu'))
        self.assertContains(r, str(pedidu.tarifa))

    def test_tarifa_berdasarkan_jarak(self):
        driver = self._driver()
        self._bokin(driver, destinu_lat=-8.55, destinu_lng=125.57)  # distansia 0 -> tarif minimum
        p = tb_pedidu.objects.get()
        self.assertEqual(float(p.distansia_km), 0)
        self.assertEqual(float(p.tarifa), 1.00)
        p.delete()
        driver.status = 'aktivu'; driver.save(update_fields=['status'])   # ojek ativu fila (order remata)
        self._bokin(driver, destinu_lat=-8.65, destinu_lng=125.57)  # ~11 km
        p = tb_pedidu.objects.get()
        self.assertGreater(float(p.distansia_km), 10)
        self.assertAlmostEqual(float(p.tarifa), float(p.distansia_km) * 0.60, places=1)

    def test_ojek_tidak_aktif_atau_moras_tidak_bisa_dibokin(self):
        for status in ('la_aktivu', 'moras', 'halangan', 'antar'):
            driver = self._driver(f'u_{status}', plat=f'P{status}', sim=status, status=status)
            self._bokin(driver)
        self.assertFalse(tb_pedidu.objects.exists())

    def test_satu_klien_satu_order_aktif(self):
        d1 = self._driver('a', plat='P1', sim='1')
        d2 = self._driver('b', plat='P2', sim='2')
        self._bokin(d1)
        self._bokin(d2)
        self.assertEqual(tb_pedidu.objects.count(), 1)

    def test_koordinat_tidak_valid_ditolak(self):
        driver = self._driver()
        self._bokin(driver, foti_lat=999)
        self.assertFalse(tb_pedidu.objects.exists())

    def test_rejeita_dan_kansela(self):
        driver = self._driver()
        self._bokin(driver)
        p = tb_pedidu.objects.get()
        outru = self._driver('beto', plat='DILI 2', sim='S2', lat=-8.551, lng=125.571)
        dok = self._driver('dok', plat='DILI 3', sim='S3', lat=-8.70, lng=125.40)   # dok liu
        # Driver rejeita -> haree detalle; pedidu pasa ba driver seluk ne'ebé dekat liu
        self.client.force_login(driver.user)
        r = self.client.post(reverse('pedidu_rejeita', args=[p.pk]))
        self.assertRedirects(r, reverse('pedidu_detail', args=[p.pk]), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('pedidu_detail', args=[p.pk])).status_code, 200)
        p.refresh_from_db()
        self.assertEqual(p.status, 'rejeita')
        foun = p.pedidu_foun
        self.assertEqual((foun.driver, foun.status, foun.tarifa), (outru, 'pendente', p.tarifa))
        self.assertTrue(tb_notifikasaun.objects.filter(driver=outru, pedidu=foun).exists())
        # Kliente: pájina pedidu uluk tuir pedidu foun; notifikasaun 'rejeita' la mosu
        self.client.force_login(self.kliente)
        self.assertEqual(self.client.get(reverse('pedidu_json', args=[p.pk])).json()['ba'],
                         reverse('pedidu_detail', args=[foun.pk]))
        self.assertEqual([x['id'] for x in self.client.get(reverse('pedidu_kliente_json')).json()['pedidu']], [foun.pk])
        # Driver daruak rejeita mós -> ba driver datoluk; driver dahuluk la simu fali
        self.client.force_login(outru.user)
        self.client.post(reverse('pedidu_rejeita', args=[foun.pk]))
        foun.refresh_from_db()
        self.assertEqual(foun.pedidu_foun.driver, dok)
        self.client.force_login(dok.user)
        self.client.post(reverse('pedidu_rejeita', args=[foun.pedidu_foun.pk]))
        self.assertIsNone(tb_pedidu.objects.get(pk=foun.pedidu_foun.pk).pedidu_foun)   # la iha driver tan
        p = tb_pedidu.objects.filter(status='pendente').first()
        self.assertIsNone(p)
        # Kliente bele kansela order ne'ebé sei la'o
        self._bokin(outru)
        p = tb_pedidu.objects.get(status='pendente')
        self.client.force_login(self.kliente)
        self.client.post(reverse('pedidu_kansela', args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual(p.status, 'kansela')

    # ---- Semua halaman render di semua lian ----
    def test_semua_halaman_render_di_semua_bahasa(self):
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        halaman = {
            None: ['login', 'rejistu_kliente'],
            self.admin: ['mapa_admin', 'lista_driver', 'driver_foun', 'lista_pedidu', 'relatoriu', 'lista_kliente'],
            self.staff: ['mapa_admin', 'lista_driver', 'lista_kliente', 'lista_pedidu'],
            self.super: ['mapa_admin', 'lista_konta', 'konta_foun', 'lista_log', 'lista_kliente', 'relatoriu'],
            driver.user: ['driver_dashboard', 'driver_mapa', 'driver_status', 'lista_pedidu'],
            self.kliente: ['home', 'lista_pedidu'],
        }
        url_pk = [
            (self.kliente, 'driver_detail', [driver.pk]),
            (self.staff, 'driver_admin_detail', [driver.pk]),
            (self.admin, 'driver_admin_detail', [driver.pk]),
            (self.admin, 'driver_edit', [driver.pk]),
            (self.admin, 'driver_status_admin', [driver.pk]),
            (self.kliente, 'pedidu_detail', [pedidu.pk]),
            (driver.user, 'pedidu_detail', [pedidu.pk]),
            (self.admin, 'pedidu_detail', [pedidu.pk]),
        ]
        for kodigu in ('tet', 'id', 'en', 'pt'):
            for user, nama_list in halaman.items():
                for naran in nama_list:
                    url_pk.append((user, naran, []))
            for user, naran, args in url_pk:
                self.client.logout()
                if user:
                    self.client.force_login(user)
                self.client.get(reverse('troka_lian', args=[kodigu]), HTTP_REFERER='http://testserver/')
                r = self.client.get(reverse(naran, args=args))
                self.assertEqual(r.status_code, 200, f'{kodigu} {naran}')
                konteudu = r.content.decode()
                self.assertNotIn('{%', konteudu, f'{kodigu} {naran}')
                self.assertNotRegex(konteudu, r'\b(lbl|menu|status|pedidu)_[a-z_]+\b(?!["\'=:/.\-])(?=[<\s])',
                                    f'xave terjemahan bocor di {kodigu} {naran}')
                if naran == 'driver_detail':
                    # Desimal harus pakai pontu di JavaScript, walau lian Indonesia ativu
                    self.assertIn('var ojek = [-8.55, 125.57]', konteudu, f'{kodigu} {naran}')
                if naran == 'pedidu_detail':
                    self.assertIn('var foti = [-8.55, 125.57]', konteudu, f'{kodigu} {naran}')

    # ---- Hak akses ----
    def test_driver_lain_tidak_bisa_akses_order(self):
        driver = self._driver('a', plat='P1', sim='1')
        lain = self._driver('b', plat='P2', sim='2')
        self._bokin(driver)
        p = tb_pedidu.objects.get()
        self.client.force_login(lain.user)
        self.assertEqual(self.client.get(reverse('pedidu_detail', args=[p.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('pedidu_json', args=[p.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('pedidu_simu', args=[p.pk])).status_code, 404)

    def test_klien_tidak_bisa_buka_halaman_admin_dan_driver(self):
        self.client.force_login(self.kliente)
        for naran in ('lista_driver', 'mapa_admin', 'relatoriu', 'driver_foun', 'driver_dashboard'):
            self.assertEqual(self.client.get(reverse(naran)).status_code, 403, naran)

    def test_anonim_diarahkan_ke_login(self):
        r = self.client.get(reverse('lista_driver'))
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r['Location'])

    # ---- Status & halangan ----
    def test_status_moras_wajib_deskripsi(self):
        driver = self._driver()
        self.client.force_login(driver.user)
        r = self.client.post(reverse('driver_status'), {'status': 'moras', 'deskrisaun_halangan': ''})
        self.assertEqual(r.status_code, 200)
        driver.refresh_from_db()
        self.assertEqual(driver.status, 'aktivu')

        r = self.client.post(reverse('driver_status'), {'status': 'moras', 'deskrisaun_halangan': 'Demam tinggi'})
        self.assertEqual(r.status_code, 302)
        driver.refresh_from_db()
        self.assertEqual((driver.status, driver.deskrisaun_halangan), ('moras', 'Demam tinggi'))

        self.client.post(reverse('driver_status'), {'status': 'halangan', 'deskrisaun_halangan': 'Ban bocor'})
        driver.refresh_from_db()
        self.assertEqual(driver.status, 'halangan')

        self.client.post(reverse('driver_status'), {'status': 'aktivu', 'deskrisaun_halangan': 'abaikan'})
        driver.refresh_from_db()
        self.assertEqual((driver.status, driver.deskrisaun_halangan), ('aktivu', ''))

    def test_status_antar_tidak_tertimpa(self):
        driver = self._driver(status='antar')
        self.client.force_login(driver.user)
        r = self.client.get(reverse('driver_status'))
        self.assertContains(r, 'value="antar" selected')

    def test_update_lokasi_driver(self):
        driver = self._driver()
        self.client.force_login(driver.user)
        r = self.client.post(reverse('driver_lokasaun'), '{"lat": -8.6, "lng": 125.6}',
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        driver.refresh_from_db()
        self.assertEqual((driver.latitude, driver.longitude), (-8.6, 125.6))
        r = self.client.post(reverse('driver_lokasaun'), '{"lat": 500, "lng": 1}', content_type='application/json')
        self.assertEqual(r.status_code, 400)
        r = self.client.post(reverse('driver_lokasaun'), 'bukan json', content_type='application/json')
        self.assertEqual(r.status_code, 400)

    @override_settings(CACHES={'default': {
        'BACKEND': 'django.core.cache.backends.filebased.FileBasedCache',
        'LOCATION': tempfile.mkdtemp()}})
    def test_lokasaun_limite_la_blokeia_driver_nunka_hotu_iha_filebased_cache(self):
        # Bug: cache.incr iha FileBasedCache reset prazu -> driver hetan 429 ba nafatin depois ~40 kiriman
        driver = self._driver()
        self.client.force_login(driver.user)
        with mock.patch('account.seguransa.time.time') as jam:
            jam.return_value = 1000.0
            for _ in range(40):
                r = self.client.post(reverse('driver_lokasaun'), '{"lat": -8.6, "lng": 125.6}',
                                     content_type='application/json')
                self.assertEqual(r.status_code, 200)
            self.assertEqual(self.client.post(reverse('driver_lokasaun'), '{"lat": -8.6, "lng": 125.6}',
                                              content_type='application/json').status_code, 429)
            jam.return_value = 1061.0   # liu minutu 1: kontador tenke reset
            r = self.client.post(reverse('driver_lokasaun'), '{"lat": -8.6, "lng": 125.6}',
                                 content_type='application/json')
            self.assertEqual(r.status_code, 200)

    def test_dashboard_driver_la_muat_fali_pajina_no_iha_json_pedidu(self):
        # Muat fali pájina kada 20s hapara GPS molok hetan pozisaun dahuluk: la bele iha ona
        driver = self._driver()
        self.client.force_login(driver.user)
        r = self.client.get(reverse('driver_dashboard'))
        self.assertNotContains(r, 'location.reload(); }, 20000')
        self.assertContains(r, reverse('driver_pedidu_json'))
        self.assertEqual(self.client.get(reverse('driver_pedidu_json')).json(),
                         {'n': 0, 'baru': 0, 'notif': None, 'pendente': 0, 'ikus': None, 'aktivu': None})
        # Bunyi pedidu foun: banner ativa bunyi, alerta no kolum ne'ebé atualiza ho JS (la reload)
        for xave in ('id="soru-ativa"', 'id="alerta-pedidu"', 'id="kolom-order"', 'periksaPedidu', 'createOscillator'):
            self.assertContains(r, xave)

    def test_kliente_bokin_notifikasaun_bunyi_otomatis_simu(self):
        driver = self._driver()
        self._bokin(driver)                      # kliente bokin -> pendente, driver simu ka rejeita
        pedidu = tb_pedidu.objects.get()
        self.client.force_login(driver.user)
        j = self.client.get(reverse('driver_pedidu_json')).json()
        self.assertEqual((j['pendente'], j['ikus']['id'], j['n']), (1, pedidu.pk, 1))   # alerta Simu/Rejeita
        self.assertEqual(j['baru'], 1)           # notifikasaun foun = bunyi + alerta
        self.assertIsNone(j['aktivu'])
        r = self.client.get(reverse('driver_dashboard'))
        for xave in ('id="alerta-simu"', 'id="alerta-rejeita"', reverse('pedidu_simu', args=[0])):
            self.assertContains(r, xave)
        # Driver klik Simu -> bunyi para (notifikasaun lee ona), pedidu la'o
        self._simu(driver, pedidu)
        j = self.client.get(reverse('driver_pedidu_json')).json()
        self.assertEqual((j['baru'], j['notif'], j['pendente']), (0, None, 0))
        self.assertEqual((j['aktivu']['id'], j['aktivu']['status']), (pedidu.pk, 'simu'))

    def test_kliente_simu_notifikasaun_bunyi_bainhira_driver_simu(self):
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        # Pájina kliente iha kódigu notifikasaun + bunyi (poll status pedidu)
        r = self.client.get(reverse('home'))
        for xave in ('periksaPedidu', reverse('pedidu_kliente_json'), 'soruBip(3)'):
            self.assertContains(r, xave)
        j = self.client.get(reverse('pedidu_kliente_json')).json()['pedidu']
        self.assertEqual([(p['id'], p['status']) for p in j], [(pedidu.pk, 'pendente')])
        self._simu(driver, pedidu)
        self.client.force_login(self.kliente)
        self.assertEqual(self.client.get(reverse('pedidu_kliente_json')).json()['pedidu'][0]['status'], 'simu')
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]))
        self.client.force_login(self.kliente)
        self.assertEqual(self.client.get(reverse('pedidu_kliente_json')).json()['pedidu'][0]['status'], 'kaer')
        # Kliente seluk la haree pedidu ida-ne'e; driver la iha kódigu kliente iha pájina nia
        outru = User.objects.create_user('beto', password='x-Bet-12345')
        outru.groups.add(Group.objects.get(name='Kliente'))
        self.client.force_login(outru)
        self.assertEqual(self.client.get(reverse('pedidu_kliente_json')).json()['pedidu'], [])
        self.client.force_login(driver.user)
        self.assertNotContains(self.client.get(reverse('driver_dashboard')), 'pedidu_kliente_json')
        self.assertNotEqual(self.client.get(reverse('pedidu_kliente_json')).status_code, 200)

    def test_driver_rejistu_husi_admin_status_aktivu_tama_mapa_kliente(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('driver_foun'), dadus_driver())
        driver = tb_driver.objects.get()
        self.assertEqual((driver.user.is_active, driver.status), (True, 'aktivu'))
        self.client.force_login(self.kliente)
        lista = self.client.get(reverse('mapa_json') + '?semua=1').json()['driver']
        self.assertEqual([d['id'] for d in lista], [driver.pk])   # tama lista kliente kedas (GPS seidauk = lat null)


@override_settings(ZONA_PISAH=False)
class LianTest(TestCase):
    def test_nama_kolom_database_semua_tetun(self):
        naran = {f.name for m in (tb_driver, tb_pedidu, tb_notifikasaun) for f in m._meta.get_fields()}
        for lama in ('warna', 'jemput_lat', 'jemput_lng', 'tujuan_lat', 'tujuan_lng', 'tujuan_deskrisaun', 'lida'):
            self.assertNotIn(lama, naran)
        for foun in ('kor', 'foti_lat', 'foti_lng', 'destinu_lat', 'destinu_lng', 'destinu_deskrisaun', 'lee_ona'):
            self.assertIn(foun, naran)

    def test_pilihan_status_database_tetun(self):
        from .models import STATUS_DRIVER, STATUS_PEDIDU
        label = [l for _, l in STATUS_DRIVER + STATUS_PEDIDU]
        self.assertIn('Simu - Ba Foti', label)
        for lama in ('Aktif', 'Sakit', 'Selesai', 'Tolak', 'Ba Sosa'):
            self.assertFalse([l for l in label if lama in l], lama)

    def test_pesan_erro_form_tetun_dan_ikut_lian(self):
        Group.objects.get_or_create(name='Admin')
        adm = User.objects.create_user('adm', password='x-Adm-12345')
        adm.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(adm)
        r = self.client.post(reverse('driver_foun'), {})
        self.assertContains(r, 'Kampu ne&#x27;e tenke prense.')
        self.assertNotContains(r, 'This field is required')
        self.client.get(reverse('troka_lian', args=['en']), HTTP_REFERER='http://testserver/')
        r = self.client.post(reverse('driver_foun'), {})
        self.assertContains(r, 'This field is required.')
        self.client.get(reverse('troka_lian', args=['pt']), HTTP_REFERER='http://testserver/')
        r = self.client.post(reverse('driver_foun'), {})
        self.assertContains(r, 'Este campo é obrigatório.')

    def test_password_fraku_pesan_tetun(self):
        Group.objects.get_or_create(name='Superadmin')
        sup = User.objects.create_user('sup', password='x-Sup-12345', is_superuser=True, is_staff=True)
        sup.groups.add(Group.objects.get(name='Superadmin'))
        self.client.force_login(sup)
        r = self.client.post(reverse('konta_foun'), {
            'naran_kompletu': 'A', 'email': 'a@a.com', 'grupu': 'Staff', 'password': '123'})
        self.assertContains(r, 'Password fraku')
        self.assertFalse(User.objects.filter(email='a@a.com').exists())

    def test_halaman_404_tetun(self):
        r = self.client.get('/la-iha-pajina/')
        self.assertContains(r, 'Pájina la hetan', status_code=404)

    def test_semua_bahasa_berganti(self):
        contoh = {'tet': 'Mapa Ojek', 'id': 'Peta Ojek', 'en': 'Ojek Map', 'pt': 'Mapa de Ojek'}
        Group.objects.get_or_create(name='Kliente')
        kliente = User.objects.create_user('ana', password='x-Kli-12345')
        kliente.groups.add(Group.objects.get(name='Kliente'))
        self.client.force_login(kliente)  # mapa ojek tenke login
        r = self.client.get(reverse('home'))
        self.assertContains(r, contoh['tet'])  # Tetun = bawaan
        for kodigu, testu in contoh.items():
            r = self.client.get(reverse('troka_lian', args=[kodigu]), HTTP_REFERER='http://testserver/')
            self.assertEqual(r.status_code, 302)
            r = self.client.get(reverse('home'))
            self.assertContains(r, testu, msg_prefix=kodigu)
            self.assertContains(r, f'<html lang="{kodigu}">')

    def test_bahasa_tidak_dikenal_diabaikan_dan_tidak_open_redirect(self):
        self.client.get(reverse('troka_lian', args=['xx']), HTTP_REFERER='http://testserver/')
        self.assertNotIn('lian', self.client.session)
        r = self.client.get(reverse('troka_lian', args=['id']), HTTP_REFERER='http://jahat.example/')
        self.assertEqual(r['Location'], '/')

    def test_kamus_lengkap_4_bahasa(self):
        from Main.disionariu import DATA
        xave = [b[0] for b in DATA]
        self.assertEqual(len(xave), len(set(xave)), 'iha xave ganda')
        for lina in DATA:
            self.assertEqual(len(lina), 5, lina[0])
            self.assertTrue(all(lina[1:]), f'terjemahan mamuk: {lina[0]}')

    def test_semua_kunci_template_ada_di_kamus(self):
        import re
        from django.conf import settings
        from Main.lian import DISIONARIU
        hilang = set()
        for arkivu in settings.BASE_DIR.rglob('*.html'):
            if '.venv' in arkivu.parts:
                continue
            konteudu = arkivu.read_text(encoding='utf-8')
            for k in re.findall(r"{%\s*t\s+['\"]([\w]+)['\"]", konteudu):
                if k not in DISIONARIU:
                    hilang.add(f'{arkivu.name}: {k}')
            # tr valor 'awalan_' -> semua kemungkinan status harus iha
            for awalan in re.findall(r"{%\s*tr\s+[\w.]+\s+['\"](\w+)['\"]", konteudu):
                if awalan == 'status_':
                    for s in ('aktivu', 'la_aktivu', 'moras', 'antar', 'halangan'):
                        if awalan + s not in DISIONARIU:
                            hilang.add(awalan + s)
                if awalan == 'pedidu_':
                    for s in ('pendente', 'simu', 'kaer', 'remata', 'rejeita', 'kansela'):
                        if awalan + s not in DISIONARIU:
                            hilang.add(awalan + s)
        self.assertFalse(hilang, f'xave belum iha di disionariu: {sorted(hilang)}')





class JenisKendaraanTest(TestCase):
    def test_form_iha_pilihan_ojek_no_taksi(self):
        from .forms import DriverForm
        from .models import tb_driver
        form = DriverForm()
        self.assertIn('jenis_kendaraan', form.fields)
        self.assertEqual([c[0] for c in form.fields['jenis_kendaraan'].choices], ['ojek', 'taksi'])
        self.assertEqual(tb_driver._meta.get_field('jenis_kendaraan').default, 'ojek')

    @staticmethod
    def _form(dadus):
        from .forms import DriverForm
        files = {k: v for k, v in dadus.items() if hasattr(v, 'read')}
        data = {k: v for k, v in dadus.items() if k not in files}
        return DriverForm(data=data, files=files)

    def test_taksi_presiza_dadus_kareta_no_subar_motor(self):
        form = self._form(dadus_driver(
            jenis_kendaraan='taksi', merek_motor='', naran_motor='',
            merek_kareta='', naran_dono_kareta='', foto_kareta=None, dokumentu_kareta=None,
        ))
        self.assertFalse(form.is_valid())
        for campo in ('merek_kareta', 'naran_dono_kareta', 'foto_kareta', 'dokumentu_kareta'):
            self.assertIn(campo, form.errors)
        self.assertNotIn('merek_motor', form.errors)  # taksi la presiza marka motor

        form = self._form(dadus_driver(
            jenis_kendaraan='taksi', merek_motor='Honda', naran_motor='Beat',
            merek_kareta='Toyota', naran_dono_kareta='Ana Silva', kadeira_kareta='7',
            foto_kareta=foto('kareta.png'), dokumentu_kareta=foto('stnk.png'),
        ))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['merek_motor'], '')
        self.assertIsNone(form.cleaned_data['foto_motor'])
        self.assertEqual(form.cleaned_data['merek_kareta'], 'Toyota')

    def test_ojek_presiza_dadus_motor_no_subar_kareta(self):
        form = self._form(dadus_driver(
            jenis_kendaraan='ojek', merek_motor='', naran_motor='',
            merek_kareta='Toyota', naran_dono_kareta='Ana', foto_kareta=foto('k.png'), dokumentu_kareta=foto('s.png'),
        ))
        self.assertFalse(form.is_valid())
        self.assertIn('merek_motor', form.errors)
        self.assertIn('naran_motor', form.errors)

        form = self._form(dadus_driver(jenis_kendaraan='ojek', merek_kareta='Toyota'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['merek_kareta'], '')

    def _dadus_taksi_2_kareta(self, plat_2='DL 2'):
        return dadus_driver(
            jenis_kendaraan='taksi', merek_motor='', naran_motor='', plat_motor='DL 1',
            merek_kareta='Toyota', naran_dono_kareta='Ana Silva', kadeira_kareta='7',
            foto_kareta=foto('k1.png'), dokumentu_kareta=foto('s1.png'),
            jumlah_kareta='2', kareta_2_merek='Honda', kareta_2_kadeira='4', kareta_2_plaka=plat_2,
            kareta_2_dono='Beatriz Lopes', kareta_2_foto=foto('k2.png'), kareta_2_dokumentu=foto('s2.png'),
        )

    def test_taksi_banyak_kareta_gurda_iha_tabela_kareta(self):
        from .Fviews import _rai_driver
        from .models import tb_kareta_taksi
        form = self._form(self._dadus_taksi_2_kareta())
        self.assertTrue(form.is_valid(), form.errors)
        driver = _rai_driver(form, ativu=True)
        self.assertEqual(driver.kadeira_kareta, 7)
        kareta = tb_kareta_taksi.objects.get(driver=driver)
        self.assertEqual(kareta.numero, 2)
        self.assertEqual(kareta.merek_kareta, 'Honda')
        self.assertEqual(kareta.plat_kareta, 'DL 2')
        self.assertEqual(kareta.naran_dono, 'Beatriz Lopes')

    def test_taksi_plat_kareta_tambahan_la_bele_hanesan(self):
        form = self._form(self._dadus_taksi_2_kareta(plat_2='DL 1'))  # hanesan plaka kareta ida dahuluk
        self.assertFalse(form.is_valid())
        self.assertTrue(form.non_field_errors())


@override_settings(ZONA_PISAH=False)  # tes alur admin tuir zona (sama ho tes driver)
class LokasaunAdminTest(TestCase):
    def setUp(self):
        for naran in ('Admin', 'Staff', 'Driver', 'Kliente', 'Superadmin'):
            Group.objects.get_or_create(name=naran)
        self.admin = User.objects.create_user('adm-lok', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))
        self.staff = User.objects.create_user('stf-lok', password='x-Stf-12345')
        self.staff.groups.add(Group.objects.get(name='Staff'))

    def test_seed_dili_iha_database(self):
        from .models import tb_suku
        self.assertTrue(tb_suku.objects.filter(nome='Comoro', postu__nome='Dom Aleixo').exists())

    def test_admin_aumenta_lokasaun_hierarkia_ba_aldeia(self):
        from .models import lokasaun_dadus, tb_aldeia, tb_munisipiu, tb_postu, tb_suku
        self.client.force_login(self.admin)
        self.client.post(reverse('lokasaun_aumenta'), {'tipu': 'munisipiu', 'nome': 'Baucau'})
        mun = tb_munisipiu.objects.get(nome='Baucau')
        self.client.post(reverse('lokasaun_aumenta'), {'tipu': 'postu', 'pai': mun.pk, 'nome': 'Baucau Vila'})
        postu = tb_postu.objects.get(nome='Baucau Vila')
        self.client.post(reverse('lokasaun_aumenta'), {'tipu': 'suku', 'pai': postu.pk, 'nome': 'Caicua'})
        suku = tb_suku.objects.get(nome='Caicua')
        self.client.post(reverse('lokasaun_aumenta'), {'tipu': 'aldeia', 'pai': suku.pk, 'nome': 'Aldeia X'})
        self.assertTrue(tb_aldeia.objects.filter(nome='Aldeia X', suku=suku).exists())
        estrutura = {m['nome']: m for m in lokasaun_dadus()}
        suku_dadus = estrutura['Baucau']['postu'][0]['suku'][0]
        self.assertEqual(suku_dadus['nome'], 'Caicua')
        self.assertEqual([a['nome'] for a in suku_dadus['aldeia']], ['Aldeia X'])

    def test_nome_duplikadu_la_rejistu_dala_rua(self):
        from .models import tb_munisipiu
        self.client.force_login(self.admin)
        self.client.post(reverse('lokasaun_aumenta'), {'tipu': 'munisipiu', 'nome': 'Dili'})
        self.assertEqual(tb_munisipiu.objects.filter(nome='Dili').count(), 1)

    def test_staff_bele_aumenta_lokasaun(self):
        from .models import tb_munisipiu
        self.client.force_login(self.staff)
        self.client.post(reverse('lokasaun_aumenta'), {'tipu': 'munisipiu', 'nome': 'Ermera'})
        self.assertTrue(tb_munisipiu.objects.filter(nome='Ermera').exists())

    def test_staff_la_bele_hasai_lokasaun(self):
        from .models import tb_munisipiu
        self.client.force_login(self.staff)
        mun = tb_munisipiu.objects.get(nome='Dili')
        self.client.post(reverse('lokasaun_hasai'), {'tipu': 'munisipiu', 'pk': mun.pk})
        self.assertTrue(tb_munisipiu.objects.filter(nome='Dili').exists())

    def test_staff_bele_haree_lista_lokasaun(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('lokasaun_lista')).status_code, 200)

    def test_hasai_munisipiu_hasai_mos_postu_suku_aldeia(self):
        from .models import tb_munisipiu, tb_suku
        self.client.force_login(self.admin)
        mun = tb_munisipiu.objects.get(nome='Dili')
        self.client.post(reverse('lokasaun_hasai'), {'tipu': 'munisipiu', 'pk': mun.pk})
        self.assertFalse(tb_munisipiu.objects.filter(nome='Dili').exists())
        self.assertFalse(tb_suku.objects.filter(nome='Comoro').exists())

    def test_form_la_aseita_aldeia_husi_suku_seluk(self):
        from .forms import DriverForm
        from .models import tb_aldeia, tb_munisipiu, tb_postu, tb_suku
        dadus = dadus_driver()
        mun = tb_munisipiu.objects.get(nome='Dili')
        postu = tb_postu.objects.get(munisipiu=mun, nome='Dom Aleixo')
        suku_seluk, _ = tb_suku.objects.get_or_create(postu=postu, nome='Bebonuk')
        aldeia_seluk = tb_aldeia.objects.create(suku=suku_seluk, nome='Aldeia Seluk')
        dadus['aldeia'] = aldeia_seluk.pk  # aldeia husi suku Bebonuk, maibé suku hili = Comoro
        files = {k: v for k, v in dadus.items() if hasattr(v, 'read')}
        form = DriverForm(data={k: v for k, v in dadus.items() if k not in files}, files=files)
        self.assertFalse(form.is_valid())
        self.assertIn('aldeia', form.errors)

    def test_form_driver_iha_lokasaun_husi_database(self):
        from django import forms
        from .forms import DriverForm
        form = DriverForm()
        self.assertIn('Dili', [m['nome'] for m in form.lokasaun])
        self.assertIsInstance(form.fields['aldeia'].widget, forms.Select)


@override_settings(ZONA_PISAH=False)
class DriverOnlineDashboardTest(TestCase):
    def setUp(self):
        for naran in ('Admin', 'Staff', 'Driver', 'Kliente', 'Superadmin'):
            Group.objects.get_or_create(name=naran)
        self.staff = User.objects.create_user('stf-onl', password='x-Stf-12345')
        self.staff.groups.add(Group.objects.get(name='Staff'))

    def _driver(self, username, jenis, minutu_lalu, plat):
        from datetime import timedelta
        from django.utils import timezone
        user = User.objects.create_user(username, password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        return tb_driver.objects.create(
            user=user, naran_kompletu=username.title(), data_moris='1990-01-01', hela_fatin='Dili',
            email=f'{username}@example.com', numeru_telefone='1', merek_motor='Honda', naran_motor='Beat',
            plat_motor=plat, tipu_sim='A1', foto_driver='driver/foto/x.png', status='aktivu',
            jenis_kendaraan=jenis, merek_kareta='Toyota' if jenis == 'taksi' else '', kadeira_kareta=7 if jenis == 'taksi' else None,
            lokasaun_data=timezone.now() - timedelta(minutes=minutu_lalu), kor='#e6194b',
        )

    def test_dashboard_separa_motor_no_kareta_online(self):
        self._driver('motor-on', 'ojek', 1, 'DL 1')
        self._driver('kareta-on', 'taksi', 2, 'DL 2')
        self._driver('motor-off', 'ojek', 30, 'DL 3')  # la atualiza ona: la aparese
        self.client.force_login(self.staff)
        response = self.client.get(reverse('online_dashboard'), HTTP_X_ZONA='painel')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([d.naran_kompletu for d in response.context['motor']], ['Motor-On'])
        self.assertEqual([d.naran_kompletu for d in response.context['kareta']], ['Kareta-On'])
        self.assertEqual(response.context['total_online'], 2)

    def test_submenu_motor_no_kareta_hatudu_tipu(self):
        self.client.force_login(self.staff)
        for tipu in ('motor', 'kareta', 'relatoriu'):
            url = reverse('online_relatoriu') if tipu == 'relatoriu' else reverse('online_tipu', args=[tipu])
            response = self.client.get(url, HTTP_X_ZONA='painel')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['tipu'], tipu)

    def test_relatoriu_total_feto_mane_no_motor_kareta(self):
        from django.utils import timezone
        self.client.force_login(self.staff)
        hoje = timezone.localdate()
        feto1 = self._driver('feto-a', 'ojek', 1, 'DL 10')
        feto2 = self._driver('feto-b', 'taksi', 1, 'DL 11')
        mane = self._driver('mane-a', 'ojek', 1, 'DL 12')
        for d in (feto1, feto2):
            d.sexu = 'Feto'
            d.save()
        tb_driver.objects.filter(pk=mane.pk).update(sexu='Mane')
        tb_driver.objects.all().update(data_registu=hoje)
        response = self.client.get(reverse('online_relatoriu') + '?periodu=loron', HTTP_X_ZONA='painel')
        self.assertEqual(response.status_code, 200)
        totais = response.context['totais_hili']
        self.assertEqual((totais['Feto'], totais['Mane']), (2, 1))
        self.assertEqual(totais['sexu_liu'], 'Feto')
        self.assertEqual((totais['Motor'], totais['Kareta']), (2, 1))
        self.assertEqual(totais['jenis_liu'], 'Motor')
        resumu_loron = [r for r in response.context['resumu'] if r['kodigu'] == 'loron'][0]
        self.assertEqual(resumu_loron['total'], 3)


@override_settings(ZONA_PISAH=False)
class DepozituDriverTest(TestCase):
    def setUp(self):
        for naran in ('Admin', 'Staff', 'Driver', 'Kliente', 'Superadmin'):
            Group.objects.get_or_create(name=naran)
        self.admin = User.objects.create_user('adm-dep', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))
        self.kliente = User.objects.create_user('kli-dep', password='x-Kli-12345')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))

    def _driver_ho_depozitu(self, saldo, username='drv-dep', plat='DEP 1'):
        from .depozitu import aumenta_depozitu
        user = User.objects.create_user(username, password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        driver = tb_driver.objects.create(
            user=user, naran_kompletu=username.title(), data_moris='1990-01-01', hela_fatin='Dili',
            email=f'{username}@example.com', numeru_telefone='1', merek_motor='Honda', naran_motor='Beat',
            plat_motor=plat, tipu_sim='A1', foto_driver='driver/foto/x.png', status='aktivu',
            kor='#e6194b', lokasaun_data=None)
        if saldo:
            aumenta_depozitu(driver, saldo)
        return driver

    def test_registu_redirect_ba_deposito_no_bloku(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('driver_foun'), dadus_driver(
            username='foun', email='foun@example.com', plat_motor='FOUN 1', numeru_sim='FOUN-1'))
        driver = tb_driver.objects.get(email='foun@example.com')
        self.assertRedirects(response, reverse('depozitu_tambah', args=[driver.pk]) + '?ba=registu',
                             fetch_redirect_response=False)
        self.assertEqual(driver.depozitu.saldo, 0)
        self.assertTrue(driver.depozitu.bloku)

    def test_hatama_deposito_registu_ba_lista_driver(self):
        self.client.force_login(self.admin)
        driver = self._driver_ho_depozitu(0)
        response = self.client.post(reverse('depozitu_tambah', args=[driver.pk]) + '?ba=registu',
                                    {'montante': '10', 'ba': 'registu'})
        self.assertRedirects(response, reverse('lista_driver'), fetch_redirect_response=False)
        driver.depozitu.refresh_from_db()
        self.assertEqual(driver.depozitu.saldo, 10)
        self.assertFalse(driver.depozitu.bloku)
        self.assertEqual(driver.depozitu.transasaun.count(), 1)

    def test_remata_kurangu_tarifa_bloku_no_loke_fali(self):
        driver = self._driver_ho_depozitu(1)  # $1 de'it
        pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('2.5'), distansia_total_km=Decimal('2.5'),
            tarifa=Decimal('1.50'), status='kaer')
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_remata', args=[pedidu.pk]))
        driver.depozitu.refresh_from_db()
        self.assertEqual(driver.depozitu.saldo, Decimal('-0.50'))
        self.assertTrue(driver.depozitu.bloku)
        # Driver bloku: la bele haree dashboard
        response = self.client.get(reverse('driver_dashboard'))
        self.assertRedirects(response, reverse('driver_bloku'), fetch_redirect_response=False)
        # Admin hatama deposito: loke fali
        self.client.force_login(self.admin)
        self.client.post(reverse('depozitu_tambah', args=[driver.pk]), {'montante': '20'})
        self.client.force_login(driver.user)
        self.assertEqual(self.client.get(reverse('driver_dashboard')).status_code, 200)

    def test_tarifa_la_kurangu_tan_dala_rua(self):
        from .depozitu import kurangu_tarifa
        driver = self._driver_ho_depozitu(10)
        pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('1'), distansia_total_km=Decimal('1'),
            tarifa=Decimal('2.00'), status='remata')
        kurangu_tarifa(pedidu)
        kurangu_tarifa(pedidu)
        driver.depozitu.refresh_from_db()
        self.assertEqual(driver.depozitu.saldo, Decimal('8.00'))

    def test_driver_bele_haree_depozitu_no_bloku(self):
        from .depozitu import garante_depozitu
        driver = self._driver_ho_depozitu(0)  # bloku
        garante_depozitu(driver)  # depozitu saldo 0 = bloku
        pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('3'), distansia_total_km=Decimal('3'),
            tarifa=Decimal('1.80'), status='remata')
        self.client.force_login(driver.user)
        r = self.client.get(reverse('driver_depozitu'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['viajen_n'], 1)
        self.assertTrue(r.context['bloku'])
        self.assertEqual(r.context['viajen_km'], Decimal('3.00'))
        self.assertEqual(self.client.get(reverse('driver_dashboard')).status_code, 302)


@override_settings(ZONA_PISAH=False)
class KarTaksiPilihTest(TestCase):
    def setUp(self):
        from django.utils import timezone
        for naran in ('Kliente', 'Driver'):
            Group.objects.get_or_create(name=naran)
        self.kliente = User.objects.create_user('kli-kar', password='x-Kli-12345')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))
        user = User.objects.create_user('drv-kar', password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        self.driver = tb_driver.objects.create(
            user=user, naran_kompletu='Taksi Teste', data_moris='1990-01-01', hela_fatin='Dili',
            email='drv-kar@example.com', numeru_telefone='1', merek_motor='', naran_motor='',
            plat_motor='TX 1', tipu_sim='A1', foto_driver='driver/foto/x.png', status='aktivu',
            jenis_kendaraan='taksi', merek_kareta='Toyota', kadeira_kareta=4, naran_dono_kareta='Ana',
            foto_kareta='driver/kareta/a.png', kor='#e6194b', latitude=-8.55, longitude=125.57,
            lokasaun_data=timezone.now())
        tb_kareta_taksi.objects.create(
            driver=self.driver, numero=2, merek_kareta='Honda', kadeira=2, plat_kareta='TX 2',
            naran_dono='Bea', dokumentu_kareta='driver/dokumentu_kareta/x.pdf')

    def _post(self, **extra):
        dadus = {'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.60, 'destinu_lng': 125.60,
                 'destinu_deskrisaun': 'Pasar', 'tipu_viajen': 'ba_deit'}
        dadus.update(extra)
        self.client.force_login(self.kliente)
        return self.client.post(reverse('bokin', args=[self.driver.pk]), dadus)

    def test_bokin_rejista_kareta_ne_kliente_hili(self):
        self._post(kareta_numero=2)
        pedidu = tb_pedidu.objects.get()
        self.assertEqual(pedidu.kareta_numero, 2)

    def test_kareta_la_pertence_ba_driver_la_aseita(self):
        self._post(kareta_numero=9)
        self.assertFalse(tb_pedidu.objects.exists())

    def test_mapa_json_iha_foto_kareta_no_jenis(self):
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('mapa_json') + '?semua=1')
        d = [x for x in r.json()['driver'] if x['id'] == self.driver.pk][0]
        self.assertEqual(d['jenis'], 'taksi')
        self.assertIn('kareta/a.png', d['foto_kareta'])

    def test_aluga_tarifa_loron_no_notifikasaun(self):
        with self.settings(TARIFA_ALUGA_LOROM=10):
            self.client.force_login(self.kliente)
            self.client.post(reverse('bokin', args=[self.driver.pk]), {
                'foti_lat': -8.55, 'foti_lng': 125.57, 'tipu_viajen': 'aluga', 'loron_aluga': 3,
                'destinu_lat': -8.60, 'destinu_lng': 125.60,
                'kareta_numero': 1, 'destinu_deskrisaun': ''})
        pedidu = tb_pedidu.objects.get()
        self.assertEqual(pedidu.tipu_viajen, 'aluga')
        self.assertEqual(pedidu.loron_aluga, 3)
        self.assertEqual(pedidu.tarifa, Decimal('30.00'))
        self.assertEqual(pedidu.kareta_numero, 1)
        self.assertTrue(tb_notifikasaun.objects.filter(pedidu=pedidu, mensajem__contains='aluga 3 loron').exists())

    def test_aluga_tenke_hili_destinu(self):
        with self.settings(TARIFA_ALUGA_LOROM=10):
            self._post(tipu_viajen='aluga', loron_aluga=2, kareta_numero=2, destinu_lat='', destinu_lng='')
        self.assertFalse(tb_pedidu.objects.exists())

    def test_menu_bokin_no_aluga_hatudu_opsaun_rasik(self):
        self.client.force_login(self.kliente)
        url = reverse('driver_detail', args=[self.driver.pk])
        r = self.client.get(url + '?kareta=1&tipu=ba_deit')
        self.assertContains(r, 'id="tv-fila"')
        self.assertNotContains(r, 'id="tv-aluga"')
        r = self.client.get(url + '?kareta=1&tipu=aluga')
        self.assertContains(r, 'id="tv-aluga"')
        self.assertContains(r, 'id="loron-aluga"')
        self.assertNotContains(r, 'id="tv-fila"')

    def test_kareta_husi_mapa_to_detalle(self):
        self.client.force_login(self.kliente)
        d = self.client.get(reverse('mapa_json') + '?semua=1').json()['driver'][0]
        self.assertEqual([k['plat'] for k in d['kareta']], ['TX 1', 'TX 2'])
        url = reverse('driver_detail', args=[self.driver.pk])
        self.assertEqual(self.client.get(url + '?kareta=2').context['kareta_hili'], 2)
        self.assertEqual(self.client.get(url + '?kareta=abc').context['kareta_hili'], 1)

    def test_notifikasaun_kareta_hili_no_kansela(self):
        self._post(kareta_numero=2)
        pedidu = tb_pedidu.objects.get()
        self.assertIn('TX 2', tb_notifikasaun.objects.get().mensajem)
        self.client.post(reverse('pedidu_kansela', args=[pedidu.pk]))
        notif = tb_notifikasaun.objects.filter(driver=self.driver).first()
        self.assertIn('kansela', notif.mensajem)
        self.client.force_login(self.driver.user)
        self.assertTrue(self.client.get(reverse('driver_pedidu_json')).json()['notif']['kansela'])
        self.assertContains(self.client.get(reverse('driver_dashboard')), notif.mensajem)

    def test_kliente_haree_foto_kareta_la_haree_dokumentu(self):
        from Main.zona import MEDIA_KLIEN
        self.assertTrue('driver/kareta/a.png'.startswith(MEDIA_KLIEN))
        self.assertFalse('driver/dokumentu_kareta/x.pdf'.startswith(MEDIA_KLIEN))

    def test_aluga_ditolak_bainhira_tarifa_seidauk_hatama(self):
        with self.settings(TARIFA_ALUGA_LOROM=0):
            self.client.force_login(self.kliente)
            self.client.post(reverse('bokin', args=[self.driver.pk]), {
                'foti_lat': -8.55, 'foti_lng': 125.57, 'tipu_viajen': 'aluga', 'loron_aluga': 2})
        self.assertFalse(tb_pedidu.objects.exists())


class DashboardSimplesTest(KarTaksiPilihTest):
    def test_butaun_online_offline(self):
        self.client.force_login(self.driver.user)
        r = self.client.get(reverse('driver_dashboard'))
        self.assertContains(r, 'butaun-online on')
        self.client.post(reverse('driver_status'), {'status': 'la_aktivu', 'deskrisaun_halangan': ''})
        self.driver.refresh_from_db()
        self.assertEqual(self.driver.status, 'la_aktivu')
        self.assertContains(self.client.get(reverse('driver_dashboard')), 'OFFLINE')

    def test_kartaun_pedidu_ho_butaun_kaer(self):
        self._post(kareta_numero=1)
        self.client.force_login(self.driver.user)
        self.client.post(reverse('pedidu_simu', args=[tb_pedidu.objects.get().pk]))
        r = self.client.get(reverse('driver_dashboard'))
        self.assertContains(r, 'kartaun-pedidu borda-simu')
        self.assertContains(r, reverse('pedidu_kaer', args=[tb_pedidu.objects.get().pk]))

    def test_kliente_haree_passu_viajen(self):
        self._post(kareta_numero=1)
        r = self.client.get(reverse('pedidu_detail', args=[tb_pedidu.objects.get().pk]))
        self.assertContains(r, 'passu agora')


class TarifaAlugaTest(KarTaksiPilihTest):
    def test_admin_determina_folin_no_total_kalkula_fali(self):
        admin = User.objects.create_user('adm-t', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        self.client.post(reverse('tarifa_aluga'), {'aluga_loron': '25.50'})
        r = self.client.get(reverse('tarifa_aluga'))
        self.assertContains(r, '$102.00')            # 4 loron
        with self.settings(TARIFA_ALUGA_LOROM=0):    # folin admin mak uza, la'ós .env
            self._post(tipu_viajen='aluga', loron_aluga=3, kareta_numero=1)
        self.assertEqual(tb_pedidu.objects.get().tarifa, Decimal('76.50'))

    def test_kliente_la_bele_troka_folin(self):
        self.client.force_login(self.kliente)
        self.assertNotEqual(self.client.post(reverse('tarifa_aluga'), {'aluga_loron': '1'}).status_code, 302)
        from Ojek.models import tb_tarifa
        self.assertFalse(tb_tarifa.objects.exists())

