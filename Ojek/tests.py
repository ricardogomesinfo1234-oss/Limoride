import io
import json
import shutil
import tempfile
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import tb_driver, tb_kareta_taksi, tb_komisaun, tb_pedidu, tb_notifikasaun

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
        # Staff kaer munisípiu Dili (driver tes hotu iha Dili)
        from .models import tb_staff_munisipiu
        tb_staff_munisipiu.objects.create(user=self.staff, munisipiu_id=_lokasaun_ids()['municipiu'])
        self.super = User.objects.create_user('sup', password='x-Sup-12345', is_superuser=True, is_staff=True)
        self.super.groups.add(Group.objects.get(name='Superadmin'))
        self.kliente = User.objects.create_user('ana', password='x-Kli-12345', first_name='Ana')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))

    def _driver(self, username='budi', plat='DILI 1', sim='S1', lat=-8.55, lng=125.57, status='aktivu'):
        user = User.objects.create_user(username, password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        return tb_driver.objects.create(troka_password=False, municipiu_id=_lokasaun_ids()['municipiu'],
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
        # Pendaftaran publik sudah dihapus; Staff (munisípiu Dili) rejistu driver ativu kedas
        self.client.logout()
        self.assertEqual(self.client.post(reverse('driver_foun'), dadus_driver()).status_code, 302)  # ke login
        self.assertFalse(tb_driver.objects.exists())
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse('driver_foun'), dadus_driver(username='stf', email='s@example.com', plat_motor='S 1', numeru_sim='S-1')).status_code, 302)
        d0 = tb_driver.objects.get()
        self.assertTrue(d0.user.is_active)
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
        # Driver hein aprova (antigu) -> notifikasaun ba Superadmin, Admin no Staff munisípiu ne'e
        from account.models import tb_notifikasaun_staff
        from .models import tb_munisipiu
        driver = self._driver(username='drvx')
        driver.user.is_active = False
        driver.user.save()
        tb_notifikasaun_staff.objects.create(jenis='driver', driver_id=driver.pk, naran='Stf', email='s@example.com')
        baucau = self._driver(username='bcu', plat='BCU 1', sim='B1')
        baucau.municipiu = tb_munisipiu.objects.get_or_create(nome='Baucau')[0]
        baucau.save()
        tb_notifikasaun_staff.objects.create(jenis='driver', driver_id=baucau.pk, naran='Bcu', email='b@example.com')
        self.client.force_login(self.staff)
        j = self.client.get(reverse('notifikasaun_staff_json')).json()
        self.assertEqual((j['n'], j['lista'][0]['email']), (1, 's@example.com'))     # Baucau la mosu
        tb_notifikasaun_staff.objects.filter(driver_id=baucau.pk).delete()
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
        # Driver hein aprova (la ativu). Admin aprova -> status Aktivu automátiku
        self.client.force_login(self.staff)
        self.client.post(reverse('driver_foun'), dadus_driver(
            username='stf', email='s@example.com', plat_motor='S 1', numeru_sim='S-1'))
        driver = tb_driver.objects.get()
        driver.user.is_active = False
        driver.user.save()
        driver.status = 'la_aktivu'
        driver.save()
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
        # Driver bokin ona: kliente la simu koordenada (pontu la iha mapa, lista de'it); staff haree nafatin
        self.assertEqual((j['lat'], j['lng'], j['area']), (None, None, None))
        self.client.force_login(self.staff)
        self.assertEqual(peta()[0]['lat'], -8.55)
        self.client.force_login(self.kliente)
        outru = User.objects.create_user('beto', password='x-Bet-12345')
        outru.groups.add(Group.objects.get(name='Kliente'))
        self.client.force_login(outru)
        self.client.post(reverse('bokin', args=[driver.pk]), {
            'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.6, 'destinu_lng': 125.6,
            'destinu_deskrisaun': 'X', 'tipu_viajen': 'ba_deit'})
        self.assertEqual(tb_pedidu.objects.count(), 1)
        # Driver simu (antar) = nafatin KUNING; remata = fila HIJAU
        pedidu = tb_pedidu.objects.get()
        tb_driver.objects.filter(pk=driver.pk).update(troka_password=False)   # driver troka ona password admin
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
        self.assertContains(r, 'TARIFA_OJEK')
        # Pesanan husi formuláriu mapa (hanesan formuláriu painel) hatama pedidu kedas
        r = self.client.post(reverse('bokin', args=[driver.pk]), {
            'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.60, 'destinu_lng': 125.60,
            'destinu_deskrisaun': 'Pasar', 'tipu_viajen': 'ba_fila'})
        pedidu = tb_pedidu.objects.get()
        self.assertRedirects(r, reverse('pedidu_detail', args=[pedidu.pk]), fetch_redirect_response=False)
        self.assertEqual(pedidu.tipu_viajen, 'ba_deit')   # 'Ba no Fila' hasai ona: sempre Ba de'it

    def test_hapus_driver_hanya_superadmin_admin_ho_konta_no_viajen(self):
        driver = self._driver()
        self._bokin(driver)                      # iha pedidu ida
        self.assertEqual(tb_pedidu.objects.count(), 1)
        user_id = driver.user_id
        # Staff munisípiu seluk (Baucau) la bele hamoos no la haree driver Dili
        from .models import tb_munisipiu, tb_staff_munisipiu
        staff_bcu = User.objects.create_user('stf-bcu', password='x-Stf-12345')
        staff_bcu.groups.add(Group.objects.get(name='Staff'))
        tb_staff_munisipiu.objects.create(user=staff_bcu, munisipiu=tb_munisipiu.objects.get_or_create(nome='Baucau')[0])
        self.client.force_login(staff_bcu)
        self.assertEqual(self.client.post(reverse('driver_hapus', args=[driver.pk])).status_code, 404)
        self.assertTrue(tb_driver.objects.filter(pk=driver.pk).exists())
        self.assertNotContains(self.client.get(reverse('lista_driver')), reverse('driver_hapus', args=[driver.pk]))
        # Staff Dili: haree butaun hamoos
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('lista_driver')), reverse('driver_hapus', args=[driver.pk]))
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
        tb_driver.objects.filter(pk=driver.pk).update(troka_password=False)   # driver troka ona password admin
        self.client.force_login(driver.user)
        self.client.post(reverse('driver_lokasaun'), '{"lat": -8.5601, "lng": 125.5302}', content_type='application/json')
        self.client.force_login(self.kliente)
        d = [x for x in self.client.get(reverse('mapa_json') + '?semua=1').json()['driver'] if x['id'] == driver.pk][0]
        self.assertEqual((d['lat'], d['lng'], d['area']), (-8.5601, 125.5302, None))

    def test_rota_osrm_leaflet_routing_machine_iha_peta_kliente_driver_no_pedidu(self):
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        # Layout karga Leaflet Routing Machine husi static lokal (la depende CDN); peta kliente uza RotaOSRM
        r = self.client.get(reverse('home'))
        self.assertContains(r, 'vendor/leaflet-routing-machine/3.2.12/leaflet-routing-machine.min.js')
        self.assertContains(r, 'vendor/leaflet-routing-machine/3.2.12/leaflet-routing-machine.css')
        self.assertNotContains(r, 'cdnjs.cloudflare.com')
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
        self.assertRedirects(self._simu(driver, pedidu), reverse('driver_mapa'),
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
        self.assertEqual(float(p.tarifa), 1.50)            # tabela motor: 1 km = $1.50 (minimu)
        p.delete()
        driver.status = 'aktivu'; driver.save(update_fields=['status'])   # ojek ativu fila (order remata)
        self._bokin(driver, destinu_lat=-8.65, destinu_lng=125.57)  # ~11 km
        p = tb_pedidu.objects.get()
        self.assertGreater(float(p.distansia_km), 10)
        import math
        n = math.ceil(float(p.distansia_km))                # km la tomak sa'e (ex. 11.1 km = 12 km)
        self.assertAlmostEqual(float(p.tarifa), 3.50 + 0.50 * (n - 5), places=2)   # 5 km $3.50, depois +$0.50/km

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
        self.client.post(reverse('pedidu_kansela', args=[p.pk]))           # la hili razaun: la kansela
        p.refresh_from_db()
        self.assertEqual(p.status, 'pendente')
        self.client.post(reverse('pedidu_kansela', args=[p.pk]), {'kansela_razaun': 'muda_planu'})
        p.refresh_from_db()
        self.assertEqual((p.status, p.kansela_husi, p.kansela_razaun), ('kansela', 'kliente', 'muda_planu'))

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
                         {'n': 0, 'baru': 0, 'notif': None, 'pendente': 0, 'ikus': None, 'aktivu': None,
                          'chat': 0, 'chat_url': None})
        # Bunyi pedidu foun: banner ativa bunyi, alerta no kolum ne'ebé atualiza ho JS (la reload)
        for xave in ('id="alerta-pedidu"', 'id="kolom-order"', 'periksaPedidu', "soruBip(1, 'pedidu')",
                     'id="btn-voz"', 'new NavVoz', 'new PanahNav'):
            self.assertContains(r, xave)
        self.assertNotContains(r, 'id="soru-kaixa"')     # kaixa bunyi la hatudu ona iha dashboard

    def test_kliente_bokin_notifikasaun_bunyi_otomatis_simu(self):
        driver = self._driver()
        self._bokin(driver)                      # kliente bokin -> pendente, driver simu ka rejeita
        pedidu = tb_pedidu.objects.get()
        self.client.force_login(driver.user)
        j = self.client.get(reverse('driver_pedidu_json')).json()
        self.assertEqual((j['pendente'], j['ikus']['id'], j['n']), (1, pedidu.pk, 1))   # alerta Simu/Rejeita
        self.assertEqual(j['baru'], 1)           # notifikasaun foun = bunyi + alerta
        # Rota ba fatin kliente hatudu kedas bainhira notifikasaun tama (molok simu)
        self.assertEqual((j['aktivu']['id'], j['aktivu']['status'], j['aktivu']['foti']), (pedidu.pk, 'pendente', [-8.55, 125.57]))
        r = self.client.get(reverse('driver_dashboard'))
        for xave in ('id="alerta-simu"', 'id="alerta-rejeita"', reverse('pedidu_simu', args=[0])):
            self.assertContains(r, xave)
        # Driver klik Simu -> bunyi para (notifikasaun lee ona), pedidu la'o
        self._simu(driver, pedidu)
        j = self.client.get(reverse('driver_pedidu_json')).json()
        self.assertEqual((j['baru'], j['notif'], j['pendente']), (0, None, 0))
        self.assertEqual((j['aktivu']['id'], j['aktivu']['status']), (pedidu.pk, 'simu'))

    def test_notifikasaun_driver_iha_pajina_hotu(self):
        # Driver iha pájina seluk (lista pedidu, chat, nada...): Layout koko pedidu foun no hatudu toast + bunyi
        driver = self._driver()
        self.client.force_login(driver.user)
        r = self.client.get(reverse('lista_pedidu'))
        self.assertContains(r, 'periksaDriver')
        self.assertContains(r, reverse('driver_pedidu_json'))
        # Dashboard no mapa driver iha alerta rasik: Layout la koko dala rua
        for naran in ('driver_dashboard', 'driver_mapa'):
            self.assertNotContains(self.client.get(reverse(naran)), 'periksaDriver')

    def test_pedidu_kartaun_klaran_no_butaun_fila(self):
        # Pedidu foun iha pajina seluk: kartaun iha klaran ekran; pajina lista iha butaun Fila (←)
        driver = self._driver()
        self.client.force_login(driver.user)
        r = self.client.get(reverse('lista_pedidu'))
        self.assertContains(r, 'kartaun-pedidu-klaran')
        self.assertNotContains(r, 'left:12px;right:12px;bottom:16px')
        self.assertContains(r, 'butaun-fila-pajina')
        self.assertContains(r, 'data-pajina="lista_pedidu"')
        self.assertContains(self.client.get(reverse('driver_dashboard')), 'data-pajina="driver_dashboard"')

    def test_driver_tenke_troka_password_molok_uza_menu(self):
        driver = self._driver()
        tb_driver.objects.filter(pk=driver.pk).update(troka_password=True)   # password husi admin
        self.client.force_login(driver.user)
        # Pájina hotu redirect ba troka password; JSON simu 403
        for naran in ('driver_dashboard', 'driver_mapa', 'lista_pedidu', 'chat_lista'):
            self.assertRedirects(self.client.get(reverse(naran)), reverse('troka_password'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('driver_pedidu_json')).status_code, 403)
        # Pájina troka password: avizu, menu la ativu (body class), la iha butaun Fila
        r = self.client.get(reverse('troka_password'))
        self.assertContains(r, 'tenke-troka-pw')
        self.assertContains(r, 'fa-lock')
        # Troka password -> dashboard, menu ativu fali
        r = self.client.post(reverse('troka_password'), {
            'old_password': 'x-Drv-12345', 'new_password1': 'Foun-Pass-2026x', 'new_password2': 'Foun-Pass-2026x'})
        self.assertRedirects(r, reverse('driver_dashboard'), fetch_redirect_response=False)
        driver.refresh_from_db()
        self.assertFalse(driver.troka_password)
        r = self.client.get(reverse('driver_dashboard'))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'tenke-troka-pw')
        # Admin reset password -> driver tenke troka fali
        self.client.force_login(self.admin)
        self.client.post(reverse('driver_reset_password', args=[driver.pk]))
        driver.refresh_from_db()
        self.assertTrue(driver.troka_password)

    def test_aksi_status_hotu_iha_mapa_driver(self):
        # Kaer, Remata, Halangan, Multa: butaun iha mapa driver; depois aksi fila ba mapa (la ba detalle)
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self._simu(driver, pedidu)
        r = self.client.get(reverse('driver_mapa'))
        for xave in ('id="form-kaer"', 'id="form-remata"', 'id="aksi-halangan"', 'id="form-multa"', 'name="fila" value="mapa"'):
            self.assertContains(r, xave)
        r = self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]), {'fila': 'mapa'})
        self.assertRedirects(r, reverse('driver_mapa'), fetch_redirect_response=False)
        r = self.client.post(reverse('pedidu_remata', args=[pedidu.pk]), {'fila': 'mapa'})
        self.assertRedirects(r, reverse('driver_mapa'), fetch_redirect_response=False)
        pedidu.refresh_from_db()
        self.assertEqual(pedidu.status, 'remata')
        # La husi mapa: hanesan uluk (detalle / dashboard)
        self._bokin(driver)
        p2 = tb_pedidu.objects.exclude(pk=pedidu.pk).get()
        self._simu(driver, p2)
        self.assertRedirects(self.client.post(reverse('pedidu_kaer', args=[p2.pk])),
                             reverse('pedidu_detail', args=[p2.pk]), fetch_redirect_response=False)

    def test_butaun_chat_iha_mapa_driver_automatiku(self):
        # Pendente: seidauk iha chat; depois simu: JSON fó link chat + mensajem foun husi kliente (badge)
        from .models import tb_mensajem
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self.client.force_login(driver.user)
        self.assertContains(self.client.get(reverse('driver_mapa')), 'id="aktivu-chat"')
        self.assertIsNone(self.client.get(reverse('driver_pedidu_json')).json()['aktivu']['chat'])
        self._simu(driver, pedidu)
        tb_mensajem.objects.create(pedidu=pedidu, husi='kliente', teks='Hau hein ona')
        a = self.client.get(reverse('driver_pedidu_json')).json()['aktivu']
        self.assertEqual((a['chat'], a['chat_foun']), (reverse('chat_pajina', args=[pedidu.pk]), 1))

    def test_notifikasaun_pedidu_hatudu_distansia_ba_kliente(self):
        # Notifikasaun pedidu: distansia driver -> kliente (foti uluk) + viajen kliente -> destinu
        driver = self._driver(lat=-8.55, lng=125.58)      # foti (-8.55, 125.57): ~1.1 km
        self._bokin(driver)
        self.client.force_login(driver.user)
        teks = self.client.get(reverse('driver_pedidu_json')).json()['ikus']['teks']
        self.assertTrue(teks.startswith('Ba kliente 1.1 km · Viajen '), teks)
        # Mapa driver: rota kliente -> destinu la hein GPS driver
        r = self.client.get(reverse('driver_mapa'))
        self.assertContains(r, "fit: !posIkus")

    def test_rankin_bintang_tinan_ida_no_reset_tinan_foun(self):
        from django.utils import timezone
        from .rankin import bintang, rankin_driver, rankin_kliente, total_driver, total_kliente
        self.assertEqual([bintang(n) for n in (0, 1, 9, 10, 30, 59, 60, 100, 500)], [0, 1, 1, 2, 3, 3, 4, 5, 5])
        driver = self._driver()
        agora = timezone.now()
        for i in range(12):
            tb_pedidu.objects.create(
                kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
                destinu_lng=125.6, distansia_km=1, distansia_total_km=1, tarifa=1, status='remata', data_remata=agora)
        # Viajen tinan kotuk la konta (tinan foun = hahú fali husi zero)
        tb_pedidu.objects.filter(pk__in=list(tb_pedidu.objects.values_list('pk', flat=True)[:2])).update(
            data_remata=agora.replace(year=agora.year - 1))
        self.assertEqual((total_driver(driver), total_kliente(self.kliente)), (10, 10))
        self.assertEqual(rankin_driver(agora.year)[0]['bintang'], 2)
        self.assertEqual(rankin_kliente(agora.year - 1)[0]['n'], 2)
        # Driver: bintang okos foto; kliente: bintang okos naran (header)
        self.client.force_login(driver.user)
        self.assertContains(self.client.get(reverse('driver_dashboard')), f'10 viajen iha {agora.year}')
        self.client.force_login(self.kliente)
        self.assertContains(self.client.get(reverse('lista_pedidu')), f'10 viajen iha {agora.year}')
        r = self.client.get(reverse('home'))      # mapa kliente: naran + bintang
        self.assertContains(r, 'class="kliente-rankin"')
        # Folin ba destinu tuir distansia (molok bokin): kaixa + teks tradus + imajen kategoria
        self.assertContains(r, 'id="folin-destinu"')
        self.assertContains(r, 'data-folin-destinu="Folin ba destinu"')
        self.assertContains(r, 'img/kendaraan/motor_boot.png')
        self.assertContains(r, f'10 viajen iha {agora.year}')
        # Admin: pájina rankin (driver no kliente) tuir tinan
        admin = User.objects.create_user('adm-r', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        r = self.client.get(reverse('rankin'))
        self.assertContains(r, driver.naran_kompletu)
        self.assertContains(r, reverse('kliente_detail', args=[self.kliente.pk]))
        self.assertEqual(r.context['rankin_driver'][0]['n'], 10)
        r = self.client.get(reverse('rankin') + f'?tinan={agora.year - 1}')
        self.assertEqual(r.context['rankin_kliente'][0]['n'], 2)
        # Kliente la bele haree pájina rankin admin
        self.client.force_login(self.kliente)
        self.assertNotEqual(self.client.get(reverse('rankin')).status_code, 200)

    def test_mapa_kliente_driver_besik_otomatiku_no_hamoos_fatin(self):
        # Mapa kliente: butaun Driver Besik (lista) + Buka Otomatiku + Hamoos fatin destinu
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('home'))
        for xave in ('id="btn-driver-besik"', 'id="btn-buka-otomatiku"', 'id="lista-besik"',
                     'data-hamoos-destinu', 'function hamoosDestinu()', 'function bukaOtomatiku()'):
            self.assertContains(r, xave)
        # Buka otomatiku: driver besik liu hatudu iha modal (iha oin) + bunyi
        for xave in ('id="modal-otomatiku"', 'id="oto-hili"', 'id="oto-seluk"', "$('#modal-otomatiku').modal('show')", "soruBip(2, 'pedidu')"):
            self.assertContains(r, xave)
        # Modal la loke rasik bainhira loke dashboard: kliente tenke klik butaun Buka Otomátiku
        self.assertNotContains(r, 'otoAutoOna')
        self.assertContains(r, "getElementById('btn-buka-otomatiku').addEventListener('click', bukaOtomatiku)")
        self.assertContains(r, 'mapaPenuh(true)')

    def test_mapa_kliente_no_driver_la_o_hamutuk_bainhira_kaer(self):
        # Pasajeiru kaer ona: pontu kliente sa'e ba kendaraan (la'o hamutuk) iha mapa kliente no driver; mapa tuir kendaraan
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self._simu(driver, pedidu)
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('pedidu_detail', args=[pedidu.pk]))
        for xave in ('markaKliente.setIcon(ikonaKlienteTula())', 'markaKliente.setLatLng(ojek)', 'tuirKendaraan(mapa, ojek)'):
            self.assertContains(r, xave)
        self.client.force_login(driver.user)
        self.assertContains(self.client.get(reverse('driver_mapa')), 'markaFoti.setLatLng(posIkus)')
        self.assertContains(self.client.get(reverse('driver_dashboard')), 'markaFoti.setLatLng(pos)')

    def test_notifikasaun_fcm_aplikasaun_flutter(self):
        # Telemovel rejistu token FCM; pedidu foun -> driver (toka, hela iha ekran), chat -> kliente,
        # status simu -> kliente; toka fali kada segundu 20 bainhira driver seidauk simu
        from account.models import tb_device
        from .models import tb_mensajem
        from Main.push import mensajem_fcm
        driver = self._driver()
        tb_device.objects.create(user=self.kliente, token='tok-kliente', app='kliente')
        tb_device.objects.create(user=driver.user, token='tok-driver', app='driver')
        haruka = []
        with mock.patch('Main.push.push_ativu', return_value=True), \
                mock.patch('Main.push._haruka', side_effect=lambda *a: haruka.append(a)):
            with self.captureOnCommitCallbacks(execute=True):
                self._bokin(driver)
            pedidu = tb_pedidu.objects.get()
            from django.core.cache import cache
            cache.delete(f'push_toka:{pedidu.pk}')
            self.client.force_login(self.kliente)
            with mock.patch('time.time', return_value=1000.0):
                self.client.get(reverse('pedidu_kliente_json'))
            toka = len([a for a in haruka if a[1].startswith('🚖')])
            with mock.patch('time.time', return_value=1025.0):
                with self.captureOnCommitCallbacks(execute=True):
                    self.client.get(reverse('pedidu_kliente_json'))
            self.assertEqual(len([a for a in haruka if a[1].startswith('🚖')]), toka + 1)
            with self.captureOnCommitCallbacks(execute=True):
                tb_mensajem.objects.create(pedidu=pedidu, husi='driver', teks='Hau mai ona')
            with self.captureOnCommitCallbacks(execute=True):
                self._simu(driver, pedidu)
        # args: (devices, titulu, teks, tag, dadus, penting, kanal, som)
        rezumu = [(a[0][0]['token'], a[1], a[4].get('tipu'), a[5]) for a in haruka]
        kanal = {a[1]: (a[6], a[7]) for a in haruka}
        naran = self.kliente.get_full_name() or self.kliente.first_name or self.kliente.username
        self.assertIn(('tok-driver', f'🚖 Pedidu foun · {naran}', 'pedidu_foun', True), rezumu)
        self.assertIn(('tok-kliente', f'Mensajem foun · {driver.naran_kompletu}', 'chat', False), rezumu)
        self.assertIn(('tok-kliente', 'Driver simu ona', 'pedidu', False), rezumu)
        pedidu_haruka = [a for a in haruka if a[1].startswith('🚖')][0]
        self.assertTrue(pedidu_haruka[2].startswith('Ba: '))
        self.assertEqual(pedidu_haruka[4]['pedidu_id'], pedidu.pk)
        # Nada tuir hili uza-na'in (default: pedidu klasiku, chat sinu)
        self.assertEqual(kanal[pedidu_haruka[1]], ('pedidu_klasiku', 'pedidu_klasiku'))
        self.assertEqual(kanal[f'Mensajem foun · {driver.naran_kompletu}'], ('chat_sinu', 'nada_sinu'))
        from account.models import tb_nada
        from Main.push import kanal_nada
        tb_nada.objects.update_or_create(user=driver.user, defaults={'nada_pedidu': 'la_iha', 'nada_chat': 'alarme'})
        self.assertEqual(kanal_nada(driver.user, 'pedidu', True), ('pedidu_la_iha', None))
        self.assertEqual(kanal_nada(driver.user, 'chat', False), ('chat_alarme', 'nada_alarme'))
        m = mensajem_fcm('t', 'T', 'x', 'pedidu', {'pedidu_id': 5}, True, 'pedidu_marimba', 'pedidu_marimba')['message']
        self.assertEqual(m['android']['notification']['channel_id'], 'pedidu_marimba')
        self.assertEqual(m['android']['notification']['sound'], 'pedidu_marimba')
        self.assertEqual(m['apns']['payload']['aps']['sound'], 'pedidu_marimba.wav')
        self.assertEqual(m['data']['pedidu_id'], '5')
        m = mensajem_fcm('t', 'T', 'x', 'pedidu', {}, True, 'pedidu_la_iha', None)['message']
        self.assertNotIn('sound', m['android']['notification'])
        # Token la validu (aplikasaun desinstala): hamoos
        from Main.push import _haruka
        resposta = mock.Mock(status_code=404, text='UNREGISTERED')
        with mock.patch('Main.push._token_google', return_value='x'), mock.patch('requests.post', return_value=resposta):
            _haruka([{'token': 'tok-driver'}], 'T', 'x', 'pedidu', {}, False)
        self.assertFalse(tb_device.objects.filter(token='tok-driver').exists())
        # Klik notifikasaun molok login (painel web): login, depois ba direta pájina
        self.client.logout()
        with self.settings(ZONA_PISAH=True, ZONA_FIXU='painel'):
            r = self.client.get(reverse('driver_mapa'))
        self.assertEqual(r['Location'], reverse('login') + '?next=%2Fdriver%2Fmapa%2F')

    def test_driver_to_o_fatin_foti_no_voz_navigasaun(self):
        # GPS driver besik fatin foti (<= 50 m) bainhira simu: status "to'o ona" + notifikasaun kliente (dala ida)
        import json as _json
        driver = self._driver(lat=-8.56, lng=125.58)
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self._simu(driver, pedidu)
        haruka = []
        with mock.patch('Ojek.views.haruka_push', side_effect=lambda *a, **k: haruka.append(a)):
            self.client.force_login(driver.user)
            self.client.post(reverse('driver_lokasaun'), _json.dumps({'lat': -8.56, 'lng': 125.58}), content_type='application/json')
            pedidu.refresh_from_db()
            self.assertIsNone(pedidu.data_to_o)                       # dook hela
            self.client.post(reverse('driver_lokasaun'), _json.dumps({'lat': -8.5502, 'lng': 125.5701}),
                             content_type='application/json')            # ~25 m husi fatin foti
            pedidu.refresh_from_db()
            self.assertIsNotNone(pedidu.data_to_o)
            self.client.post(reverse('driver_lokasaun'), _json.dumps({'lat': -8.5501, 'lng': 125.5701}),
                             content_type='application/json')
        self.assertEqual(len(haruka), 1)                                  # notifikasaun dala ida de'it
        self.assertEqual(haruka[0][0], self.kliente)
        self.assertTrue(self.client.get(reverse('driver_pedidu_json')).json()['aktivu']['to_o'])
        r = self.client.get(reverse('driver_mapa'))
        for xave in ('id="btn-voz"', 'id="voz-teks"', 'id="aktivu-to-o"', 'navVoz.rota(route', 'navVoz.pozisaun(posIkus)'):
            self.assertContains(r, xave)
        self.client.force_login(self.kliente)
        self.assertTrue(self.client.get(reverse('pedidu_json', args=[pedidu.pk])).json()['to_o'])
        r = self.client.get(reverse('pedidu_detail', args=[pedidu.pk]))
        self.assertContains(r, 'id="to-o"')
        self.assertNotContains(r, 'id="to-o" style="font-size:1.1rem;" hidden')
        # Depois kaer: status "to'o" la hatudu tan (ba destinu)
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]))
        self.client.force_login(self.kliente)
        self.assertFalse(self.client.get(reverse('pedidu_json', args=[pedidu.pk])).json()['to_o'])

    def test_motor_boot_kiik_tarifa_la_hanesan(self):
        # Superadmin/Admin hili Motor Boot / Motor Kiik iha formuláriu driver; tarifa KM kada kategoria (Boot, Kiik, Kareta)
        from decimal import Decimal as D
        from .distansia import kalkula_tarifa
        from .models import tb_tarifa_km
        self.client.force_login(self.admin)
        r = self.client.get(reverse('tarifa_km'))
        for jenis in ('ojek_boot', 'ojek'):
            self.assertContains(r, f'data-jenis="{jenis}"')
        self.assertNotContains(r, 'data-jenis="taksi"')     # Kareta: menu Tarifa Kareta
        r = self.client.post(reverse('tarifa_km'), {
            'ojek_boot-modu': 'manual', 'ojek_boot-folin': ['1.00', '1.50', '2.00'], 'ojek_boot-aumenta': '0.50',
            'ojek-modu': 'manual', 'ojek-folin': ['0.50', '0.75'], 'ojek-aumenta': '0.25',
        })
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        self.assertEqual(list(tb_tarifa_km.objects.filter(jenis_kendaraan='ojek_boot').values_list('folin', flat=True)),
                         [D('1.00'), D('1.50'), D('2.00')])
        self.assertEqual(kalkula_tarifa(2, 'ba_deit', 'ojek_boot')[1], D('1.50'))
        self.assertEqual(kalkula_tarifa(2, 'ba_deit', 'ojek')[1], D('0.75'))
        self.assertEqual(kalkula_tarifa(4, 'ba_deit', 'ojek_boot')[1], D('2.50'))     # 3 km $2.00 + $0.50
        # Bokin driver Motor Boot: tarifa tuir tabela Motor Boot
        driver = self._driver()
        driver.tipu_motor = 'boot'
        driver.save()
        self.assertEqual(driver.kategoria, 'ojek_boot')
        with mock.patch('Ojek.views.kalkula_distansia_dalan_km', return_value=2.0):
            self._bokin(driver)
        self.assertEqual(tb_pedidu.objects.get().tarifa, D('1.50'))
        # Formuláriu driver: tipu motor mosu; Staff la bele troka (disabled)
        self.client.force_login(self.admin)
        r = self.client.get(reverse('driver_edit', args=[driver.pk]))
        self.assertContains(r, 'name="tipu_motor"')
        self.assertNotContains(r, 'name="tipu_motor" value="boot" disabled')
        self.client.force_login(self.staff)
        r = self.client.get(reverse('driver_foun'))
        self.assertContains(r, 'disabled')
        # Mapa kliente: hili kategoria Motor Boot / Motor Kiik / Kareta
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('home'))
        for xave in ('data-kategoria="ojek_boot"', 'data-kategoria="ojek"', 'data-kategoria="taksi"', 'var TARIFA_BOOT'):
            self.assertContains(r, xave)
        self.assertEqual(self.client.get(reverse('mapa_json') + '?semua=1').json()['driver'][0]['kategoria'], 'ojek_boot')

    def test_owner_dashboard_rezumu_ohin(self):
        # Owner: login painel -> dashboard rezumu (online, viajen, pedidu, kliente foun, rendimentu, rekap)
        from django.utils import timezone
        driver = self._driver()
        agora = timezone.now()
        komun = dict(kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
                     destinu_lng=125.6, distansia_km=1, distansia_total_km=1)
        tb_pedidu.objects.create(tarifa=Decimal('1.50'), status='remata', data_remata=agora, **komun)
        tb_pedidu.objects.create(tarifa=Decimal('2.00'), status='remata', data_remata=agora, **komun)
        tb_pedidu.objects.create(tarifa=Decimal('3.00'), status='kaer', **komun)
        owner = User.objects.create_user('owner1', password='x-Own-12345')
        owner.groups.add(Group.objects.get_or_create(name='Owner')[0])
        self.client.force_login(owner)
        self.assertRedirects(self.client.get(reverse('home'), HTTP_X_ZONA='painel'),
                             reverse('owner_dashboard'), fetch_redirect_response=False)
        r = self.client.get(reverse('owner_dashboard'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['total_tarifa'], Decimal('3.50'))
        self.assertEqual(r.context['konta']['total'], 3)
        self.assertEqual(len(r.context['viajen_lao']), 1)
        self.assertEqual(r.context['top_driver_ohin'][0]['n'], 2)
        self.assertIn(self.kliente, r.context['kliente_foun'])
        self.assertContains(r, driver.naran_kompletu)
        # Owner: menu hotu hanesan Admin (Sistema/Log/Django admin = Superadmin de'it)
        for naran in ('owner_dashboard', 'mapa_admin', 'lista_driver', 'driver_foun', 'depozitu_lista',
                      'tarifa_km', 'lista_konta', 'lista_kliente', 'relatoriu'):
            self.assertContains(r, reverse(naran))
        self.assertNotContains(r, reverse('lista_log'))
        for naran in ('lista_driver', 'tarifa_km', 'depozitu_lista', 'relatoriu', 'lista_kliente'):
            self.assertEqual(self.client.get(reverse(naran)).status_code, 200, naran)
        self.assertNotEqual(self.client.get(reverse('lista_log')).status_code, 200)
        # Staff no kliente la bele tama dashboard owner
        staff = User.objects.create_user('stf-o', password='x-Stf-12345')
        staff.groups.add(Group.objects.get_or_create(name='Staff')[0])
        self.client.force_login(staff)
        self.assertNotEqual(self.client.get(reverse('owner_dashboard')).status_code, 200)
        self.client.force_login(self.kliente)
        self.assertNotEqual(self.client.get(reverse('owner_dashboard')).status_code, 200)

    def test_tabela_buka_paginator_no_export_excel_pdf(self):
        # Tabela hotu: buka + paginator (DataTables); lista driver no kliente: butaun Excel + PDF
        admin = User.objects.create_user('adm-t2', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        for naran, export in (('lista_driver', 'Lista Driver'), ('lista_kliente', 'Lista Kliente')):
            r = self.client.get(reverse(naran))
            self.assertContains(r, f'tabela-dadus" data-export="{export}"')
            self.assertContains(r, 'class="la-export la-sorta"')
        for naran in ('lista_pedidu', 'rankin', 'depozitu_lista', 'relatoriu'):
            r = self.client.get(reverse(naran))
            self.assertContains(r, 'tabela-dadus')
            self.assertContains(r, 'jquery.dataTables.min.js')
        # Pájina la iha tabela: library la karga
        self.assertNotContains(self.client.get(reverse('tarifa_km')), 'class="table table-hover tabela-dadus')

    def test_kaer_no_remata_manual_la_automatiku(self):
        # _bokin: foti (-8.55, 125.57), destinu (-8.60, 125.60)
        driver = self._driver(lat=-8.54, lng=125.56)
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self._simu(driver, pedidu)

        def gps(lat, lng):
            return self.client.post(reverse('driver_lokasaun'), json.dumps({'lat': lat, 'lng': lng}),
                                    content_type='application/json').json()
        # Driver to ona fatin kliente (~11 m): status la muda (driver klik Pasajeiru Kaer rasik)
        self.assertEqual(gps(-8.55010, 125.57), {'ok': True})
        pedidu.refresh_from_db()
        self.assertEqual(pedidu.status, 'simu')
        self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]), {'fila': 'mapa'})
        pedidu.refresh_from_db()
        self.assertEqual(pedidu.status, 'kaer')
        # To ona destinu: la remata automátiku
        gps(-8.60, 125.60)
        pedidu.refresh_from_db()
        self.assertEqual(pedidu.status, 'kaer')
        self.client.post(reverse('pedidu_remata', args=[pedidu.pk]))
        pedidu.refresh_from_db(); driver.refresh_from_db()
        self.assertEqual((pedidu.status, driver.status), ('remata', 'aktivu'))

    def test_notifikasaun_driver_paginator_10(self):
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        for i in range(24):
            tb_notifikasaun.objects.create(driver=driver, pedidu=pedidu, mensajem=f'notif {i}', lee_ona=True)
        self.client.force_login(driver.user)
        # Notifikasaun iha pájina rasik (menu okos), la iha dashboard
        self.assertNotIn('notifikasaun', self.client.get(reverse('driver_dashboard')).context)
        r = self.client.get(reverse('driver_notifikasaun'))
        self.assertEqual(len(r.context['notifikasaun']), 10)
        self.assertContains(r, '1 / 3')
        self.assertContains(r, '?pajina=2')
        r = self.client.get(reverse('driver_notifikasaun') + '?pajina=3')
        self.assertEqual(len(r.context['notifikasaun']), 5)       # 25 notifikasaun (24 + bokin) -> 10, 10, 5

    def test_login_iha_ikon_matan_password(self):
        r = self.client.get(reverse('login'))
        self.assertContains(r, 'type="password"')
        self.assertContains(r, 'password-matan')
        self.assertContains(r, 'fa-eye')

    def test_kliente_buka_fatin_destinu_iha_detalle_bokin(self):
        # Kaixa buka fatin (ex: Aimutin): iha panel Bokin mapa ojek (mosu bainhira klik Bokin) no iha detalle ojek.
        # Pedidu la haruka automátiku: kliente tandai/buka destinu dahuluk, depois klik Bokin
        driver = self._driver()
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('home'))
        html = r.content.decode()
        # Buka direta iha leten mapa (molok panel Bokin); modal konfirma -> Haruka Bokin
        self.assertLess(html.index('id="buka-destinu"'), html.index('id="panel-bokin"'))
        for xave in ('data-tandai=', 'id="modal-bokin"', 'id="modal-haruka"', 'iha-buka'):
            self.assertContains(r, xave)
        # Driver: avizu "toka ekran atu ativa bunyi" iha pájina hotu
        self.client.force_login(driver.user)
        self.assertContains(self.client.get(reverse('driver_mapa')), 'soru-ativa-bar')
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('driver_detail', args=[driver.pk]))
        self.assertContains(r, 'id="buka-destinu"')
        self.assertContains(r, "kaixaBukaFatin('buka-destinu'")

    def test_driver_simu_husi_notifikasaun_loke_mapa_ho_rota_ba_kliente(self):
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self.client.force_login(driver.user)
        # Mapa driver: alerta iha butaun Simu/Rejeita, panel pedidu no navigasaun
        r = self.client.get(reverse('driver_mapa'))
        for xave in ('id="alerta-simu"', 'id="alerta-rejeita"', 'id="pedidu-aktivu"', 'id="aktivu-nav"', 'instrusaun: true'):
            self.assertContains(r, xave)
        # Molok simu: rota ba kliente hatudu ona (pendente) ho naran kliente
        a = self.client.get(reverse('driver_pedidu_json')).json()['aktivu']
        self.assertEqual((a['id'], a['status'], a['url']), (pedidu.pk, 'pendente', reverse('pedidu_detail', args=[pedidu.pk])))
        self.assertTrue(a['kliente'])
        # Klik Simu -> pedidu simu, driver 'antar' (ba foti kliente), loke mapa driver
        r = self._simu(driver, pedidu)
        self.assertRedirects(r, reverse('driver_mapa'), fetch_redirect_response=False)
        pedidu.refresh_from_db(); driver.refresh_from_db()
        self.assertEqual((pedidu.status, driver.status, driver.estadu_mapa), ('simu', 'antar', 'order'))
        a = self.client.get(reverse('driver_pedidu_json')).json()['aktivu']
        self.assertEqual((a['id'], a['status']), (pedidu.pk, 'simu'))

    def test_mapa_kliente_fahe_pontu_ojek_fatin_hanesan(self):
        # Ojek iha koordenada hanesan: pontu fahe iha sirkulu (separaMarka), fahe fali bainhira zoom
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('home'))
        for xave in ('separaMarka(mapa,', "mapa.on('zoomend'", '._posLoos = d.pos', "if (online && d.bele && estadu !== 'order' && driverLoos(d))"):
            self.assertContains(r, xave)

    def test_mapa_kliente_lista_status_driver(self):
        # Lista status (liña ida kada driver): JSON fó status pedidu (pendente -> simu -> kaer)
        driver = self._driver()
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('home'))
        self.assertContains(r, 'id="lista-status"')
        self.assertContains(r, 'listaStatus(j.driver)')

        def status_pedidu():
            self.client.force_login(self.kliente)
            j = self.client.get(reverse('mapa_json') + '?semua=1').json()['driver']
            return [d['status_pedidu'] for d in j if d['id'] == driver.pk][0]
        self.assertIsNone(status_pedidu())
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self.assertEqual(status_pedidu(), 'pendente')
        self._simu(driver, pedidu)
        self.assertEqual(status_pedidu(), 'simu')
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_kaer', args=[pedidu.pk]))
        self.assertEqual(status_pedidu(), 'kaer')

    def test_chat_butaun_kamera_loke_kamera_kedas(self):
        # Butaun kamera: input ho capture (kamera kedas, la liu Google Foto); galeria: butaun seluk
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        self._simu(driver, pedidu)
        r = self.client.get(reverse('chat_pajina', args=[pedidu.pk]))
        self.assertContains(r, 'id="chat-kamera" accept="image/*" capture="environment"')
        self.assertContains(r, 'id="chat-galeria-btn"')
        self.assertContains(r, 'id="chat-foto" accept="image/*" hidden')

    def test_kliente_simu_notifikasaun_bunyi_bainhira_driver_simu(self):
        driver = self._driver()
        self._bokin(driver)
        pedidu = tb_pedidu.objects.get()
        # Pájina kliente iha kódigu notifikasaun + bunyi (poll status pedidu)
        r = self.client.get(reverse('home'))
        for xave in ('periksaPedidu', reverse('pedidu_kliente_json'), "soruBip(3, 'pedidu')"):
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

    def test_hamoos_kareta_klaran_numeru_tuir_mai_la_troka_dadus(self):
        """Kareta #2 hamoos: kareta #3 sai #2 maibé dadus no dokumentu kareta #3 nian nafatin."""
        from .Fviews import _rai_driver, _gurda_kareta_taksi
        from .forms import DriverForm
        dadus = self._dadus_taksi_2_kareta()
        dadus.update(jumlah_kareta='3', kareta_3_merek='Suzuki', kareta_3_kadeira='5', kareta_3_plaka='DL 3',
                     kareta_3_dono='Carlos', kareta_3_dokumentu=foto('s3.png'))
        form = self._form(dadus)
        self.assertTrue(form.is_valid(), form.errors)
        driver = _rai_driver(form, ativu=True)
        dok_3 = driver.kareta_tambahan.get(numero=3).dokumentu_kareta.name
        # Edit: hamoos kareta #2 -> kareta #3 (orijinal 3) sai numeru 2
        data = {k: v for k, v in dadus.items() if not hasattr(v, 'read') and not k.startswith('kareta_')}
        data.update(jumlah_kareta='2', kareta_2_orijinal='3', kareta_2_merek='Suzuki', kareta_2_kadeira='5',
                    kareta_2_plaka='DL 3', kareta_2_dono='Carlos')
        form = DriverForm(data=data, files={}, instance=driver)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        _gurda_kareta_taksi(driver, form.kareta_tambahan)
        karetas = list(driver.kareta_tambahan.values_list('numero', 'plat_kareta'))
        self.assertEqual(karetas, [(2, 'DL 3')])
        self.assertEqual(driver.kareta_tambahan.get().dokumentu_kareta.name, dok_3)

    def test_formuláriu_iha_butaun_aumenta_transporte(self):
        admin = User.objects.create_user('adm-k', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        with self.settings(ZONA_PISAH=False):
            r = self.client.get(reverse('driver_foun'))
        self.assertContains(r, 'id="aumenta-kareta"')
        self.assertContains(r, 'type="hidden" name="jumlah_kareta"')     # la hili numeru
        self.assertNotContains(r, '<select name="jumlah_kareta"')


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
        postu_dadus = [p for p in estrutura['Baucau']['postu'] if p['nome'] == 'Baucau Vila'][0]
        suku_dadus = postu_dadus['suku'][0]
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
        from .models import tb_staff_munisipiu
        tb_staff_munisipiu.objects.create(user=self.staff, munisipiu_id=_lokasaun_ids()['municipiu'])   # Staff Dili

    def _driver(self, username, jenis, minutu_lalu, plat):
        from datetime import timedelta
        from django.utils import timezone
        user = User.objects.create_user(username, password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        return tb_driver.objects.create(troka_password=False,
            user=user, naran_kompletu=username.title(), data_moris='1990-01-01', hela_fatin='Dili',
            email=f'{username}@example.com', numeru_telefone='1', merek_motor='Honda', naran_motor='Beat',
            plat_motor=plat, tipu_sim='A1', foto_driver='driver/foto/x.png', status='aktivu',
            jenis_kendaraan=jenis, merek_kareta='Toyota' if jenis == 'taksi' else '', kadeira_kareta=7 if jenis == 'taksi' else None,
            lokasaun_data=timezone.now() - timedelta(minutes=minutu_lalu), kor='#e6194b',
            municipiu_id=_lokasaun_ids()['municipiu'],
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

    def test_relatoriu_motor_kiik_boot_marka_depozitu_rendimentu(self):
        from decimal import Decimal
        from django.utils import timezone
        from .models import tb_depozitu, tb_transasaun
        self.client.force_login(self.staff)
        kiik = self._driver('kiik-a', 'ojek', 1, 'DL 20')
        boot = self._driver('boot-a', 'ojek', 1, 'DL 21')
        boot.tipu_motor = 'boot'
        boot.save()
        kareta = self._driver('kar-a', 'taksi', 1, 'DL 22')
        kareta.merek_kareta = 'toyota  avanza'
        kareta.save()
        tb_driver.objects.all().update(data_registu=timezone.localdate())
        dep = tb_depozitu.objects.create(driver=kiik, saldo=Decimal('20'))
        tb_transasaun.objects.create(depozitu=dep, tipu='deposito', montante=Decimal('20'), saldo_depois=Decimal('20'))
        tb_transasaun.objects.create(depozitu=dep, tipu='tarifa', montante=Decimal('-0.25'), saldo_depois=Decimal('19.75'))
        tb_transasaun.objects.create(depozitu=dep, tipu='multa', montante=Decimal('-1'), saldo_depois=Decimal('18.75'))
        response = self.client.get(reverse('online_relatoriu') + '?periodu=fulan', HTTP_X_ZONA='painel')
        totais = response.context['totais_hili']
        self.assertEqual((totais['Kiik'], totais['Boot']), (1, 1))
        self.assertEqual(totais['marka'], [('Toyota Avanza', 1)])
        self.assertEqual(totais['depozitu'], Decimal('20'))
        self.assertEqual(totais['rendimentu'], Decimal('1.25'))
        self.assertEqual(response.context['grafiku']['depozitu'][-1], 20.0)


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
        driver = tb_driver.objects.create(troka_password=False,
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
        driver = self._driver_ho_depozitu(Decimal('0.25'))  # $0.25 de'it
        pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('2.5'), distansia_total_km=Decimal('2.5'),
            tarifa=Decimal('1.50'), status='kaer')
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_remata', args=[pedidu.pk]))
        driver.depozitu.refresh_from_db()
        self.assertEqual(driver.depozitu.saldo, Decimal('0.00'))    # 0.25 - $0.25 (fixu kada viajen) = bloku
        self.assertTrue(driver.depozitu.bloku)
        # Driver bloku: la bele haree dashboard
        response = self.client.get(reverse('driver_dashboard'))
        self.assertRedirects(response, reverse('driver_bloku'), fetch_redirect_response=False)
        # Admin hatama deposito: loke fali
        self.client.force_login(self.admin)
        self.client.post(reverse('depozitu_tambah', args=[driver.pk]), {'montante': '20'})
        self.client.force_login(driver.user)
        self.assertEqual(self.client.get(reverse('driver_dashboard')).status_code, 200)

    def test_setor_deve_ohin_la_bloku_deve_horisehik_bloku(self):
        from datetime import timedelta
        from django.utils import timezone
        from .depozitu import driver_bloku, kurangu_tarifa
        from .models import tb_transasaun
        driver = self._driver_ho_depozitu(0, username='drv-setor', plat='SET 1')
        # Admin hili modu Setor
        self.client.force_login(self.admin)
        self.client.post(reverse('depozitu_tambah', args=[driver.pk]), {'modu_selu': 'setor'})
        driver.refresh_from_db()
        self.assertEqual(driver.modu_selu, 'setor')
        self.assertFalse(driver_bloku(driver))      # setor: saldo 0 la bloku
        pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('1'), distansia_total_km=Decimal('1'),
            tarifa=Decimal('2.00'), status='remata')
        kurangu_tarifa(pedidu)
        dep = driver.depozitu
        dep.refresh_from_db()
        self.assertEqual(dep.saldo, Decimal('-0.25'))
        self.assertEqual(dep.tenke_setor, Decimal('0.25'))
        self.assertFalse(driver_bloku(driver))      # deve ohin: seidauk bloku
        # Loron tuir mai: deve horisehik seidauk setor -> bloku
        tb_transasaun.objects.filter(depozitu=dep).update(data=timezone.now() - timedelta(days=1))
        self.assertTrue(driver_bloku(driver))
        self.client.force_login(driver.user)
        self.assertRedirects(self.client.get(reverse('driver_dashboard')), reverse('driver_bloku'),
                             fetch_redirect_response=False)
        # API hatudu modu no deve
        from rest_framework.test import APIClient
        api = APIClient()
        api.force_authenticate(driver.user)
        j = api.get(reverse('api_driver_depozitu')).json()
        self.assertEqual((j['modu_selu'], j['tenke_setor'], j['bloku']), ('setor', 0.25, True))
        # Setor ba admin: loke fali
        self.client.force_login(self.admin)
        self.client.post(reverse('depozitu_tambah', args=[driver.pk]), {'montante': '0.25'})
        self.assertFalse(driver_bloku(driver))

    def test_edit_hamoos_transasaun_sura_fali_saldo(self):
        from .depozitu import kurangu_tarifa
        driver = self._driver_ho_depozitu(10, username='drv-edit', plat='EDT 1')
        pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('1'), distansia_total_km=Decimal('1'),
            tarifa=Decimal('2.00'), status='remata')
        kurangu_tarifa(pedidu)                       # 10 - 0.25 = 9.75
        dep = driver.depozitu
        deposito = dep.transasaun.get(tipu='deposito')
        self.client.force_login(self.admin)
        r = self.client.get(reverse('transasaun_edit', args=[deposito.pk]))
        self.assertContains(r, 'value="10.00"')
        self.client.post(reverse('transasaun_edit', args=[deposito.pk]), {'montante': '5'})
        dep.refresh_from_db()
        self.assertEqual(dep.saldo, Decimal('4.75'))
        tarifa = dep.transasaun.get(tipu='tarifa')
        self.assertEqual(tarifa.saldo_depois, Decimal('4.75'))
        # Hamoos deposito: saldo sura fali -> -0.25 (mean iha pájina)
        self.client.post(reverse('transasaun_hamoos', args=[deposito.pk]))
        dep.refresh_from_db()
        self.assertEqual(dep.saldo, Decimal('-0.25'))
        r = self.client.get(reverse('depozitu_tambah', args=[driver.pk]))
        self.assertContains(r, '-$0.25')
        # Setor: form prense ho deve tomak; selu -> saldo fila ba $0
        driver.modu_selu = 'setor'
        driver.save(update_fields=['modu_selu'])
        r = self.client.get(reverse('depozitu_tambah', args=[driver.pk]))
        self.assertContains(r, 'value="0.25"')
        self.client.post(reverse('depozitu_tambah', args=[driver.pk]), {'montante': '0.25'})
        dep.refresh_from_db()
        self.assertEqual(dep.saldo, Decimal('0.00'))
        # Rekap loron ohin: kliente 1, tenke selu $0.25, setor $0.25
        from .depozitu import rekap_loron
        r = rekap_loron(dep)[0]
        self.assertEqual((r['kliente'], r['kurangu'], r['setor']), (1, Decimal('0.25'), Decimal('0.25')))
        self.assertContains(self.client.get(reverse('depozitu_tambah', args=[driver.pk])), 'Rekap kada loron')

    def test_setor_4_viajen_motor_tenke_setor_1_dolar(self):
        from .depozitu import folin_kada_viajen, kurangu_tarifa, rekap_loron
        driver = self._driver_ho_depozitu(0, username='drv-4', plat='QUA 4')
        driver.modu_selu = 'setor'
        driver.save(update_fields=['modu_selu'])
        self.assertEqual(folin_kada_viajen(driver), Decimal('0.25'))        # Motor: $0.25 kada viajen
        for i in range(4):
            kurangu_tarifa(tb_pedidu.objects.create(
                kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
                destinu_lng=125.6, distansia_km=Decimal('3'), distansia_total_km=Decimal('3'),
                tarifa=Decimal('2.00'), status='remata'))
        dep = driver.depozitu
        dep.refresh_from_db()
        self.assertEqual(dep.tenke_setor, Decimal('1.00'))                 # 4 x $0.25 = $1.00
        r = rekap_loron(dep)[0]
        self.assertEqual((r['kliente'], r['tarifa']), (4, Decimal('1.00')))
        self.client.force_login(self.admin)
        html = self.client.get(reverse('depozitu_tambah', args=[driver.pk])).content.decode()
        self.assertIn('4 &times; $0.25 = $1.00', html)
        self.assertIn('value="1.00"', html)                                  # form setor prense $1.00


        from .depozitu import kurangu_tarifa
        driver = self._driver_ho_depozitu(10)
        pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('1'), distansia_total_km=Decimal('1'),
            tarifa=Decimal('2.00'), status='remata')
        kurangu_tarifa(pedidu)
        kurangu_tarifa(pedidu)
        driver.depozitu.refresh_from_db()
        self.assertEqual(driver.depozitu.saldo, Decimal('9.75'))    # $0.25 kada viajen, dala ida de'it

    def test_aplikasi_kurangu_kada_km_motor_no_kareta(self):
        from .depozitu import folin_kurangu
        from .models import tb_komisaun
        driver = self._driver_ho_depozitu(10)

        def pedidu(km, tarifa):
            return tb_pedidu(kliente=self.kliente, driver=driver, foti_lat=0, foti_lng=0, destinu_lat=0, destinu_lng=0,
                             distansia_km=Decimal(km), distansia_total_km=Decimal(km), tarifa=Decimal(tarifa))
        # Kurangu fixu kada viajen (la depende ba km): Motor $0.25, Kareta $1.00
        self.assertEqual(folin_kurangu(pedidu('1', '1.50')), Decimal('0.25'))
        self.assertEqual(folin_kurangu(pedidu('7.3', '5.00')), Decimal('0.25'))
        driver.jenis_kendaraan = 'taksi'
        self.assertEqual(folin_kurangu(pedidu('1', '3.00')), Decimal('1.00'))
        self.assertEqual(folin_kurangu(pedidu('12', '15.00')), Decimal('1.00'))
        # Admin edit: kurangu tuir folin foun ne'ebé hatama
        tb_komisaun.objects.filter(jenis_kendaraan='taksi').update(folin=Decimal('0.75'))
        self.assertEqual(folin_kurangu(pedidu('4', '9.00')), Decimal('0.75'))
        # La sura husi tarifa kliente: la iha regra = padraun (Kareta $1.00, Motor $0.25)
        tb_komisaun.objects.filter(jenis_kendaraan='taksi').delete()
        self.assertEqual(folin_kurangu(pedidu('4', '9.00')), Decimal('1.00'))
        driver.jenis_kendaraan = 'ojek'
        tb_komisaun.objects.filter(jenis_kendaraan='ojek').delete()
        self.assertEqual(folin_kurangu(pedidu('5', '4.75')), Decimal('0.25'))

    def test_admin_tambah_edit_hamoos_kurangu_aplikasi(self):
        admin = User.objects.create_user('adm-k', password='x-Adm-12345')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        r = self.client.get(reverse('tarifa_km'))
        self.assertContains(r, 'id="kurangu-aplikasi"')
        ojek = tb_komisaun.objects.get(jenis_kendaraan='ojek')
        self.assertContains(r, reverse('komisaun_edit', args=[ojek.pk]))
        # Hamoos -> tambah fali (kada 1.50 km) -> edit
        self.client.post(reverse('komisaun_hamoos', args=[ojek.pk]))
        self.assertFalse(tb_komisaun.objects.filter(jenis_kendaraan='ojek').exists())
        r = self.client.post(reverse('komisaun_tambah'), {'jenis_kendaraan': 'ojek', 'folin': '0.25'})
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        ojek = tb_komisaun.objects.get(jenis_kendaraan='ojek')
        self.assertEqual(ojek.folin, Decimal('0.25'))
        # Jenis kendaraan ida regra ida de'it
        r = self.client.post(reverse('komisaun_tambah'), {'jenis_kendaraan': 'ojek', 'folin': '0.10'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(tb_komisaun.objects.filter(jenis_kendaraan='ojek').count(), 1)
        self.assertEqual(self.client.get(reverse('komisaun_edit', args=[ojek.pk])).status_code, 200)
        self.client.post(reverse('komisaun_edit', args=[ojek.pk]), {'jenis_kendaraan': 'ojek', 'folin': '0.40'})
        ojek.refresh_from_db()
        self.assertEqual(ojek.folin, Decimal('0.40'))
        # Hamoos tenke POST
        self.assertEqual(self.client.get(reverse('komisaun_hamoos', args=[ojek.pk])).status_code, 405)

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
        self.driver = tb_driver.objects.create(troka_password=False,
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

    def test_bokin_la_iha_opsaun_aluga(self):
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('driver_detail', args=[self.driver.pk]) + '?kareta=1')
        self.assertContains(r, '<input type="hidden" name="tipu_viajen" value="ba_deit">')
        self.assertNotContains(r, 'id="tv-fila"')
        self.assertNotContains(r, 'tv-aluga')
        self.assertNotContains(r, 'loron_aluga')
        # Tipu 'aluga' la aseita ona
        self._post(tipu_viajen='aluga', kareta_numero=1)
        self.assertFalse(tb_pedidu.objects.exists())
        from Main.zona import MEDIA_KLIEN
        self.assertTrue('driver/kareta/a.png'.startswith(MEDIA_KLIEN))
        self.assertFalse('driver/dokumentu_kareta/x.pdf'.startswith(MEDIA_KLIEN))

    def test_naran_destinu_la_bele_taka_script(self):
        self._post(kareta_numero=1, destinu_deskrisaun='</script><script>alert(1)</script>')
        r = self.client.get(reverse('pedidu_detail', args=[tb_pedidu.objects.get().pk]))
        self.assertNotContains(r, '<script>alert(1)')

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
        self.client.post(reverse('pedidu_kansela', args=[pedidu.pk]),
                         {'kansela_razaun': 'sala_fatin', 'kansela_deskrisaun': 'Destinu sala'})
        notif = tb_notifikasaun.objects.filter(driver=self.driver).first()
        self.assertIn('kansela', notif.mensajem)
        self.assertTrue(notif.kansela)
        self.client.force_login(self.driver.user)
        j = self.client.get(reverse('driver_pedidu_json')).json()['notif']
        self.assertTrue(j['kansela'])
        self.assertIn('Destinu sala', j['teks'])
        self.assertContains(self.client.get(reverse('driver_notifikasaun')), 'Destinu sala')

    def test_kliente_haree_foto_kareta_la_haree_dokumentu(self):
        from Main.zona import MEDIA_KLIEN
        self.assertTrue('driver/kareta/a.png'.startswith(MEDIA_KLIEN))
        self.assertFalse('driver/dokumentu_kareta/x.pdf'.startswith(MEDIA_KLIEN))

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


class SimuRobustuTest(KarTaksiPilihTest):
    def test_simu_jalan_maske_driver_klik_offline(self):
        self._post(kareta_numero=1)
        p = tb_pedidu.objects.get()
        tb_driver.objects.filter(pk=self.driver.pk).update(status='la_aktivu')
        self.client.force_login(self.driver.user)
        r = self.client.post(reverse('pedidu_simu', args=[p.pk]))
        # Simu ona -> mapa driver (rota ba kliente)
        self.assertRedirects(r, reverse('driver_mapa'), fetch_redirect_response=False)
        p.refresh_from_db(); self.driver.refresh_from_db()
        self.assertEqual((p.status, self.driver.status), ('simu', 'antar'))

    def test_simu_dala_rua_la_repete_bunyi(self):
        self._post(kareta_numero=1)
        p = tb_pedidu.objects.get()
        self.client.force_login(self.driver.user)
        self.client.post(reverse('pedidu_simu', args=[p.pk]))
        r = self.client.post(reverse('pedidu_simu', args=[p.pk]))
        self.assertRedirects(r, reverse('pedidu_detail', args=[p.pk]), fetch_redirect_response=False)
        j = self.client.get(reverse('driver_pedidu_json')).json()
        self.assertEqual((j['pendente'], j['baru']), (0, 0))



class DistansiaDalanTest(TestCase):
    """Distansia tarifa tuir dalan (OSRM); se OSRM falla ka la iha, liña-lurus."""

    def _resposta(self, dadus):
        import json
        r = mock.MagicMock()
        r.__enter__.return_value = io.BytesIO(json.dumps(dadus).encode())
        return r

    @override_settings(OSRM_URL='https://osrm.example/route/v1')
    def test_uza_distansia_dalan_husi_osrm(self):
        from .distansia import kalkula_distansia_dalan_km
        with mock.patch('Ojek.distansia.urlopen', return_value=self._resposta(
                {'code': 'Ok', 'routes': [{'distance': 7350.0}]})) as m:
            km = kalkula_distansia_dalan_km(-8.55, 125.57, -8.60, 125.60)
        self.assertAlmostEqual(km, 7.35)
        self.assertIn('/driving/125.57,-8.55;125.6,-8.6', m.call_args[0][0].full_url)

    @override_settings(OSRM_URL='https://osrm.example/route/v1')
    def test_osrm_falla_uza_linha_lurus(self):
        from .distansia import kalkula_distansia_dalan_km, kalkula_distansia_km
        with mock.patch('Ojek.distansia.urlopen', side_effect=OSError('la iha internet')):
            km = kalkula_distansia_dalan_km(-8.55, 125.57, -8.60, 125.60)
        self.assertAlmostEqual(km, kalkula_distansia_km(-8.55, 125.57, -8.60, 125.60))


@override_settings(ZONA_PISAH=False)
class KanselaRazaunTest(TestCase):
    """Kansela ho razaun: kliente ka driver hili razaun -> notifikasaun automátiku ba parte seluk (4 lian)."""

    def setUp(self):
        for naran in ('Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.kliente = User.objects.create_user('ana', password='x-Kli-12345', first_name='Ana')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))
        user = User.objects.create_user('budi', password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        self.driver = tb_driver.objects.create(troka_password=False,
            user=user, naran_kompletu='Budi', data_moris='1990-01-01', hela_fatin='Dili',
            email='budi@example.com', numeru_telefone='1', merek_motor='Honda', naran_motor='Beat',
            plat_motor='DILI 1', tipu_sim='A1', numeru_sim='S1', foto_driver='driver/foto/x.png',
            status='antar', latitude=-8.55, longitude=125.57, kor='#e6194b')
        self.pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=self.driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('2'), distansia_total_km=Decimal('2'), tarifa=Decimal('1.2'),
            status='simu')

    def test_driver_kansela_ho_razaun_kliente_simu_notifikasaun(self):
        self.client.force_login(self.driver.user)
        r = self.client.get(reverse('pedidu_detail', args=[self.pedidu.pk]))
        self.assertContains(r, reverse('pedidu_kansela_driver', args=[self.pedidu.pk]))
        self.assertContains(r, 'value="motor_aat"')
        self.assertNotContains(r, 'value="muda_planu"')         # razaun kliente la mosu ba driver
        self.client.post(reverse('pedidu_kansela_driver', args=[self.pedidu.pk]),   # razaun kliente: la simu
                         {'kansela_razaun': 'muda_planu'})
        self.pedidu.refresh_from_db()
        self.assertEqual(self.pedidu.status, 'simu')
        r = self.client.post(reverse('pedidu_kansela_driver', args=[self.pedidu.pk]),
                             {'kansela_razaun': 'motor_aat', 'kansela_deskrisaun': 'Pneu kuak'})
        self.assertRedirects(r, reverse('driver_dashboard'), fetch_redirect_response=False)
        self.pedidu.refresh_from_db()
        self.driver.refresh_from_db()
        self.assertEqual((self.pedidu.status, self.pedidu.kansela_husi), ('kansela', 'driver'))
        self.assertEqual(self.driver.status, 'aktivu')            # driver libre fali
        # Kliente: notifikasaun ho razaun tuir lian kliente nian + butaun buka ojek seluk
        self.client.force_login(self.kliente)
        for lian, teks in (('tet', 'Veíkulu aat'), ('id', 'Kendaraan rusak'), ('en', 'Vehicle broke down'),
                           ('pt', 'Veículo avariado')):
            self.client.get(reverse('troka_lian', args=[lian]))
            p = self.client.get(reverse('pedidu_kliente_json')).json()['pedidu'][0]
            self.assertEqual((p['status'], p['kansela_husi']), ('kansela', 'driver'))
            self.assertIn(teks, p['razaun'])
            self.assertIn('Pneu kuak', p['razaun'])
        r = self.client.get(reverse('pedidu_detail', args=[self.pedidu.pk]))
        self.assertContains(r, 'id="info-kansela"')
        self.assertContains(r, reverse('home'))

    def test_driver_la_bele_kansela_depois_kaer(self):
        self.pedidu.status = 'kaer'
        self.pedidu.save()
        self.client.force_login(self.driver.user)
        self.client.post(reverse('pedidu_kansela_driver', args=[self.pedidu.pk]), {'kansela_razaun': 'moras'})
        self.pedidu.refresh_from_db()
        self.assertEqual(self.pedidu.status, 'kaer')

    def test_driver_halangan_husi_notifikasaun_pendente(self):
        """Notifikasaun foun (pendente): driver klik 'Iha halangan' + razaun -> kansela, kliente simu notifikasaun."""
        self.pedidu.status = 'pendente'
        self.pedidu.save()
        tb_notifikasaun.objects.create(driver=self.driver, pedidu=self.pedidu, mensajem='Pedidu foun')
        self.client.force_login(self.driver.user)
        r = self.client.get(reverse('driver_dashboard'))
        for xave in ('id="alerta-halangan"', 'id="alerta-halangan-btn"', 'value="halangan"',
                     reverse('pedidu_kansela_driver', args=[0])):
            self.assertContains(r, xave)
        self.client.post(reverse('pedidu_kansela_driver', args=[self.pedidu.pk]),
                         {'kansela_razaun': 'halangan', 'kansela_deskrisaun': 'Moras derrepente'})
        self.pedidu.refresh_from_db()
        self.assertEqual((self.pedidu.status, self.pedidu.kansela_husi, self.pedidu.kansela_razaun),
                         ('kansela', 'driver', 'halangan'))
        self.assertFalse(tb_notifikasaun.objects.filter(lee_ona=False).exists())   # bunyi para
        self.client.force_login(self.kliente)
        self.client.get(reverse('troka_lian', args=['id']))
        p = self.client.get(reverse('pedidu_kliente_json')).json()['pedidu'][0]
        self.assertIn('Ada halangan mendadak', p['razaun'])

    def test_kliente_iha_razaun_halangan(self):
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('pedidu_detail', args=[self.pedidu.pk]))
        self.assertContains(r, 'value="halangan"')
        self.assertContains(r, 'id="kansela-leten"')      # butaun kansela iha leten mapa (telemóvel)
        self.assertNotContains(r, reverse('pedidu_rejeita', args=[self.pedidu.pk]))   # Rejeita ba driver de'it
        self.client.post(reverse('pedidu_kansela', args=[self.pedidu.pk]), {'kansela_razaun': 'halangan'})
        self.pedidu.refresh_from_db()
        self.assertEqual((self.pedidu.status, self.pedidu.kansela_husi), ('kansela', 'kliente'))
        self.client.force_login(self.driver.user)
        self.client.get(reverse('troka_lian', args=['en']))
        j = self.client.get(reverse('driver_pedidu_json')).json()['notif']
        self.assertTrue(j['kansela'])
        self.assertIn('Sudden emergency', j['teks'])
        self.assertContains(self.client.get(reverse('driver_dashboard')), 'The customer cancelled the order')


@override_settings(ZONA_PISAH=False)
class TarifaKmTest(TestCase):
    """Tarifa tuir KM: Admin hatama folin 1 km, 2 km... kada jenis kendaraan (Motor / Kareta)."""

    def test_tabela_metru_aumenta_kada_500m(self):
        """500 m $0.50, 750 m $0.75, 1 km $1, 1.5 km $1.25, 2 km $1.50; depois +$0.25 kada 500 m ($0.50/km)."""
        from .distansia import kalkula_tarifa, tarifa_json
        import json
        Group.objects.get_or_create(name='Admin')
        admin = User.objects.create_user('adm-m', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        r = self.client.get(reverse('tarifa_km'))
        self.assertContains(r, 'name="ojek-pasu_metru"')
        self.assertContains(r, 'class="form-control koko-metru"')    # Koko distánsia: Admin haree folin ba metru hira
        r = self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'manual', 'ojek-km': ['500', '750', '1', '1.5', '2'], 'ojek-unidade': ['m', 'm', 'km', 'km', 'km'],
            'ojek-folin': ['0.50', '0.75', '1.00', '1.25', '1.50'], 'ojek-aumenta': '0.50', 'ojek-pasu_metru': '500'})
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        esperadu = {'0.3': '0.50', '0.5': '0.50', '0.6': '0.75', '0.9': '1.00', '1.2': '1.25', '2': '1.50',
                    '2.3': '1.75', '2.5': '1.75', '3': '2.00', '3.2': '2.25', '10': '5.50'}
        for km, folin in esperadu.items():
            self.assertEqual(kalkula_tarifa(Decimal(km), 'ba_deit', 'ojek')[1], Decimal(folin), km)
        self.assertEqual(json.loads(tarifa_json('ojek'))['pasu'], 0.5)
        # Pasu 1 km (padraun): hanesan uluk (2.3 km = +$0.50)
        self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'manual', 'ojek-km': ['500', '1', '2'], 'ojek-unidade': ['m', 'km', 'km'],
            'ojek-folin': ['0.50', '1.00', '1.50'], 'ojek-aumenta': '0.50', 'ojek-pasu_metru': '1000'})
        self.assertEqual(kalkula_tarifa(Decimal('2.3'), 'ba_deit', 'ojek')[1], Decimal('2.00'))
        self.assertNotIn('pasu', json.loads(tarifa_json('ojek')))
        # Otomátiku: 1 km $1, depois +$0.25 kada 500 m
        self.client.post(reverse('tarifa_km'), {'ojek-modu': 'otomatiku', 'ojek-folin_hahu': '1.00', 'ojek-metru_hahu': '1000',
                                                'ojek-aumenta': '0.50', 'ojek-pasu_metru': '500'})
        self.assertEqual(kalkula_tarifa(Decimal('1.5'), 'ba_deit', 'ojek')[1], Decimal('1.25'))
        self.assertEqual(kalkula_tarifa(Decimal('1.6'), 'ba_deit', 'ojek')[1], Decimal('1.50'))

    def test_tarifa_inisial_motor_no_kareta(self):
        from .distansia import kalkula_tarifa
        motor = {1: '1.50', 2: '2.00', 3: '2.50', 4: '3.00', 5: '3.50', 6: '4.00', 10: '6.00'}
        for km, folin in motor.items():
            self.assertEqual(kalkula_tarifa(km, 'ba_deit', 'ojek')[1], Decimal(folin), km)
        kareta = {1: '3.00', 2: '4.50', 3: '5.50', 4: '6.50', 6: '8.50'}
        for km, folin in kareta.items():
            self.assertEqual(kalkula_tarifa(km, 'ba_deit', 'taksi')[1], Decimal(folin), km)

    def test_km_la_tomak_sae_no_ba_fila_dobru(self):
        from .distansia import kalkula_tarifa
        self.assertEqual(kalkula_tarifa(Decimal('2.30'), 'ba_deit', 'ojek')[1], Decimal('2.50'))   # 2.3 km = 3 km
        self.assertEqual(kalkula_tarifa(Decimal('0'), 'ba_deit', 'ojek')[1], Decimal('1.50'))      # minimu 1 km
        total, folin = kalkula_tarifa(Decimal('1.5'), 'ba_fila', 'taksi')                          # 1.5 x 2 = 3 km
        self.assertEqual((total, folin), (Decimal('3.0'), Decimal('5.50')))

    def test_admin_troka_tarifa_iha_formulariu(self):
        from .distansia import kalkula_tarifa
        for naran in ('Admin', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        admin = User.objects.create_user('adm-t', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        r = self.client.get(reverse('tarifa_km'))
        self.assertContains(r, 'name="ojek-folin" value="1.50"')
        self.assertNotContains(r, 'name="taksi-folin"')     # Tarifa Motor de'it
        kareta_uluk = kalkula_tarifa(3, 'ba_deit', 'taksi')[1]
        r = self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'manual', 'ojek-folin': ['1.00', '1.80'], 'ojek-aumenta': '0.70',
            'taksi-modu': 'manual', 'taksi-folin': ['2.50'], 'taksi-aumenta': '1.25',
        })
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        self.assertEqual(kalkula_tarifa(2, 'ba_deit', 'ojek')[1], Decimal('1.80'))
        self.assertEqual(kalkula_tarifa(4, 'ba_deit', 'ojek')[1], Decimal('3.20'))     # 1.80 + 0.70 x 2
        self.assertEqual(kalkula_tarifa(3, 'ba_deit', 'taksi')[1], kareta_uluk)    # kareta la troka husi ne'e
        # Folin la válidu: la rai
        self.client.post(reverse('tarifa_km'), {'ojek-modu': 'manual', 'ojek-folin': ['0', 'abc'], 'ojek-aumenta': '1',
                                                 'taksi-modu': 'manual', 'taksi-folin': ['2.50'], 'taksi-aumenta': '1'})
        self.assertEqual(kalkula_tarifa(2, 'ba_deit', 'ojek')[1], Decimal('1.80'))
        # Kliente la bele troka tarifa
        kliente = User.objects.create_user('kl-t', password='x-Kli-12345')
        kliente.groups.add(Group.objects.get(name='Kliente'))
        self.client.force_login(kliente)
        self.assertNotEqual(self.client.get(reverse('tarifa_km')).status_code, 200)

    def test_modu_otomatiku_la_presiza_hatama_kada_km(self):
        from .distansia import kalkula_tarifa
        from .models import tb_tarifa_aumenta, tb_tarifa_km
        Group.objects.get_or_create(name='Admin')
        admin = User.objects.create_user('adm-o', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse('tarifa_km')), 'value="otomatiku"')
        # Motor otomátiku: 1 km $1.50, +$0.50 kada km (lista km la haruka); kareta manuál
        r = self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'otomatiku', 'ojek-folin_hahu': '1.50', 'ojek-aumenta': '0.50',
            'taksi-modu': 'manual', 'taksi-folin': ['3.00', '4.50', '5.50'], 'taksi-aumenta': '2',
        })
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        self.assertEqual(tb_tarifa_km.objects.filter(jenis_kendaraan='ojek').count(), 1)
        self.assertEqual(tb_tarifa_aumenta.objects.get(jenis_kendaraan='ojek').modu, 'otomatiku')
        for km, folin in {1: '1.50', 2: '2.00', 5: '3.50', 8: '5.00'}.items():
            self.assertEqual(kalkula_tarifa(km, 'ba_deit', 'ojek')[1], Decimal(folin), km)
        # Formuláriu loke fali ho modu otomátiku hili ona
        r = self.client.get(reverse('tarifa_km'))
        self.assertContains(r, 'id="ojek-modu-oto" name="ojek-modu" value="otomatiku" checked')
        # Otomátiku sein folin 1 km: la aseita
        self.client.post(reverse('tarifa_km'), {'ojek-modu': 'otomatiku', 'ojek-folin_hahu': '', 'ojek-aumenta': '1',
                                                 'taksi-modu': 'manual', 'taksi-folin': ['3.00'], 'taksi-aumenta': '1'})
        self.assertEqual(kalkula_tarifa(2, 'ba_deit', 'ojek')[1], Decimal('2.00'))

    def test_manual_metru_500m_1km_1_5km_2km(self):
        # Motor manuál: 500 m $0.50, 1 km $1.00, 1.5 km $1.25, 2 km $1.50, depois +$0.50 kada km tan
        import json
        from .distansia import kalkula_tarifa, tarifa_json
        from .models import tb_tarifa_km
        Group.objects.get_or_create(name='Admin')
        admin = User.objects.create_user('adm-m', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        r = self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'manual', 'ojek-km': ['0.5', '1', '1.5', '2'],
            'ojek-folin': ['0.50', '1.00', '1.25', '1.50'], 'ojek-aumenta': '0.50',
        })
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        self.assertEqual(list(tb_tarifa_km.objects.filter(jenis_kendaraan='ojek').values_list('km', flat=True)),
                         [Decimal('0.50'), Decimal('1.00'), Decimal('1.50'), Decimal('2.00')])
        for km, folin in {0.3: '0.50', 0.5: '0.50', 0.8: '1.00', 1: '1.00', 1.2: '1.25', 2: '1.50',
                          2.4: '2.00', 4: '2.50'}.items():
            self.assertEqual(kalkula_tarifa(km, 'ba_deit', 'ojek')[1], Decimal(folin), km)
        self.assertEqual(json.loads(tarifa_json('ojek'))['lista'][0], [0.5, 0.5])
        # Formuláriu loke fali ho 0.5 km hatudu hanesan 500 m
        r = self.client.get(reverse('tarifa_km'))
        self.assertContains(r, 'name="ojek-km" value="500"')
        self.assertContains(r, 'name="ojek-km" value="1.5"')
        # Unidade metru: 500 m = 0.50 km (formuláriu loke fali ho 500 m)
        r = self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'manual', 'ojek-km': ['500', '1', '1.5', '2'], 'ojek-unidade': ['m', 'km', 'km', 'km'],
            'ojek-folin': ['0.50', '1.00', '1.25', '1.50'], 'ojek-aumenta': '0.50',
        })
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        self.assertEqual(tb_tarifa_km.objects.filter(jenis_kendaraan='ojek').first().km, Decimal('0.50'))
        self.assertEqual(kalkula_tarifa(0.4, 'ba_deit', 'ojek')[1], Decimal('0.50'))
        r = self.client.get(reverse('tarifa_km'))
        self.assertContains(r, 'name="ojek-km" value="500"')
        self.assertContains(r, '<option value="m" selected>m</option>')
        # KM la sa'e (1 depois 0.5): la aseita, tarifa uluk hela
        self.client.post(reverse('tarifa_km'), {'ojek-modu': 'manual', 'ojek-km': ['1', '0.5'],
                                                 'ojek-folin': ['1.00', '0.50'], 'ojek-aumenta': '0.50'})
        self.assertEqual(tb_tarifa_km.objects.filter(jenis_kendaraan='ojek').count(), 4)

    def test_otomatiku_distansia_dahuluk_bele_edit(self):
        # Motor otomátiku: 1.50 km dahuluk = $1.50, depois +$0.50 kada km tan
        from .distansia import kalkula_tarifa, tarifa_json
        Group.objects.get_or_create(name='Admin')
        admin = User.objects.create_user('adm-h', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        r = self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'otomatiku', 'ojek-km_hahu': '1.50', 'ojek-folin_hahu': '1.50', 'ojek-aumenta': '0.50',
            'taksi-modu': 'manual', 'taksi-folin': ['3.00'], 'taksi-aumenta': '1',
        })
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        for km, folin in {'0.8': '1.50', '1.5': '1.50', '1.6': '2.00', '2.5': '2.00', '3': '2.50'}.items():
            self.assertEqual(kalkula_tarifa(Decimal(km), 'ba_deit', 'ojek')[1], Decimal(folin), km)
        self.assertEqual(json.loads(tarifa_json('ojek'))['km_hahu'], 1.5)
        self.assertNotIn('km_hahu', json.loads(tarifa_json('taksi')))   # manuál: la muda
        self.assertContains(self.client.get(reverse('tarifa_km')), 'name="ojek-metru_hahu" value="1500"')

    def test_filtru_distansia_metru_no_km(self):
        # La to'o 1000 m: metru (100 m, 350 m); 1000 m ba leten: km (1 km, 1.25 km)
        from Main.templatetags.lian_tags import distansia
        for km, teks in {Decimal('0.1'): '100 m', Decimal('0.35'): '350 m', Decimal('0.999'): '999 m',
                         Decimal('1.00'): '1 km', Decimal('1.25'): '1.25 km', Decimal('2.50'): '2.5 km',
                         Decimal('10'): '10 km', None: '-'}.items():
            self.assertEqual(distansia(km), teks, km)

    def test_otomatiku_distansia_dahuluk_metru_500m(self):
        # Motor otomátiku iha metru: 500 m dahuluk = $0.50, depois +$0.50 kada km tan
        from .distansia import kalkula_tarifa
        from .models import tb_tarifa_aumenta
        Group.objects.get_or_create(name='Admin')
        admin = User.objects.create_user('adm-mh', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        r = self.client.post(reverse('tarifa_km'), {
            'ojek-modu': 'otomatiku', 'ojek-metru_hahu': '500', 'ojek-folin_hahu': '0.50', 'ojek-aumenta': '0.50',
        })
        self.assertRedirects(r, reverse('tarifa_km'), fetch_redirect_response=False)
        self.assertEqual(tb_tarifa_aumenta.objects.get(jenis_kendaraan='ojek').km_hahu, Decimal('0.50'))
        for km, folin in {'0.3': '0.50', '0.5': '0.50', '0.8': '1.00', '1.5': '1.00', '1.6': '1.50'}.items():
            self.assertEqual(kalkula_tarifa(Decimal(km), 'ba_deit', 'ojek')[1], Decimal(folin), km)
        r = self.client.get(reverse('tarifa_km'))
        self.assertContains(r, 'name="ojek-metru_hahu" value="500"')
        self.assertNotContains(r, 'name="ojek-km_hahu"')


CHAT_TEST = tempfile.mkdtemp()


@override_settings(ZONA_PISAH=False, CHAT_ROOT=CHAT_TEST)
class ChatTest(TestCase):
    """Chat kliente-driver: teks, foto no voz; driver/kliente seluk la bele haree; admin lee de'it."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CHAT_TEST, ignore_errors=True)

    def setUp(self):
        for naran in ('Driver', 'Kliente', 'Admin'):
            Group.objects.get_or_create(name=naran)
        self.kliente = self._user('ana', 'Kliente')
        self.kliente_seluk = self._user('beatriz', 'Kliente')
        self.admin = self._user('adm', 'Admin')
        self.driver = self._driver('budi', 'DL 1')
        self.driver_seluk = self._driver('carlos', 'DL 2')
        self.pedidu = tb_pedidu.objects.create(
            kliente=self.kliente, driver=self.driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('2'), distansia_total_km=Decimal('2'), tarifa=Decimal('2'),
            status='simu')

    def _user(self, naran, grupu):
        user = User.objects.create_user(naran, password='x-Pw-12345', first_name=naran.title())
        user.groups.add(Group.objects.get(name=grupu))
        return user

    def _driver(self, naran, plat):
        return tb_driver.objects.create(troka_password=False,
            user=self._user(naran, 'Driver'), naran_kompletu=naran.title(), data_moris='1990-01-01', hela_fatin='Dili',
            email=f'{naran}@example.com', numeru_telefone='1', merek_motor='Honda', naran_motor='Beat', plat_motor=plat,
            tipu_sim='A1', numeru_sim=plat, foto_driver='driver/foto/x.png', status='antar', kor='#e6194b')

    def _haruka(self, user, **dadus):
        self.client.force_login(user)
        return self.client.post(reverse('chat_haruka', args=[self.pedidu.pk]), dadus)

    def _json(self, user):
        self.client.force_login(user)
        return self.client.get(reverse('chat_json', args=[self.pedidu.pk]))

    def test_teks_kliente_ba_driver_no_lee_ona(self):
        self.assertEqual(self._haruka(self.kliente, tipu='teks', teks="  Ha'u hein iha ne'e  ").status_code, 200)
        # Driver: notifikasaun chat foun iha dashboard
        self.client.force_login(self.driver.user)
        j = self.client.get(reverse('driver_pedidu_json')).json()
        self.assertEqual(j['chat'], 1)
        self.assertEqual(j['chat_url'], reverse('chat_pajina', args=[self.pedidu.pk]))
        # Ikon chat iha header: badge 1 + mensajem ikus ba notifikasaun (klik = pájina chat)
        j = self.client.get(reverse('chat_foun_json')).json()
        self.assertEqual(j['n'], 1)
        self.assertEqual(j['ikus']['url'], reverse('chat_pajina', args=[self.pedidu.pk]))
        self.assertEqual(j['ikus']['teks'], "Ha'u hein iha ne'e")
        # Driver loke chat: haree mensajem, sai 'lee ona'
        j = self._json(self.driver.user).json()
        self.assertEqual([(m['teks'], m['ita'], m['husi']) for m in j['mensajem']], [("Ha'u hein iha ne'e", False, 'kliente')])
        self.assertTrue(j['bele_haruka'])
        self.assertEqual(self.client.get(reverse('driver_pedidu_json')).json()['chat'], 0)
        # Kliente haree ✓ (lee ona); driver hatán -> kliente simu notifikasaun chat
        self.assertEqual(self._json(self.kliente).json()['lee_to_o'], j['mensajem'][0]['id'])
        self._haruka(self.driver.user, tipu='teks', teks='OK')
        self.client.force_login(self.kliente)
        p = self.client.get(reverse('pedidu_kliente_json')).json()['pedidu'][0]
        self.assertEqual(p['chat'], 1)

    def test_ema_seluk_la_bele_haree_ka_haruka(self):
        self._haruka(self.kliente, tipu='teks', teks='segredu')
        for user in (self.kliente_seluk, self.driver_seluk.user):
            self.assertEqual(self._json(user).status_code, 403)
            self.assertEqual(self._haruka(user, tipu='teks', teks='hi').status_code, 403)
        self.assertEqual(self.pedidu.mensajem.count(), 1)

    def test_admin_staff_la_bele_haree_chat(self):
        """Chat ba kliente no driver pedidu ne'e de'it: Admin/Staff mós la bele lee."""
        r = self._haruka(self.kliente, tipu='audio', arkivu=SimpleUploadedFile('v.ogg', b'OggS' + b'\x00' * 50, 'audio/ogg'))
        url = r.json()['mensajem']['url']
        self.assertEqual(self._json(self.admin).status_code, 403)
        self.assertEqual(self._haruka(self.admin, tipu='teks', teks='hi').status_code, 403)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertNotContains(self.client.get(reverse('pedidu_detail', args=[self.pedidu.pk])), 'id="chat"')

    def test_driver_sama_kliente_seluk_chat_la_kahur(self):
        """Driver ida, pedidu rua (kliente rua): kada chat ba kliente ne'ebé halo pedidu ne'e de'it."""
        pedidu_2 = tb_pedidu.objects.create(
            kliente=self.kliente_seluk, driver=self.driver, foti_lat=-8.55, foti_lng=125.57, destinu_lat=-8.6,
            destinu_lng=125.6, distansia_km=Decimal('1'), distansia_total_km=Decimal('1'), tarifa=Decimal('1'),
            status='simu')
        self._haruka(self.kliente, tipu='teks', teks='husi Ana')
        self.client.force_login(self.kliente_seluk)
        self.client.post(reverse('chat_haruka', args=[pedidu_2.pk]), {'tipu': 'teks', 'teks': 'husi Beatriz'})
        # Kliente ida-idak la bele loke chat pedidu kliente seluk
        self.assertEqual(self.client.get(reverse('chat_json', args=[self.pedidu.pk])).status_code, 403)
        self.client.force_login(self.kliente)
        self.assertEqual(self.client.get(reverse('chat_json', args=[pedidu_2.pk])).status_code, 403)
        # Driver haree chat rua, maibé separadu tuir pedidu
        self.client.force_login(self.driver.user)
        teks_1 = [m['teks'] for m in self.client.get(reverse('chat_json', args=[self.pedidu.pk])).json()['mensajem']]
        teks_2 = [m['teks'] for m in self.client.get(reverse('chat_json', args=[pedidu_2.pk])).json()['mensajem']]
        self.assertEqual((teks_1, teks_2), (['husi Ana'], ['husi Beatriz']))

    def _hamoos(self, user, pk, modu):
        self.client.force_login(user)
        return self.client.post(reverse('chat_hamoos', args=[pk]), {'modu': modu})

    def test_hamoos_mensajem(self):
        import os
        teks = self._haruka(self.kliente, tipu='teks', teks='Alamat sala').json()['mensajem']['id']
        self._haruka(self.kliente, tipu='audio', duru=3, arkivu=SimpleUploadedFile('v.ogg', b'OggS' + b'\x00' * 50, 'audio/ogg'))
        voz = self.pedidu.mensajem.get(tipu='audio')
        dalan = voz.arkivu.path
        # Ema seluk / Admin / parte seluk la bele hamoos ba hotu
        for user in (self.kliente_seluk, self.driver_seluk.user, self.admin):
            self.assertEqual(self._hamoos(user, teks, 'hau').status_code, 403)
        self.assertEqual(self._hamoos(self.driver.user, teks, 'hotu').status_code, 400)
        # Ba hotu: testu no file lakon, driver haree "hamoos ona", la sura hanesan mensajem foun
        self.assertEqual(self._hamoos(self.kliente, teks, 'hotu').status_code, 200)
        self.assertEqual(self._hamoos(self.kliente, voz.pk, 'hotu').status_code, 200)
        self.assertFalse(os.path.exists(dalan))
        self.client.force_login(self.driver.user)
        self.assertEqual(self.client.get(reverse('chat_foun_json')).json()['n'], 0)
        self.assertContains(self.client.get(reverse('chat_lista')), 'Mensajem hamoos ona')
        # Hamoos molok driver lee: kliente la haree ✓ sala
        ok = self._haruka(self.kliente, tipu='teks', teks='Loos').json()['mensajem']['id']
        self.assertEqual(self._json(self.kliente).json()['lee_to_o'], 0)
        j = self._json(self.driver.user).json()
        self.assertEqual([m['hamoos'] for m in j['mensajem']], [True, True, False])
        self.assertNotContains(self._json(self.driver.user), 'Alamat sala')
        # Remata ona: ba ha'u de'it
        self.pedidu.status = 'remata'
        self.pedidu.save()
        self.assertEqual(self._hamoos(self.kliente, ok, 'hotu').status_code, 400)
        self.assertEqual(self._hamoos(self.kliente, ok, 'hau').status_code, 200)
        self.assertNotIn(ok, [m['id'] for m in self._json(self.kliente).json()['mensajem']])
        self.assertIn(ok, [m['id'] for m in self._json(self.driver.user).json()['mensajem']])

    def test_foto_kompresa_iha_folder_privadu(self):
        import os
        from django.conf import settings
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (3000, 2000), 'red').save(buf, 'PNG')
        r = self._haruka(self.kliente, tipu='foto', arkivu=SimpleUploadedFile('a.png', buf.getvalue(), 'image/png'))
        self.assertEqual(r.status_code, 200, r.content)
        m = self.pedidu.mensajem.get()
        self.assertTrue(m.arkivu.name.endswith('.jpg'))
        self.assertTrue(os.path.abspath(m.arkivu.path).startswith(os.path.abspath(CHAT_TEST)))      # la'ós iha MEDIA_ROOT
        self.assertFalse(os.path.abspath(m.arkivu.path).startswith(os.path.abspath(settings.MEDIA_ROOT)))
        with Image.open(m.arkivu.path) as img:
            self.assertEqual(max(img.size), 1280)                                                    # kompresa
        url = r.json()['mensajem']['url']
        self.client.force_login(self.driver.user)
        r = self.client.get(url)
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'image/jpeg'))
        r.close()
        self.client.force_login(self.driver_seluk.user)
        self.assertEqual(self.client.get(url).status_code, 404)                                     # driver seluk la bele
        # File la'ós foto: la aseita
        r = self._haruka(self.kliente, tipu='foto', arkivu=SimpleUploadedFile('a.jpg', b'<html>', 'image/jpeg'))
        self.assertEqual(r.status_code, 400)

    def test_voz_koko_husi_bytes(self):
        webm = b'\x1aE\xdf\xa3' + b'\x00' * 200
        r = self._haruka(self.driver.user, tipu='audio', duru='95', arkivu=SimpleUploadedFile('v.webm', webm, 'audio/webm'))
        self.assertEqual(r.status_code, 200, r.content)
        m = self.pedidu.mensajem.get()
        self.assertEqual((m.tipu, m.duru), ('audio', 60))          # maksimu segundu 60
        self.client.force_login(self.kliente)
        resposta = self.client.get(r.json()['mensajem']['url'])
        self.assertEqual(resposta['Content-Type'], 'audio/webm')
        resposta.close()
        r = self._haruka(self.driver.user, tipu='audio', arkivu=SimpleUploadedFile('v.webm', b'<script>x</script>', 'audio/webm'))
        self.assertEqual(r.status_code, 400)

    def test_pedidu_remata_chat_taka(self):
        self._haruka(self.kliente, tipu='teks', teks='halo')
        self.pedidu.status = 'remata'
        self.pedidu.save()
        self.assertEqual(self._haruka(self.kliente, tipu='teks', teks='tan').status_code, 400)
        j = self._json(self.kliente).json()
        self.assertFalse(j['bele_haruka'])
        self.assertEqual(len(j['mensajem']), 1)                    # istóriku sei bele lee

    def test_spam_limitadu(self):
        for i in range(20):
            self._haruka(self.kliente, tipu='teks', teks=f'm{i}')
        self.assertEqual(self._haruka(self.kliente, tipu='teks', teks='barak').status_code, 429)

    def test_hamoos_foto_voz_tuan(self):
        import os
        from datetime import timedelta
        from django.utils import timezone
        from .chat import hamoos_chat_tuan
        from .models import tb_mensajem
        self._haruka(self.kliente, tipu='audio', arkivu=SimpleUploadedFile('v.ogg', b'OggS' + b'\x00' * 50, 'audio/ogg'))
        self._haruka(self.kliente, tipu='teks', teks='rai nafatin')
        dalan = self.pedidu.mensajem.get(tipu='audio').arkivu.path
        self.assertEqual(hamoos_chat_tuan(), 0)                    # pedidu sei la'o
        self.pedidu.status = 'remata'
        self.pedidu.save()
        tb_mensajem.objects.update(data=timezone.now() - timedelta(days=31))
        self.assertEqual(hamoos_chat_tuan(), 1)
        self.assertFalse(os.path.exists(dalan))
        self.assertEqual(self.pedidu.mensajem.get(tipu='teks').teks, 'rai nafatin')

    def test_chat_mosu_depois_driver_simu(self):
        """Pedidu foun (pendente): menu chat seidauk iha. Driver simu: chat mosu ba kliente no driver."""
        self.pedidu.status = 'pendente'
        self.pedidu.save()
        url = reverse('pedidu_detail', args=[self.pedidu.pk])
        url_chat = reverse('chat_pajina', args=[self.pedidu.pk])
        for user in (self.kliente, self.driver.user):
            self.client.force_login(user)
            r = self.client.get(url)
            self.assertNotContains(r, 'id="chat"')
            self.assertNotContains(r, f'href="{url_chat}"')
            self.assertEqual(self.client.get(url_chat).status_code, 403)
            self.assertNotContains(self.client.get(reverse('chat_lista')), url_chat)
            self.assertEqual(self._json(user).status_code, 403)
            self.assertEqual(self._haruka(user, tipu='teks', teks='hi').status_code, 403)
        self.client.force_login(self.driver.user)
        self.assertNotContains(self.client.get(reverse('driver_dashboard')), url_chat)
        # Driver simu pedidu -> chat mosu
        self.client.post(reverse('pedidu_simu', args=[self.pedidu.pk]))
        self.pedidu.refresh_from_db()
        self.assertEqual(self.pedidu.status, 'simu')
        for user in (self.kliente, self.driver.user):
            self.client.force_login(user)
            r = self.client.get(url)
            # Mapa la iha chat ona: butaun ba pájina chat rasik
            self.assertNotContains(r, 'id="chat"')
            self.assertContains(r, f'href="{url_chat}"')
            self.assertContains(self.client.get(url_chat), 'id="chat"')
            self.assertContains(self.client.get(reverse('chat_lista')), url_chat)
            self.assertEqual(self._haruka(user, tipu='teks', teks='halo').status_code, 200)
        self.client.force_login(self.driver.user)
        self.assertContains(self.client.get(reverse('driver_dashboard')), url_chat)

    def test_pedidu_rejeita_ka_kansela_molok_simu_la_iha_chat(self):
        for status in ('rejeita', 'kansela'):
            self.pedidu.status = status
            self.pedidu.save()
            self.assertEqual(self._json(self.kliente).status_code, 403)
            self.assertNotContains(self.client.get(reverse('pedidu_detail', args=[self.pedidu.pk])), 'id="chat"')

    def test_menu_chat_mosu_de_it_se_iha_order(self):
        """Seidauk iha order (ka order pendente): menu chat la mosu. Driver simu order: menu chat mosu."""
        url_lista = reverse('chat_lista')
        self.pedidu.status = 'pendente'
        self.pedidu.save()
        for user in (self.kliente, self.driver.user):
            self.client.force_login(user)
            r = self.client.get(reverse('lista_pedidu'))
            self.assertContains(r, 'id="chat-header" hidden')
            self.assertNotContains(r, f'<a href="{url_lista}" class="menu-okos-item')
            self.assertFalse(self.client.get(reverse('chat_foun_json')).json()['hatudu'])
        self.pedidu.status = 'simu'
        self.pedidu.save()
        for user in (self.kliente, self.driver.user):
            self.client.force_login(user)
            r = self.client.get(reverse('lista_pedidu'))
            self.assertNotContains(r, 'id="chat-header" hidden')
            self.assertContains(r, f'<a href="{url_lista}" class="menu-okos-item')
            self.assertTrue(self.client.get(reverse('chat_foun_json')).json()['hatudu'])
        # Order remata: menu chat mosu nafatin (istoriku chat)
        self.pedidu.status = 'remata'
        self.pedidu.save()
        for user in (self.kliente, self.driver.user):
            self.client.force_login(user)
            self.assertTrue(self.client.get(reverse('chat_foun_json')).json()['hatudu'])
            self.assertContains(self.client.get(reverse('chat_lista')), reverse('chat_pajina', args=[self.pedidu.pk]))

    def test_pajina_chat_rasik(self):
        """Chat iha pájina rasik (la'ós iha mapa); mapa iha butaun layar tomak + Fila ba Mapa."""
        url_chat = reverse('chat_pajina', args=[self.pedidu.pk])
        self.client.force_login(self.driver.user)
        r = self.client.get(url_chat)
        for xave in ('id="chat"', 'js/chat.js', reverse('chat_haruka', args=[self.pedidu.pk]), 'chat-lalais-btn',
                     reverse('pedidu_detail', args=[self.pedidu.pk])):
            self.assertContains(r, xave)
        r = self.client.get(reverse('pedidu_detail', args=[self.pedidu.pk]))
        self.assertNotContains(r, 'js/chat.js')
        for xave in ('id="mapa-penuh-btn"', 'id="mapa-fila-btn"', 'id="chat-header"'):
            self.assertContains(r, xave)
        # Ema seluk la bele loke chat ka haree iha lista
        self.client.force_login(self.kliente_seluk)
        self.assertEqual(self.client.get(url_chat).status_code, 403)
        self.assertNotContains(self.client.get(reverse('chat_lista')), url_chat)
        self.assertEqual(self.client.get(reverse('chat_foun_json')).json()['n'], 0)
        self.assertEqual(self.client.get(reverse('pedidu_detail', args=[self.pedidu.pk])).status_code, 403)



@override_settings(ZONA_PISAH=False, MEDIA_ROOT=MEDIA_TEST, ALLOWED_HOSTS=['*'], LOGIN_KONFIRMA_EMAIL=False)
class SeguransaTest(TestCase):
    """Seguransa: password driver aleatóriu, dokumentu driver privadu, naran file aleatóriu."""

    def setUp(self):
        for naran in ('Admin', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.admin = User.objects.create_user('adm-s', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))
        self.kliente = User.objects.create_user('kl-s', password='x-Kli-12345')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))

    def _driver_foun(self, email, plat):
        self.client.force_login(self.admin)
        dadus = dadus_driver(email=email, plat_motor=plat, numeru_sim=plat)
        r = self.client.post(reverse('driver_foun'), dadus)
        self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
        driver = tb_driver.objects.get(email=email)
        # Mensajem password: '<testu> <email>: <password>'
        password = [str(m) for m in r.wsgi_request._messages if email in str(m)]
        return driver, password

    @override_settings(DRIVER_PASSWORD_BASE='')      # .env la iha password default: aleatóriu
    def test_password_driver_aleatoriu_no_hatudu_dala_ida(self):
        from django.conf import settings
        d1, msg1 = self._driver_foun('d1@example.com', 'DL 11')
        d2, msg2 = self._driver_foun('d2@example.com', 'DL 22')
        pw1 = msg1[-1].rsplit(': ', 1)[-1]
        pw2 = msg2[-1].rsplit(': ', 1)[-1]
        self.assertEqual(len(pw1), 10)
        self.assertTrue(d1.troka_password)                               # login dahuluk: tenke troka password
        self.assertNotEqual(pw1, pw2)                                    # driver ida-idak password rasik
        self.assertTrue(d1.user.check_password(pw1))
        self.assertFalse(d1.user.check_password(settings.DRIVER_PASSWORD_TUAN))
        self.assertNotContains(self.client.get(reverse('driver_foun')), settings.DRIVER_PASSWORD_TUAN)
        # Reset: password aleatóriu foun (la'ós password antigu hanesan)
        r = self.client.post(reverse('driver_reset_password', args=[d1.pk]))
        pw_foun = [str(m) for m in r.wsgi_request._messages if 'd1@example.com' in str(m)][-1].rsplit(': ', 1)[-1]
        d1.user.refresh_from_db()
        self.assertTrue(d1.user.check_password(pw_foun))
        self.assertNotEqual(pw_foun, pw1)

    @override_settings(DRIVER_PASSWORD_BASE='Default-Drv-2026')
    def test_password_default_husi_env_tenke_troka(self):
        """Password default (.env DRIVER_PASSWORD_BASE): driver foun / reset hetan password ne'e; tama ho password
        default -> tenke troka uluk (dashboard taka); password foun la bele hanesan default."""
        d1, msg = self._driver_foun('d1@example.com', 'DL 11')
        self.assertTrue(d1.user.check_password('Default-Drv-2026'))
        self.assertTrue(msg[-1].endswith('Default-Drv-2026'))
        d1.troka_password = False            # maske flag la ativu: tama ho password default = tenke troka
        d1.save(update_fields=['troka_password'])
        self.client.logout()
        r = self.client.post(reverse('login'), {'username': 'd1@example.com', 'password': 'Default-Drv-2026'})
        self.assertEqual(r.status_code, 302)
        d1.refresh_from_db()
        self.assertTrue(d1.troka_password)
        self.assertRedirects(self.client.get(reverse('driver_dashboard')), reverse('troka_password'),
                             fetch_redirect_response=False)
        # Password foun hanesan default: la bele
        r = self.client.post(reverse('troka_password'), {
            'old_password': 'Default-Drv-2026', 'new_password1': 'Default-Drv-2026', 'new_password2': 'Default-Drv-2026'})
        self.assertEqual(r.status_code, 200)
        d1.refresh_from_db()
        self.assertTrue(d1.troka_password)
        # Password rasik foun: dashboard loke
        r = self.client.post(reverse('troka_password'), {
            'old_password': 'Default-Drv-2026', 'new_password1': 'Rasik-Pass-2026x', 'new_password2': 'Rasik-Pass-2026x'})
        self.assertRedirects(r, reverse('driver_dashboard'), fetch_redirect_response=False)
        r = self.client.get(reverse('driver_dashboard'))     # la redirect ba troka password tan (depozitu: regra seluk)
        self.assertNotEqual(r.get('Location'), reverse('troka_password'))
        # Reset husi admin: password default fali + tenke troka
        self.client.force_login(self.admin)
        self.client.post(reverse('driver_reset_password', args=[d1.pk]))
        d1.refresh_from_db()
        self.assertTrue(d1.user.check_password('Default-Drv-2026') and d1.troka_password)

    @override_settings(DRIVER_PASSWORD_BASE='Default-Drv-2026')
    def test_password_default_app_driver_tenke_troka(self):
        from rest_framework.test import APIClient
        d1, _ = self._driver_foun('d1@example.com', 'DL 11')
        tb_driver.objects.filter(pk=d1.pk).update(troka_password=False, status='aktivu')
        api = APIClient()
        r = api.post('/api/v1/auth/driver/login/', {'email': 'd1@example.com', 'password': 'Default-Drv-2026'},
                     format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['user']['troka_password'])
        api.credentials(HTTP_AUTHORIZATION='Token ' + r.json()['token'])
        r = api.post('/api/v1/auth/troka-password/', {'password_tuan': 'Default-Drv-2026',
                                                     'password_foun': 'Default-Drv-2026'}, format='json')
        self.assertEqual(r.status_code, 400)
        r = api.post('/api/v1/auth/troka-password/', {'password_tuan': 'Default-Drv-2026',
                                                     'password_foun': 'Rasik-Pass-2026x'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        d1.refresh_from_db()
        self.assertFalse(d1.troka_password)

    def test_komandu_buka_driver_ho_password_antigu(self):
        from io import StringIO
        from django.conf import settings
        from django.core.management import call_command
        d1, _ = self._driver_foun('d1@example.com', 'DL 11')
        d1.user.set_password(settings.DRIVER_PASSWORD_TUAN)
        d1.user.save()
        out = StringIO()
        call_command('garante_password_driver', stdout=out)
        self.assertIn('d1@example.com', out.getvalue())
        call_command('garante_password_driver', '--troka', stdout=StringIO())
        d1.user.refresh_from_db()
        self.assertFalse(d1.user.check_password(settings.DRIVER_PASSWORD_TUAN))

    def test_driver_troka_foto_profile(self):
        import os
        d1, _ = self._driver_foun('d1@example.com', 'DL 11')
        d2, _ = self._driver_foun('d2@example.com', 'DL 22')
        for d in (d1, d2):
            tb_driver.objects.filter(pk=d.pk).update(troka_password=False)
        d1.refresh_from_db()
        tuan, foto_d2 = d1.foto_driver.path, d2.foto_driver.name
        from .depozitu import aumenta_depozitu
        aumenta_depozitu(d1, Decimal('5'))                             # saldo 0 = pajina bloku
        buf = io.BytesIO()
        exif = Image.Exif()
        exif[0x0112] = 6                    # telemovel: foto dada (rotasaun 90)
        Image.new('RGB', (3000, 2000), 'blue').save(buf, 'JPEG', exif=exif)
        self.client.force_login(d1.user)
        r = self.client.post(reverse('driver_foto'), {
            'foto_driver': SimpleUploadedFile('hau.jpg', buf.getvalue(), 'image/jpeg'), 'plat_motor': 'XX 9'})
        self.assertRedirects(r, reverse('driver_dashboard'), fetch_redirect_response=False)
        d1.refresh_from_db()
        self.assertEqual(d1.plat_motor, 'DL 11')                       # foto de'it mak troka
        self.assertFalse(os.path.exists(tuan))
        with Image.open(d1.foto_driver.path) as img:
            self.assertEqual((img.size, len(img.getexif())), ((533, 800), 0))
        r = self.client.get(reverse('driver_dashboard'))
        self.assertEqual((r.status_code, r.headers.get('Location')), (200, None))
        self.assertContains(r, 'action="%s"' % reverse('driver_foto'))
        # File la'ós foto: foto uluk nafatin
        atual = d1.foto_driver.name
        self.client.post(reverse('driver_foto'), {'foto_driver': SimpleUploadedFile('x.jpg', b'<html>', 'image/jpeg')})
        self.client.post(reverse('driver_foto'))
        d1.refresh_from_db()
        d2.refresh_from_db()
        self.assertEqual((d1.foto_driver.name, d2.foto_driver.name), (atual, foto_d2))
        # Kliente la bele
        self.client.force_login(self.kliente)
        self.client.post(reverse('driver_foto'), {'foto_driver': foto()})
        d1.refresh_from_db()
        self.assertEqual(d1.foto_driver.name, atual)

    def test_dokumentu_driver_privadu_naran_aleatoriu(self):
        d1, _ = self._driver_foun('d1@example.com', 'DL 11')
        d2, _ = self._driver_foun('d2@example.com', 'DL 22')
        sim = d1.foto_sim.name
        self.assertTrue(sim.startswith('driver/sim/'))
        self.assertNotIn('s.png', sim)                                 # naran file orijinál la sai
        url = '/media/' + sim
        foto = '/media/' + d1.foto_driver.name
        painel = {'HTTP_X_ZONA': 'painel'}   # zona painel (ZONA_PISAH=False: zona husi header X-Zona)
        # Driver seluk (zona painel) no kliente: la bele loke SIM driver ida ne'e
        self.client.force_login(d2.user)
        self.assertEqual(self.client.get(url, **painel).status_code, 404)
        self.client.force_login(self.kliente)
        self.assertEqual(self.client.get(url).status_code, 404)
        # Driver na'in rasik no admin (zona painel): bele
        for user in (d1.user, self.admin):
            self.client.force_login(user)
            r = self.client.get(url, **painel)
            self.assertEqual(r.status_code, 200, user)
            r.close()
        # Foto driver (iha mapa kliente): kliente bele haree
        self.client.force_login(self.kliente)
        r = self.client.get(foto)
        self.assertEqual(r.status_code, 200)
        r.close()
        self.client.logout()
        self.assertEqual(self.client.get(foto).status_code, 404)



@override_settings(ZONA_PISAH=False)
class MultaKanselaTest(TestCase):
    """Multa kansela depois driver simu: driver = kurangu depozitu; kliente = deve (tuir id pedidu),
    selu ba driver iha pedidu tuir mai (driver klik Lunas) -> lista kliente fila ba $0."""

    def setUp(self):
        from .depozitu import aumenta_depozitu
        for naran in ('Driver', 'Kliente', 'Admin'):
            Group.objects.get_or_create(name=naran)
        self.kliente = User.objects.create_user('ana', password='x-Kli-12345', first_name='Ana')
        self.kliente.groups.add(Group.objects.get(name='Kliente'))
        self.d1 = self._driver('budi', 'DL 1')
        self.d2 = self._driver('carlos', 'DL 2')
        for d in (self.d1, self.d2):
            aumenta_depozitu(d, Decimal('10'))

    def _driver(self, naran, plat):
        user = User.objects.create_user(naran, password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        return tb_driver.objects.create(troka_password=False,
            user=user, naran_kompletu=naran.title(), data_moris='1990-01-01', hela_fatin='Dili',
            email=f'{naran}@example.com', numeru_telefone='1', merek_motor='Honda', naran_motor='Beat', plat_motor=plat,
            tipu_sim='A1', numeru_sim=plat, foto_driver='driver/foto/x.png', status='aktivu',
            latitude=-8.55, longitude=125.57, kor='#e6194b')

    def _bokin(self, driver):
        self.client.force_login(self.kliente)
        self.client.post(reverse('bokin', args=[driver.pk]), {
            'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.56, 'destinu_lng': 125.58,
            'destinu_deskrisaun': 'Pasar', 'tipu_viajen': 'ba_deit'})
        return tb_pedidu.objects.filter(kliente=self.kliente).order_by('-pk').first()

    def _simu(self, driver, pedidu):
        self.client.force_login(driver.user)
        self.client.post(reverse('pedidu_simu', args=[pedidu.pk]))
        pedidu.refresh_from_db()

    def _saldo(self, driver):
        from .models import tb_depozitu
        return tb_depozitu.objects.get(driver=driver).saldo

    def test_kansela_molok_simu_la_iha_multa(self):
        p = self._bokin(self.d1)
        self.client.post(reverse('pedidu_kansela', args=[p.pk]), {'kansela_razaun': 'muda_planu'})
        p.refresh_from_db()
        self.assertEqual((p.status, p.multa), ('kansela', Decimal('0')))

    def test_kliente_kansela_deve_selu_iha_pedidu_tuir_mai(self):
        from .multa import total_deve
        # 1) Kliente kansela depois driver simu -> deve $0.50 (pedidu ne'e)
        p1 = self._bokin(self.d1)
        self._simu(self.d1, p1)
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('pedidu_detail', args=[p1.pk]))
        self.assertContains(r, '$0.50')                                  # avizu molok kansela
        self.client.post(reverse('pedidu_kansela', args=[p1.pk]), {'kansela_razaun': 'muda_planu'})
        p1.refresh_from_db()
        self.assertEqual((p1.multa, p1.multa_lunas), (Decimal('0.50'), False))
        self.assertEqual(self._saldo(self.d1), Decimal('10'))           # driver la kurangu
        r = self.client.get(reverse('lista_pedidu'))
        self.assertContains(r, '-$0.50')
        self.assertContains(r, 'id="multa-deve"')
        # 2) Kliente order fali (driver seluk): avizu iha pájina bokin; multa tama pedidu foun
        self.assertContains(self.client.get(reverse('driver_detail', args=[self.d2.pk])), 'multa-deve')
        p2 = self._bokin(self.d2)
        p1.refresh_from_db()
        self.assertEqual(p1.multa_selu_iha, p2)
        # 3) Driver simu: haree multa, la bele hahú viajen molok Lunas
        self._simu(self.d2, p2)
        self.assertContains(self.client.get(reverse('pedidu_detail', args=[p2.pk])), 'id="multa-hein"')
        self.client.post(reverse('pedidu_kaer', args=[p2.pk]))
        p2.refresh_from_db()
        self.assertEqual(p2.status, 'simu')
        # 4) Driver simu osan -> Lunas: driver rai metade, admin metade ($0.25) kurangu husi depozitu driver ne'e
        self.client.post(reverse('pedidu_multa_lunas', args=[p2.pk]))
        p1.refresh_from_db()
        self.assertTrue(p1.multa_lunas)
        self.assertEqual(self._saldo(self.d2), Decimal('9.75'))
        self.client.post(reverse('pedidu_kaer', args=[p2.pk]))
        p2.refresh_from_db()
        self.assertEqual(p2.status, 'kaer')
        # 5) Lista kliente: multa fila ba $0.00 (Lunas)
        self.assertEqual(total_deve(self.kliente), 0)
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('lista_pedidu'))
        self.assertNotContains(r, '-$0.50')
        self.assertContains(r, '$0.00')
        self.assertNotContains(r, 'id="multa-deve"')

    def test_pedidu_foun_kansela_molok_selu_multa_fila(self):
        p1 = self._bokin(self.d1)
        self._simu(self.d1, p1)
        self.client.force_login(self.kliente)
        self.client.post(reverse('pedidu_kansela', args=[p1.pk]), {'kansela_razaun': 'muda_planu'})
        p2 = self._bokin(self.d2)
        self.client.post(reverse('pedidu_kansela', args=[p2.pk]), {'kansela_razaun': 'muda_planu'})   # molok simu
        p1.refresh_from_db()
        self.assertIsNone(p1.multa_selu_iha)            # multa fila ba kliente, sei deve
        self.assertFalse(p1.multa_lunas)
        p3 = self._bokin(self.d2)
        p1.refresh_from_db()
        self.assertEqual(p1.multa_selu_iha, p3)

    def test_multa_setor_driver_fahe_metade(self):
        from .multa import parte_admin
        from .models import tb_depozitu
        self.assertEqual(parte_admin(Decimal('0.50')), Decimal('0.25'))
        # Driver Setor la iha depozitu: driver kansela depois simu -> multa sai deve (saldo negativu)
        tb_depozitu.objects.filter(driver=self.d1).delete()
        self.d1.modu_selu = 'setor'
        self.d1.save(update_fields=['modu_selu'])
        p = self._bokin(self.d1)
        self._simu(self.d1, p)
        self.client.post(reverse('pedidu_kansela_driver', args=[p.pk]), {'kansela_razaun': 'motor_aat'})
        p.refresh_from_db()
        self.assertEqual(p.status, 'kansela')
        dep = tb_depozitu.objects.get(driver=self.d1)
        self.assertGreater(p.multa, 0)
        self.assertEqual(dep.saldo, -p.multa)
        self.assertEqual(dep.tenke_setor, p.multa)
        self.assertFalse(dep.bloku)                 # deve ohin: seidauk bloku

    def test_driver_kansela_depois_simu_kurangu_depozitu(self):
        from .models import tb_transasaun
        p = self._bokin(self.d1)
        self._simu(self.d1, p)
        r = self.client.get(reverse('pedidu_detail', args=[p.pk]))
        self.assertContains(r, '$0.50')                                  # avizu molok kansela
        self.client.post(reverse('pedidu_kansela_driver', args=[p.pk]), {'kansela_razaun': 'motor_aat'})
        p.refresh_from_db()
        self.assertEqual((p.status, p.multa, p.multa_lunas), ('kansela', Decimal('0.50'), True))
        self.assertEqual(self._saldo(self.d1), Decimal('9.50'))
        self.assertTrue(tb_transasaun.objects.filter(pedidu=p, tipu='multa', montante=Decimal('-0.50')).exists())
        self.assertEqual(self.kliente.pedidu.filter(multa__gt=0, multa_lunas=False).count(), 0)   # kliente la deve

    def test_driver_kansela_molok_simu_la_iha_multa(self):
        p = self._bokin(self.d1)
        self.client.force_login(self.d1.user)
        self.client.post(reverse('pedidu_kansela_driver', args=[p.pk]), {'kansela_razaun': 'halangan'})
        p.refresh_from_db()
        self.assertEqual(p.multa, Decimal('0'))
        self.assertEqual(self._saldo(self.d1), Decimal('10'))

    def test_admin_troka_folin_multa(self):
        from .models import tb_multa_kansela
        from .multa import multa_ba
        admin = User.objects.create_user('adm-m', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        # Menu rasik 'Multa kansela' (la'ós iha pájina Tarifa KM)
        self.assertNotContains(self.client.get(reverse('tarifa_km')), 'multa_kliente')
        r = self.client.get(reverse('multa_kansela'))
        self.assertContains(r, 'name="ojek-multa_kliente" value="0.50"')
        self.assertContains(r, 'name="taksi-multa_driver" value="0.50"')
        r = self.client.post(reverse('multa_kansela'), {
            'ojek-multa_kliente': '0.75', 'ojek-multa_driver': '1.00',
            'taksi-multa_kliente': '0', 'taksi-multa_driver': '2.00',
        })
        self.assertRedirects(r, reverse('multa_kansela'), fetch_redirect_response=False)
        self.assertEqual(multa_ba('ojek', 'kliente'), Decimal('0.75'))
        self.assertEqual(multa_ba('ojek', 'driver'), Decimal('1.00'))
        self.assertEqual(multa_ba('taksi', 'kliente'), Decimal('0'))
        self.assertEqual(tb_multa_kansela.objects.count(), 2)
        # Folin negativu la aseita; kliente la bele loke menu ne'e
        self.client.post(reverse('multa_kansela'), {'ojek-multa_kliente': '-1', 'ojek-multa_driver': '1',
                                                     'taksi-multa_kliente': '0', 'taksi-multa_driver': '2'})
        self.assertEqual(multa_ba('ojek', 'kliente'), Decimal('0.75'))
        self.client.force_login(self.kliente)
        self.assertNotEqual(self.client.get(reverse('multa_kansela')).status_code, 200)

    def test_admin_troka_tempu_simu(self):
        from .models import pedidu_limite_segundu
        admin = User.objects.create_user('adm-t', password='x-Adm-12345')
        admin.groups.add(Group.objects.get(name='Admin'))
        self.client.force_login(admin)
        self.assertEqual(pedidu_limite_segundu(), 120)                       # padraun minutu 2
        self.assertContains(self.client.get(reverse('tempu_simu')), 'name="minutu"')
        r = self.client.post(reverse('tempu_simu'), {'minutu': '4'})
        self.assertRedirects(r, reverse('tempu_simu'), fetch_redirect_response=False)
        self.assertEqual(pedidu_limite_segundu(), 240)
        self.client.post(reverse('tempu_simu'), {'minutu': '0'})              # la aseita
        self.client.post(reverse('tempu_simu'), {'minutu': '31'})
        self.assertEqual(pedidu_limite_segundu(), 240)
        self.client.force_login(self.kliente)
        self.assertNotEqual(self.client.get(reverse('tempu_simu')).status_code, 200)


@override_settings(ZONA_PISAH=False)
class MapaDriverHotuTest(DriverOnlineDashboardTest):
    """Mapa Driver: driver haree driver online hotu (web + API app); kliente mapa loke ho 'Hotu' uluk."""

    def _koordenada(self, d, lat=-8.55, lng=125.57):
        tb_driver.objects.filter(pk=d.pk).update(latitude=lat, longitude=lng)

    def test_mapa_driver_hatudu_driver_online_hotu(self):
        eu = self._driver('eu-drv', 'ojek', 1, 'DL 21')
        kareta = self._driver('kareta-drv', 'taksi', 2, 'DL 22')
        off = self._driver('off-drv', 'ojek', 30, 'DL 23')        # GPS tuan: la mosu
        for d in (eu, kareta, off):
            self._koordenada(d)
        self.client.force_login(eu.user)
        self.assertEqual(self.client.get(reverse('driver_mapa_hotu')).status_code, 200)
        j = self.client.get(reverse('driver_mapa_hotu_json')).json()
        naran = {d['naran']: d for d in j['driver']}
        self.assertEqual(set(naran), {'Eu-Drv', 'Kareta-Drv'})
        self.assertTrue(naran['Eu-Drv']['eu'])
        self.assertFalse(naran['Kareta-Drv']['eu'])
        self.assertEqual(naran['Kareta-Drv']['kategoria'], 'taksi')

    def test_kliente_la_bele_loke_mapa_driver(self):
        user = User.objects.create_user('kli-map', password='x-Kli-12345')
        user.groups.add(Group.objects.get(name='Kliente'))
        self.client.force_login(user)
        self.assertNotEqual(self.client.get(reverse('driver_mapa_hotu_json')).status_code, 200)

    def test_api_mapa_hotu_ba_app_driver(self):
        from rest_framework.test import APIClient
        eu = self._driver('api-drv', 'ojek', 1, 'DL 31')
        self._koordenada(eu)
        api = APIClient()
        api.force_authenticate(eu.user)
        j = api.get(reverse('api_driver_mapa_hotu')).json()
        self.assertEqual([d['naran'] for d in j['driver']], ['Api-Drv'])

    def test_mapa_kliente_iha_kategoria_hotu(self):
        conteudo = open('Main/templates/Home/home.html', encoding='utf-8').read()
        self.assertIn('data-kategoria="hotu"', conteudo)
        self.assertIn("var KATEGORIA = 'hotu';", conteudo)


class RekapSeluLoronTest(DepozituDriverTest):
    """Rekap kada loron: Admin klik Selu ba loron ida -> deve loron ne'e sai $0 (Lunas); seidauk selu = mean."""

    def test_selu_loron_deve_sai_zero_lunas(self):
        from datetime import timedelta
        from django.utils import timezone
        from .depozitu import rekap_loron
        driver = self._driver_ho_depozitu(0)
        driver.modu_selu = 'setor'
        driver.save(update_fields=['modu_selu'])
        from .depozitu import garante_depozitu
        dep = garante_depozitu(driver)
        ontem = timezone.now() - timedelta(days=1)
        for _ in range(4):
            dep.transasaun.create(tipu='tarifa', montante=Decimal('-0.25'), saldo_depois=0)
        dep.transasaun.update(data=ontem)
        dep.saldo = Decimal('-1.00')
        dep.save(update_fields=['saldo'])
        loron = timezone.localtime(ontem).date()
        r = rekap_loron(dep)[0]
        self.assertEqual((r['restu'], r['deve'], r['lunas']), (Decimal('-1.00'), Decimal('1.00'), False))

        self.client.force_login(self.admin)
        pajina = self.client.get(reverse('depozitu_tambah', args=[driver.pk]))
        self.assertContains(pajina, reverse('rekap_selu', args=[driver.pk]))
        response = self.client.post(reverse('rekap_selu', args=[driver.pk]),
                                    {'loron': loron.isoformat(), 'montante': '1.00'})
        self.assertRedirects(response, reverse('depozitu_tambah', args=[driver.pk]), fetch_redirect_response=False)
        dep.refresh_from_db()
        self.assertEqual(dep.saldo, Decimal('0.00'))
        rekap = rekap_loron(dep)
        self.assertEqual(len(rekap), 1)                   # setor tama iha loron ontem, la'ós ohin
        self.assertEqual((rekap[0]['restu'], rekap[0]['lunas']), (Decimal('0.00'), True))
        self.assertFalse(dep.bloku)

    def test_driver_la_bele_selu_rasik(self):
        driver = self._driver_ho_depozitu(5)
        self.client.force_login(driver.user)
        self.client.post(reverse('rekap_selu', args=[driver.pk]), {'loron': '2026-01-01', 'montante': '9'})
        driver.depozitu.refresh_from_db()
        self.assertEqual(driver.depozitu.saldo, Decimal('5'))


class KuranguFixuTest(DepozituDriverTest):
    """Setor bazeia ba osan aplikasaun nian (Motor $0.25 kada viajen), la'ós tarifa kliente tuir distánsia."""

    def test_komandu_hadia_kurangu_antigu(self):
        from django.core.management import call_command
        from .depozitu import garante_depozitu
        driver = self._driver_ho_depozitu(0)
        dep = garante_depozitu(driver)
        for montante in ('-1.50', '-3.25', '-0.25'):        # uluk kurangu tarifa kliente
            dep.transasaun.create(tipu='tarifa', montante=Decimal(montante), saldo_depois=0)
        dep.saldo = Decimal('-5.00')
        dep.save(update_fields=['saldo'])
        call_command('hadia_kurangu_viajen', '--haree', stdout=io.StringIO())
        dep.refresh_from_db()
        self.assertEqual(dep.saldo, Decimal('-5.00'))          # --haree: la muda
        call_command('hadia_kurangu_viajen', stdout=io.StringIO())
        dep.refresh_from_db()
        self.assertEqual(dep.saldo, Decimal('-0.75'))          # 3 kliente x $0.25
        self.assertEqual(set(dep.transasaun.values_list('montante', flat=True)), {Decimal('-0.25')})


class IstorikuLunasTest(DepozituDriverTest):
    """Istóriku: loron (24 oras) selu ona -> tarifa/saldo matak; loron seidauk selu -> mean."""

    def test_istoriku_matak_bainhira_loron_selu_ona(self):
        from datetime import timedelta
        from django.utils import timezone
        from .depozitu import garante_depozitu, marka_lunas
        driver = self._driver_ho_depozitu(0)
        dep = garante_depozitu(driver)
        ontem = dep.transasaun.create(tipu='tarifa', montante=Decimal('-0.25'), saldo_depois=Decimal('-0.25'))
        dep.transasaun.filter(pk=ontem.pk).update(data=timezone.now() - timedelta(days=1))
        ohin = dep.transasaun.create(tipu='tarifa', montante=Decimal('-0.25'), saldo_depois=Decimal('-0.50'))
        lista = {t.pk: t.lunas for t in marka_lunas(dep, dep.transasaun.all())}
        self.assertEqual((lista[ontem.pk], lista[ohin.pk]), (False, False))
        self.client.force_login(self.admin)
        self.client.post(reverse('rekap_selu', args=[driver.pk]), {
            'loron': timezone.localtime(timezone.now() - timedelta(days=1)).date().isoformat(), 'montante': '0.25'})
        lista = {t.pk: t.lunas for t in marka_lunas(dep, dep.transasaun.all())}
        self.assertEqual((lista[ontem.pk], lista[ohin.pk]), (True, False))   # ontem matak, ohin sei mean


@override_settings(ZONA_PISAH=False)
class TarifaKaretaTest(TestCase):
    """Tarifa Kareta tuir merek / modelu: Admin hatama folin 1 KM, 2 KM...; bokin kareta uza folin ne'e."""

    def setUp(self):
        KarTaksiPilihTest.setUp(self)
        Group.objects.get_or_create(name='Admin')
        self.admin = User.objects.create_user('adm-tk', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))

    def _tambah(self, naran='Toyota', folin=('2.00', '3.00', '4.00'), aumenta='1.00', km=None, **extra):
        self.client.force_login(self.admin)
        dadus = {'merek_modelu': naran, 'aumenta_kada_km': aumenta,
                 'modu': 'manual', 'folin': list(folin), 'km': list(km or [str(i) for i in range(1, len(folin) + 1)])}
        dadus.update(extra)
        return self.client.post(reverse('tarifa_kareta_tambah'), dadus)

    def test_tarifa_metru_500m(self):
        # Kareta manuál: 500 m $0.50, 1 km $1.00, depois +$1/km
        from .distansia import folin_tuir_tabela
        from .models import tb_modelu_kareta
        r = self._tambah(naran='Kareta Metru', folin=('0.50', '1.00'), km=('500', '1'), unidade=['m', 'km'])
        self.assertEqual(r.status_code, 302)
        m = tb_modelu_kareta.objects.get(merek_modelu='Kareta Metru')
        self.assertEqual([r.km for r in m.tarifa.all()], [Decimal('0.50'), Decimal('1.00')])
        self.assertEqual(folin_tuir_tabela(0.3, m.tabela()), Decimal('0.50'))
        self.assertEqual(folin_tuir_tabela(0.8, m.tabela()), Decimal('1.00'))
        self.assertEqual(folin_tuir_tabela(3, m.tabela()), Decimal('3.00'))
        self.assertContains(self.client.get(reverse('tarifa_kareta')), '500 m')
        r = self.client.get(reverse('tarifa_kareta_edit', args=[m.pk]))
        self.assertContains(r, 'name="km" value="500"')

    def test_tarifa_foun_loke_ho_modu_manual(self):
        # Tarifa kareta foun: modu Hatama kada km (manuál) hili ona, la'ós otomátiku
        self.client.force_login(self.admin)
        r = self.client.get(reverse('tarifa_kareta_tambah'))
        self.assertContains(r, 'id="modu-manual" name="modu" value="manual" checked')
        self.assertNotContains(r, 'value="otomatiku" checked')

    def test_admin_tambah_edit_hamoos(self):
        from .models import tb_modelu_kareta
        r = self._tambah()
        self.assertRedirects(r, reverse('tarifa_kareta'), fetch_redirect_response=False)
        m = tb_modelu_kareta.objects.get()
        self.assertEqual([(str(t.km), str(t.folin)) for t in m.tarifa.all()], [('1.00', '2.00'), ('2.00', '3.00'), ('3.00', '4.00')])
        lista = self.client.get(reverse('tarifa_kareta'))
        self.assertContains(lista, 'Toyota')
        self.assertContains(lista, '$3.00')
        self._tambah()                                          # naran hanesan: la aseita
        self.assertEqual(tb_modelu_kareta.objects.count(), 1)
        # Aumenta kada KM = 0: folin la sa'e tuir distánsia -> la aseita (tarifa la troka)
        r = self.client.post(reverse('tarifa_kareta_edit', args=[m.pk]), {
            'merek_modelu': 'Toyota', 'aumenta_kada_km': '0',
            'modu': 'manual', 'km': ['1'], 'folin': ['5']})
        self.assertEqual(r.status_code, 200)
        self.assertEqual([str(t.folin) for t in m.tarifa.all()], ['2.00', '3.00', '4.00'])
        self.client.post(reverse('tarifa_kareta_edit', args=[m.pk]), {
            'merek_modelu': 'Toyota', 'aumenta_kada_km': '2',
            'modu': 'manual', 'km': ['1'], 'folin': ['5']})
        self.assertEqual([str(t.folin) for t in m.tarifa.all()], ['5.00'])
        self.client.post(reverse('tarifa_kareta_hamoos', args=[m.pk]))
        self.assertFalse(tb_modelu_kareta.objects.exists())

    def test_kliente_la_bele_loke_tarifa_kareta(self):
        self.client.force_login(self.kliente)
        self.assertNotEqual(self.client.get(reverse('tarifa_kareta')).status_code, 200)

    def test_modelu_tuir_merek(self):
        from .distansia import modelu_kareta
        self._tambah('Avanza')
        self._tambah('Toyota Avanza Veloz')
        self.assertEqual(modelu_kareta('toyota  avanza veloz').merek_modelu, 'Toyota Avanza Veloz')
        self.assertEqual(modelu_kareta('Toyota Avanza 2019').merek_modelu, 'Avanza')
        self.assertIsNone(modelu_kareta('Honda'))

    def test_bokin_kareta_uza_tarifa_merek(self):
        from unittest import mock
        self._tambah('Toyota', folin=('2.00', '3.00', '4.00'), aumenta='1.00')
        with mock.patch('Ojek.views.kalkula_distansia_dalan_km', return_value=2.4):
            KarTaksiPilihTest._post(self, kareta_numero=1)     # Toyota: 2.4 km -> 3 km = $4.00
        self.assertEqual(str(tb_pedidu.objects.get().tarifa), '4.00')
        tb_pedidu.objects.all().delete()
        with mock.patch('Ojek.views.kalkula_distansia_dalan_km', return_value=5):
            KarTaksiPilihTest._post(self, kareta_numero=1)     # liu km ikus: 4.00 + 2 x 1.00
        self.assertEqual(str(tb_pedidu.objects.get().tarifa), '6.00')

    def test_detalle_hatudu_kartaun_kareta_no_folin(self):
        self._tambah('Toyota', folin=('2.50',))
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('driver_detail', args=[self.driver.pk]) + '?kareta=2')
        self.assertContains(r, 'kareta-kartaun')
        self.assertNotContains(r, 'kareta-folin')            # folin 1 KM, 2 KM la hatudu ona (total husi rute)
        self.assertContains(r, 'fa-users')                    # kadeira hatudu nafatin
        self.assertContains(r, 'class="kareta-total mb-1" data-numero="2"')   # total selu kada kareta (JS)
        self.assertContains(r, '2.5')                         # tarifa merek nafatin ba kalkula total (JS)
        self.assertContains(r, 'id="kareta-2" name="kareta_numero" value="2" checked')

    def test_api_estimasaun_tuir_kareta(self):
        from unittest import mock
        from rest_framework.test import APIClient
        self._tambah('Honda', folin=('9.00',))
        api = APIClient()
        api.force_authenticate(self.kliente)
        dadus = {'foti_lat': -8.55, 'foti_lng': 125.57, 'destinu_lat': -8.56, 'destinu_lng': 125.58,
                 'jenis': 'taksi', 'driver': self.driver.pk, 'kareta_numero': 2}
        with mock.patch('api.Kviews.kalkula_distansia_dalan_km', return_value=1):
            j = api.post(reverse('api_estimasaun'), dadus, format='json').json()
        self.assertEqual(j['tarifa'], 9.0)

    def test_rejistu_hatudu_tarifa_iha_sorin_kareta(self):
        self._tambah('Toyota Hilux')
        r = self.client.get(reverse('driver_foun'))
        self.assertContains(r, 'id="lista-modelu"')
        self.assertContains(r, '<option value="Toyota Hilux">')
        self.assertContains(r, 'id="tarifa-motor"')


@override_settings(ZONA_PISAH=False)
class TarifaKaretaModuTest(TestCase):
    """Tarifa Kareta: modu Otomátiku (folin kada 1 KM) no Manuál ho KM desimál."""

    def setUp(self):
        TarifaKaretaTest.setUp(self)

    def test_manual_km_desimal(self):
        from .distansia import folin_tuir_tabela, modelu_kareta
        r = TarifaKaretaTest._tambah(self, 'Toyota', folin=('2.00', '3.50'), km=('1.5', '4'), aumenta='0.50')
        self.assertEqual(r.status_code, 302)
        tab = modelu_kareta('Toyota').tabela()
        self.assertEqual(tab['lista'], [[1.5, 2.0], [4.0, 3.5]])
        self.assertEqual(folin_tuir_tabela(1.2, tab), Decimal('2.0'))     # to'o 1.50 km
        self.assertEqual(folin_tuir_tabela(1.6, tab), Decimal('3.5'))     # 1.50 - 4 km
        self.assertEqual(folin_tuir_tabela(5.2, tab), Decimal('4.50'))    # 4 km + 2 x 0.50

    def test_manual_km_tenke_sae(self):
        from .models import tb_modelu_kareta
        TarifaKaretaTest._tambah(self, 'Toyota', folin=('2.00', '3.00'), km=('3', '2'))
        self.assertFalse(tb_modelu_kareta.objects.exists())

    def test_otomatiku_folin_1km_no_aumenta(self):
        """Otomátiku: 1 KM $6 + aumenta $4 kada KM tan -> 2 KM $10, 3 KM $14, 10 KM $42 (2.3 KM = 3 KM)."""
        from .distansia import folin_tuir_tabela, modelu_kareta
        r = TarifaKaretaTest._tambah(self, 'Hiace', folin=(), km=(), modu='otomatiku', folin_hahu='6.00', aumenta='4.00')
        self.assertEqual(r.status_code, 302)
        tab = modelu_kareta('Toyota Hiace').tabela()
        self.assertEqual((tab['km_hahu'], tab['lista'], tab['aumenta']), (1.0, [[1.0, 6.0]], 4.0))
        self.assertEqual([folin_tuir_tabela(k, tab) for k in (1, 2, 2.3, 3, 10)],
                         [Decimal(x) for x in ('6', '10', '14', '14', '42')])
        edit = self.client.get(reverse('tarifa_kareta_edit', args=[modelu_kareta('Hiace').pk]))
        self.assertContains(edit, 'name="aumenta_kada_km" value="4')
        self.assertContains(edit, 'id="folin-2km"')            # Folin 2 KM: diferensa ho 1 KM = aumenta

    def test_otomatiku_1km_3_2km_5(self):
        """1 KM $3, 2 KM $5 (aumenta $2) -> 3 KM $7, 4 KM $9, 5 KM $11."""
        from .distansia import folin_tuir_tabela, modelu_kareta
        TarifaKaretaTest._tambah(self, 'Avanza', folin=(), km=(), modu='otomatiku', folin_hahu='3.00', aumenta='2.00')
        tab = modelu_kareta('Toyota Avanza').tabela()
        self.assertEqual([folin_tuir_tabela(k, tab) for k in (1, 2, 3, 4, 5)],
                         [Decimal(x) for x in ('3', '5', '7', '9', '11')])

    def test_otomatiku(self):
        """Otomátiku ho aumenta mamuk = folin kada 1 KM de'it: total = folin kada KM x km (1 KM $2, 2 KM $4...)."""
        from .distansia import folin_tuir_tabela, modelu_kareta
        r = TarifaKaretaTest._tambah(self, 'Hilux', folin=(), km=(), modu='otomatiku', km_hahu='1.50',
                                     folin_hahu='2.00', aumenta='')       # km_hahu la uza tan; aumenta mamuk = $2
        self.assertEqual(r.status_code, 302)
        tab = modelu_kareta('Toyota Hilux').tabela()
        self.assertEqual((tab['km_hahu'], tab['aumenta']), (1.0, 2.0))
        self.assertEqual([folin_tuir_tabela(k, tab) for k in (1, 1.4, 2, 3.2, 10)],
                         [Decimal(x) for x in ('2', '4', '4', '8', '20')])
        edit = self.client.get(reverse('tarifa_kareta_edit', args=[modelu_kareta('Hilux').pk]))
        self.assertContains(edit, 'name="folin_hahu" value="2')

    def test_tabela_km_tomak_hanesan_uluk(self):
        from .distansia import folin_tuir_tabela
        tab = {'lista': [[1, 1.0], [2, 1.5], [3, 2.0]], 'aumenta': 0.5}
        self.assertEqual([folin_tuir_tabela(k, tab) for k in (0.3, 1, 2.3, 3, 3.1, 5)],
                         [Decimal(x) for x in ('1', '1', '2', '2', '2.5', '3')])


@override_settings(ZONA_PISAH=False)
class TarifaKaretaCsvTest(TestCase):
    """Tarifa Kareta: Eksporta CSV no Importa fali (edit iha Excel)."""

    def setUp(self):
        TarifaKaretaTest.setUp(self)

    def test_eksporta_no_importa(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import tb_modelu_kareta
        TarifaKaretaTest._tambah(self, 'Toyota', folin=('2.00', '3.50'), km=('1.5', '4'), aumenta='0.50')
        r = self.client.get(reverse('tarifa_kareta_eksporta') + '?formatu=csv')
        teks = r.content.decode('utf-8-sig')
        self.assertIn('Merek / Modelu,Modu', teks)
        self.assertIn('Toyota,manual,1.00,0.50,1.50,2.00', teks)
        # Edit iha Excel (separador ';'): Toyota folin foun + merek foun otomátiku
        csv_foun = '\n'.join([
            'Merek / Modelu;Modu;Distansia Dahuluk (km);Aumenta kada KM ($);KM;Folin ($)',
            'Toyota;manual;1;0.50;1.5;2.50',
            'Toyota;manual;1;0.50;4;$4.00',
            'Hilux;Otomátiku;1.5;0,75;1.5;3']).encode('utf-8-sig')
        r = self.client.post(reverse('tarifa_kareta_importa'),
                             {'arkivu': SimpleUploadedFile('t.csv', csv_foun, content_type='text/csv')})
        self.assertRedirects(r, reverse('tarifa_kareta'), fetch_redirect_response=False)
        toyota = tb_modelu_kareta.objects.get(merek_modelu='Toyota')
        self.assertEqual([str(x.folin) for x in toyota.tarifa.all()], ['2.50', '4.00'])
        hilux = tb_modelu_kareta.objects.get(merek_modelu='Hilux')
        self.assertEqual((hilux.modu, str(hilux.km_hahu), str(hilux.aumenta_kada_km)), ('otomatiku', '1.50', '0.75'))

    def test_importa_erru_la_rai_buat_ida(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import tb_modelu_kareta
        self.client.force_login(self.admin)
        csv_sala = '\n'.join(['Merek / Modelu,Modu,a,b,KM,Folin',
                              'Avanza,manual,1,0,2,3', 'Avanza,manual,1,0,1,2']).encode()   # KM tun: sala
        self.client.post(reverse('tarifa_kareta_importa'),
                         {'arkivu': SimpleUploadedFile('t.csv', csv_sala, content_type='text/csv')})
        self.assertFalse(tb_modelu_kareta.objects.exists())

    def test_eksporta_no_importa_excel(self):
        import io
        from openpyxl import Workbook, load_workbook
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import tb_modelu_kareta
        TarifaKaretaTest._tambah(self, 'Toyota', folin=('2.00', '3.50'), km=('1.5', '4'), aumenta='0.50')
        r = self.client.get(reverse('tarifa_kareta_eksporta'))
        self.assertIn('spreadsheetml', r['Content-Type'])
        folha = load_workbook(io.BytesIO(r.content)).active
        liña = [list(x) for x in folha.iter_rows(values_only=True)]
        self.assertEqual(liña[0][:2], ['Merek / Modelu', 'Modu'])
        self.assertEqual(liña[1][:6], ['Toyota', 'manual', 1.0, 0.5, 1.5, 2.0])
        # Edit iha Excel: Toyota folin foun + merek foun otomátiku
        livru = Workbook()
        f = livru.active
        f.append(liña[0])
        f.append(['Toyota', 'manual', 1, 0.5, 1.5, 2.5])
        f.append(['Toyota', 'manual', 1, 0.5, 4, 4])
        f.append([])
        f.append(['Hilux', 'Otomátiku', 1.5, 0.75, 1.5, 3])
        dadus = io.BytesIO()
        livru.save(dadus)
        self.client.post(reverse('tarifa_kareta_importa'), {'arkivu': SimpleUploadedFile(
            't.xlsx', dadus.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')})
        toyota = tb_modelu_kareta.objects.get(merek_modelu='Toyota')
        self.assertEqual([x.folin for x in toyota.tarifa.all()], [Decimal('2.50'), Decimal('4.00')])
        hilux = tb_modelu_kareta.objects.get(merek_modelu='Hilux')
        self.assertEqual((hilux.modu, hilux.km_hahu, hilux.aumenta_kada_km), ('otomatiku', Decimal('1.5'), Decimal('0.75')))

    def test_importa_arkivu_sala(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import tb_modelu_kareta
        self.client.force_login(self.admin)
        self.client.post(reverse('tarifa_kareta_importa'),
                         {'arkivu': SimpleUploadedFile('t.xlsx', b'PK la loos', content_type='application/zip')})
        self.assertFalse(tb_modelu_kareta.objects.exists())

    def test_importa_lista_naran_de_it_hatudu_erru_kolom(self):
        # Arkivu lista kareta (No, Merek / Model) la iha KM / Folin: erru kolom ida de'it, la rai buat ida
        import io
        from openpyxl import Workbook
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .importa_tarifa import importa_csv
        from .models import tb_modelu_kareta
        livru = Workbook()
        f = livru.active
        for liña in (['DAFTAR MOBIL', None], ['No', 'Merek / Model'], ['MOBIL KECIL', None], [1, 'Daihatsu Ayla']):
            f.append(liña)
        dadus = io.BytesIO()
        livru.save(dadus)
        dadus.seek(0)
        foun, atualiza, erros = importa_csv(SimpleUploadedFile('d.xlsx', dadus.read()))
        self.assertEqual(len(erros), 1)
        self.assertIn('Folin', erros[0])
        self.assertFalse(tb_modelu_kareta.objects.exists())

    def test_kliente_la_bele_eksporta(self):
        self.client.force_login(self.kliente)
        self.assertNotEqual(self.client.get(reverse('tarifa_kareta_eksporta')).status_code, 200)


@override_settings(MEDIA_ROOT=MEDIA_TEST, ZONA_PISAH=False)
class StaffMunisipiuTest(TestCase):
    """Staff kaer munisípiu ida: haree / jere driver, depozitu, mapa no relatoriu munisípiu ne'e de'it."""

    def setUp(self):
        from .models import tb_munisipiu, tb_staff_munisipiu
        for naran in ('Admin', 'Staff', 'Driver', 'Kliente', 'Superadmin'):
            Group.objects.get_or_create(name=naran)
        self.dili = tb_munisipiu.objects.get(pk=_lokasaun_ids()['municipiu'])
        self.baucau = tb_munisipiu.objects.get_or_create(nome='Baucau')[0]
        self.staff = User.objects.create_user('stf-dili', password='x-Stf-12345')
        self.staff.groups.add(Group.objects.get(name='Staff'))
        tb_staff_munisipiu.objects.create(user=self.staff, munisipiu=self.dili)
        self.admin = User.objects.create_user('adm-mun', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))
        self.d_dili = self._driver('dili-drv', self.dili, 'DL 1')
        self.d_bcu = self._driver('bcu-drv', self.baucau, 'BC 1')

    def _driver(self, username, mun, plat):
        from django.utils import timezone
        user = User.objects.create_user(username, password='x-Drv-12345')
        user.groups.add(Group.objects.get(name='Driver'))
        return tb_driver.objects.create(
            troka_password=False, user=user, naran_kompletu=username.title(), data_moris='1990-01-01',
            hela_fatin='X', email=f'{username}@example.com', numeru_telefone='1', merek_motor='Honda',
            naran_motor='Beat', plat_motor=plat, tipu_sim='A1', foto_driver='driver/foto/x.png', status='aktivu',
            latitude=-8.55, longitude=125.57, lokasaun_data=timezone.now(), kor='#e6194b', municipiu=mun)

    def test_staff_haree_munisipiu_nian_de_it(self):
        self.client.force_login(self.staff)
        lista = self.client.get(reverse('lista_driver'))
        self.assertContains(lista, 'Dili-Drv')
        self.assertNotContains(lista, 'Bcu-Drv')
        naran = [d['naran'] for d in self.client.get(reverse('mapa_json')).json()['driver']]
        self.assertEqual(naran, ['Dili-Drv'])
        for url in ('depozitu_lista', 'relatoriu', 'online_dashboard'):
            r = self.client.get(reverse(url))
            self.assertEqual(r.status_code, 200, url)
            self.assertNotContains(r, 'Bcu-Drv', msg_prefix=url)
        # Driver munisípiu seluk: 404 (detalle, edit, depozitu, hamoos)
        for url in ('driver_admin_detail', 'driver_edit', 'depozitu_tambah'):
            self.assertEqual(self.client.get(reverse(url, args=[self.d_bcu.pk])).status_code, 404, url)
            self.assertEqual(self.client.get(reverse(url, args=[self.d_dili.pk])).status_code, 200, url)
        self.assertEqual(self.client.post(reverse('driver_hapus', args=[self.d_bcu.pk])).status_code, 404)
        self.assertTrue(tb_driver.objects.filter(pk=self.d_bcu.pk).exists())

    def test_staff_aumenta_depozitu_driver_munisipiu(self):
        self.client.force_login(self.staff)
        r = self.client.post(reverse('depozitu_tambah', args=[self.d_dili.pk]), {'montante': '5.00'})
        self.assertEqual(r.status_code, 302)
        self.d_dili.depozitu.refresh_from_db()
        self.assertEqual(self.d_dili.depozitu.saldo, Decimal('5.00'))
        self.assertEqual(self.client.post(reverse('depozitu_tambah', args=[self.d_bcu.pk]), {'montante': '5'}).status_code, 404)

    def test_staff_rejistu_driver_iha_munisipiu_rasik_ativu_kedas(self):
        self.client.force_login(self.staff)
        r = self.client.get(reverse('driver_foun'))
        self.assertEqual([m['nome'] for m in r.context['form'].lokasaun], ['Dili'])
        # Munisípiu seluk (Baucau): la aseita
        r = self.client.post(reverse('driver_foun'), dadus_driver(municipiu=self.baucau.pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(tb_driver.objects.filter(email='budi@example.com').exists())
        r = self.client.post(reverse('driver_foun'), dadus_driver())
        self.assertEqual(r.status_code, 302)
        foun = tb_driver.objects.get(email='budi@example.com')
        self.assertEqual((foun.municipiu, foun.user.is_active, foun.status), (self.dili, True, 'aktivu'))

    def test_staff_seidauk_iha_munisipiu_la_haree_buat_ida(self):
        self.staff.staff_munisipiu.delete()
        self.staff = User.objects.get(pk=self.staff.pk)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('mapa_json')).json()['driver'], [])
        self.assertNotContains(self.client.get(reverse('lista_driver')), 'Dili-Drv')
        self.assertRedirects(self.client.get(reverse('driver_foun')), reverse('lista_driver'), fetch_redirect_response=False)

    def test_admin_haree_hotu_no_troka_munisipiu_staff(self):
        self.client.force_login(self.admin)
        self.assertEqual(len(self.client.get(reverse('mapa_json')).json()['driver']), 2)
        self.assertContains(self.client.get(reverse('lista_konta')), 'name="munisipiu"')
        r = self.client.post(reverse('konta_munisipiu', args=[self.staff.pk]), {'munisipiu': self.baucau.pk})
        self.assertRedirects(r, reverse('lista_konta'), fetch_redirect_response=False)
        self.staff.staff_munisipiu.refresh_from_db()
        self.assertEqual(self.staff.staff_munisipiu.munisipiu, self.baucau)
        self.client.force_login(self.staff)
        naran = [d['naran'] for d in self.client.get(reverse('mapa_json')).json()['driver']]
        self.assertEqual(naran, ['Bcu-Drv'])
        # Staff la bele troka munisípiu rasik
        self.assertEqual(self.client.post(reverse('konta_munisipiu', args=[self.staff.pk]), {'munisipiu': self.dili.pk}).status_code, 403)


@override_settings(MEDIA_ROOT=MEDIA_TEST, ZONA_PISAH=False)
class TarifaKadeiraTest(TestCase):
    """Tarifa Kareta tuir total kadeira (ex. 4 - 5 kadeira, 7 - 9 kadeira): uluk liu merek, depois tarifa jerál."""

    def setUp(self):
        TarifaKaretaTest.setUp(self)     # kareta #1 Toyota 4 kadeira, kareta #2 Honda 2 kadeira

    def _kategoria(self, naran, hahu, to='', **extra):
        self.client.force_login(self.admin)
        dadus = {'tipu': 'kadeira', 'merek_modelu': naran, 'kadeira_hahu': hahu, 'kadeira_to': to,
                 'modu': 'otomatiku', 'km_hahu': '1', 'folin_hahu': '3.00', 'aumenta_kada_km': '3.00'}
        dadus.update(extra)
        return self.client.post(reverse('tarifa_kareta_tambah'), dadus)

    def test_kategoria_kadeira_otomatiku_no_manual(self):
        from .distansia import folin_tuir_tabela, tabela_kareta
        from .models import tb_modelu_kareta
        r = self._kategoria('Kareta Kiik', 4, 5)                                       # 1 KM $3 + $3 kada km
        self.assertRedirects(r, reverse('tarifa_kareta'), fetch_redirect_response=False)
        self._kategoria('Kareta Klaran', 7, 9, modu='manual', km=['1', '2'], folin=['5.00', '9.00'],
                        aumenta_kada_km='5.00')
        self.assertEqual(tb_modelu_kareta.objects.filter(tipu='kadeira').count(), 2)
        kiik = tabela_kareta('Merek seluk', 5)
        self.assertEqual([folin_tuir_tabela(km, kiik) for km in (1, 2, 3)],
                         [Decimal('3.00'), Decimal('6.00'), Decimal('9.00')])
        klaran = tabela_kareta('', 8)
        self.assertEqual([folin_tuir_tabela(km, klaran) for km in (1, 2, 3)],
                         [Decimal('5.00'), Decimal('9.00'), Decimal('14.00')])
        lista = self.client.get(reverse('tarifa_kareta'))
        self.assertContains(lista, '4 - 5')
        self.assertContains(lista, '7 - 9')

    def test_kadeira_uluk_liu_merek_no_jeral(self):
        from .views import _karetas_driver
        TarifaKaretaTest._tambah(self, 'Toyota', folin=('9.00',))          # merek Toyota (kareta #1)
        self._kategoria('Kareta Kiik', 3, 5)                                # kareta #1 = 4 kadeira
        karetas = {k['numero']: k for k in _karetas_driver(self.driver)}
        self.assertEqual((karetas[1]['modelu'], karetas[1]['tarifa']['lista'][0][1]), ('Kareta Kiik', 3.0))
        # Kareta #2 Honda 2 kadeira: la iha kategoria, la iha merek -> tarifa jerál
        self.assertEqual(karetas[2]['modelu'], '')
        # Bokin kareta #1: tarifa tuir kadeira
        self.client.force_login(self.kliente)
        from unittest import mock
        with mock.patch('Ojek.views.kalkula_distansia_dalan_km', return_value=2):
            KarTaksiPilihTest._post(self, kareta_numero=1)
        self.assertEqual(tb_pedidu.objects.get().tarifa, Decimal('6.00'))

    def test_kadeira_kona_la_aseita(self):
        from .models import tb_modelu_kareta
        self._kategoria('Kareta Klaran', 7, 9)
        self._kategoria('Kareta Seluk', 9, 12)                        # 9 kona ho 7 - 9
        self._kategoria('Kareta Sala', 8, 5)                          # husi boot liu to'o
        self.assertEqual(list(tb_modelu_kareta.objects.values_list('merek_modelu', flat=True)), ['Kareta Klaran'])
        self._kategoria('Van', 11, 15)
        self.assertTrue(tb_modelu_kareta.objects.filter(merek_modelu='Van', kadeira_hahu=11, kadeira_to=15).exists())

    def test_eksporta_importa_ho_kadeira(self):
        import io
        from openpyxl import Workbook, load_workbook
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import tb_modelu_kareta
        self._kategoria('Kareta Kiik', 5)
        folha = load_workbook(io.BytesIO(self.client.get(reverse('tarifa_kareta_eksporta')).content)).active
        liña = [list(x) for x in folha.iter_rows(values_only=True)]
        self.assertEqual(liña[0][6:], ['Kadeira husi', "Kadeira to'o"])
        self.assertEqual(liña[1], ['Kareta Kiik', 'otomatiku', 1.0, 3.0, 1.0, 3.0, 5, 5])
        livru = Workbook()
        f = livru.active
        f.append(liña[0])
        f.append(['Kareta Klaran', 'otomatiku', 1, 5, 1, 5, 7, 9])
        f.append(['Van / Hiace', 'otomatiku', 1, 8, 1, 8, 11, 15])
        f.append(['Toyota', 'manual', 1, 1, 1, 4])                        # merek (kolom kadeira mamuk)
        dadus = io.BytesIO()
        livru.save(dadus)
        self.client.post(reverse('tarifa_kareta_importa'), {'arkivu': SimpleUploadedFile('t.xlsx', dadus.getvalue())})
        van = tb_modelu_kareta.objects.get(merek_modelu='Van / Hiace')
        self.assertEqual((van.tipu, van.kadeira_hahu, van.kadeira_to), ('kadeira', 11, 15))
        self.assertEqual(tb_modelu_kareta.objects.get(merek_modelu='Toyota').tipu, 'merek')
        # Kona ho kategoria iha ona (Kareta Kiik 5): la rai buat ida
        f.append(['Sala', 'otomatiku', 1, 1, 1, 1, 4, 6])
        dadus = io.BytesIO()
        livru.save(dadus)
        n = tb_modelu_kareta.objects.count()
        self.client.post(reverse('tarifa_kareta_importa'), {'arkivu': SimpleUploadedFile('t.xlsx', dadus.getvalue())})
        self.assertEqual(tb_modelu_kareta.objects.count(), n)
        self.assertFalse(tb_modelu_kareta.objects.filter(merek_modelu='Sala').exists())

    def test_rejistu_driver_kadeira_to_o_30(self):
        from .forms import DriverForm
        valores = [c[0] for c in DriverForm().fields['kadeira_kareta'].choices]
        self.assertIn(15, valores)
        self.assertIn(30, valores)


class DriverKaretaTestCommandTest(TestCase):
    """Komandu kria_driver_kareta_test: driver taksi ho kareta 3 (5, 7, 12 kadeira), bele halai dala barak."""

    def test_kria_no_hamoos(self):
        from django.core.management import call_command
        call_command('kria_driver_kareta_test', stdout=io.StringIO())
        call_command('kria_driver_kareta_test', stdout=io.StringIO())   # dala rua: la duplika
        d = tb_driver.objects.get(email='driver.kareta.test@limoride.tl')
        self.assertEqual(d.jenis_kendaraan, 'taksi')
        self.assertEqual(d.status, 'aktivu')
        self.assertEqual(sorted([d.kadeira_kareta] + [k.kadeira for k in d.kareta_tambahan.all()]), [5, 7, 12])
        self.assertEqual(d.depozitu.saldo, Decimal('50'))
        call_command('kria_driver_kareta_test', '--hamoos', stdout=io.StringIO())
        self.assertFalse(tb_driver.objects.filter(email='driver.kareta.test@limoride.tl').exists())


@override_settings(ZONA_PISAH=False)
class DadusTestPajinaTest(TestCase):
    """Pájina Dadus Test: Admin kria / online / hamoos driver test; Staff la bele."""

    def setUp(self):
        self.admin = User.objects.create_user('admintest', password='x')
        self.admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(self.admin)

    def test_kria_online_hamoos(self):
        self.assertEqual(self.client.get(reverse('dadus_test')).status_code, 200)
        for tipu in ('kareta', 'motor_kiik', 'motor_boot'):
            r = self.client.post(reverse('dadus_test_kria', args=[tipu]), follow=True)
            self.assertContains(r, 'Password:')
        kareta = tb_driver.objects.get(email='driver.kareta.test@limoride.tl')
        self.assertEqual(kareta.kareta_tambahan.count(), 2)
        self.assertEqual(tb_driver.objects.get(email='driver.motor.boot.test@limoride.tl').tipu_motor, 'boot')
        r = self.client.get(reverse('dadus_test'))
        self.assertContains(r, 'Toyota Hiace')
        self.assertContains(r, 'TEST-M2')
        self.client.post(reverse('dadus_test_online', args=['kareta']))
        self.client.post(reverse('dadus_test_hamoos', args=['kareta']))
        self.assertFalse(tb_driver.objects.filter(email='driver.kareta.test@limoride.tl').exists())
        self.assertEqual(self.client.post(reverse('dadus_test_kria', args=['lae'])).status_code, 404)

    def test_staff_la_bele(self):
        staff = User.objects.create_user('stafftest', password='x')
        staff.groups.add(Group.objects.get_or_create(name='Staff')[0])
        self.client.force_login(staff)
        self.client.post(reverse('dadus_test_kria', args=['kareta']))
        self.assertFalse(tb_driver.objects.filter(email='driver.kareta.test@limoride.tl').exists())

    def test_kliente_test_login_ho_kodigu(self):
        """Kliente test: kodigu husi pájina Dadus Test -> app tama (la haruka kodigu foun) -> konfirma OK."""
        import re
        self.client.post(reverse('dadus_test_kliente', args=['kria']))
        r = self.client.post(reverse('dadus_test_kliente', args=['kodigu']), follow=True)
        kodigu = re.search(r'kliente\.test@limoride\.tl: (\d{6})', r.content.decode()).group(1)
        app = self.client_class()
        with mock.patch('api.views._haruka_kodigu') as haruka:
            app.post(reverse('api_kliente_tama'), {'email': 'kliente.test@limoride.tl'})
            haruka.assert_not_called()        # kodigu ativu ona: la haruka foun
        r = app.post(reverse('api_kliente_konfirma'), {'email': 'kliente.test@limoride.tl', 'kodigu': kodigu})
        self.assertEqual(r.status_code, 200)
        self.assertContains(self.client.get(reverse('dadus_test')), 'kliente.test@limoride.tl')
        self.client.post(reverse('dadus_test_kliente', args=['hamoos']))
        self.assertFalse(User.objects.filter(username='kliente.test@limoride.tl').exists())

    def test_loke_pajina_kliente_test(self):
        """Butaun Loke pájina Kliente: link token -> tama hanesan kliente test, dala ida de'it."""
        r = self.client.post(reverse('dadus_test_kliente', args=['loke']))
        self.assertEqual(r.status_code, 302)
        url = r['Location'].split('testserver', 1)[-1]
        self.assertIn('/dadus-test-tama/', url)
        kliente = self.client_class()
        r = kliente.get(url)
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(int(kliente.session['_auth_user_id']),
                         User.objects.get(username='kliente.test@limoride.tl').pk)
        self.assertEqual(self.client_class().get(url).status_code, 404)          # dala rua: la bele
        self.assertEqual(self.client_class().get(url[:-3] + 'xx/').status_code, 404)  # token sala


@override_settings(ZONA_PISAH=False)
class DestinuLoriBaKaretaTest(TestCase):
    """Destinu husi mapa utama lori ba pájina kareta (dlat/dlng/dnaran): folin sura automátiku."""

    def test_pajina_kareta_simu_destinu(self):
        from Ojek.dadus_test import kria_driver_test, kria_kliente_test
        driver, _ = kria_driver_test('kareta')
        self.client.force_login(kria_kliente_test())
        r = self.client.get(reverse('driver_detail', args=[driver.pk]) + '?kareta=2&dlat=-8.56&dlng=125.58&dnaran=Colmera')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "q.get('dlat')")
        self.assertContains(self.client.get(reverse('home')), 'a[href*="?kareta="]')


@override_settings(ZONA_PISAH=False)
class TarifaKaretaAumentaTest(TestCase):
    """Folin kareta tenke sa'e tuir distánsia: Aumenta kada KM = 0 la aseita (form + importa), lista hatudu avizu."""

    def test_importa_aumenta_zero_la_aseita(self):
        from .importa_tarifa import importa_csv
        csv_teks = ("Merek / Modelu,Modu,Distansia Dahuluk (km),Aumenta kada KM ($),KM,Folin ($),Kadeira husi,Kadeira to'o\n"
                    "Kareta Kiik,otomatiku,1,0,1,500,1,5\n")
        foun, atualiza, erros = importa_csv(SimpleUploadedFile('t.csv', csv_teks.encode()))
        self.assertEqual(foun, 0)
        self.assertTrue(erros)
        csv_teks = csv_teks.replace(',1,0,1,500,', ',1,3,1,3,')
        self.assertEqual(importa_csv(SimpleUploadedFile('t.csv', csv_teks.encode()))[:2], (1, 0))

    def test_lista_avizu_folin_la_sae(self):
        from .models import tb_modelu_kareta
        admin = User.objects.create_user('adm-az', password='x')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        tb_modelu_kareta.objects.create(merek_modelu='Toyota Avanza', aumenta_kada_km=0)
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse('tarifa_kareta')), 'badge-danger')


@override_settings(ZONA_PISAH=False)
class DriverOnlineKlienteTest(TestCase):
    """Pájina Driver Online (kliente): driver ho GPS minutu 3 nia laran de'it, ho kareta / kadeira / tarifa."""

    def test_lista_online_de_it(self):
        from datetime import timedelta
        from django.utils import timezone
        from Ojek.dadus_test import kria_driver_test, kria_kliente_test
        kareta, _ = kria_driver_test('kareta')
        motor, _ = kria_driver_test('motor_kiik')
        tb_driver.objects.filter(pk=motor.pk).update(lokasaun_data=timezone.now() - timedelta(minutes=10))  # offline
        self.client.force_login(kria_kliente_test())
        r = self.client.get(reverse('driver_online_kliente'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Driver Kareta Test')
        self.assertContains(r, 'Toyota Hiace')
        self.assertContains(r, '?kareta=3')
        self.assertNotContains(r, 'Driver Motor Kiik Test')

    def test_admin_la_bele(self):
        admin = User.objects.create_user('adm-onl', password='x')
        admin.groups.add(Group.objects.get_or_create(name='Admin')[0])
        self.client.force_login(admin)
        self.assertNotEqual(self.client.get(reverse('driver_online_kliente')).status_code, 200)


class TarifaAumentaZeroTest(TestCase):
    """Tarifa ho Aumenta $0 (ex. '6 km $6' iha database): folin kada km = folin / km, folin sa'e tuir distánsia.
    Hanesan folinTarifa (mapa.js) no TabelaTarifa.folin (Dart, test/tarifa_test.dart)."""

    def test_folin_sae_tuir_km(self):
        from .distansia import folin_tuir_tabela as f
        agya = {'lista': [[6, 6.0]], 'aumenta': 0.0, 'km_hahu': 6.0}
        self.assertEqual([f'{f(km, agya):.2f}' for km in (1, 2.3, 5, 5.56, 10)], ['1.00', '3.00', '5.00', '6.00', '10.00'])
        avanza = {'lista': [[300, 500.0]], 'aumenta': 0.0, 'km_hahu': 300.0}
        self.assertEqual(f'{f(5.56, avanza):.2f}', '10.00')
        normal = {'lista': [[1, 3.0]], 'aumenta': 3.0, 'km_hahu': 1.0}
        self.assertEqual([f'{f(km, normal):.2f}' for km in (1, 2, 5.56)], ['3.00', '6.00', '18.00'])
        manual = {'lista': [[1, 2.0], [2, 3.0], [3, 4.0]], 'aumenta': 0.0}
        self.assertEqual([f'{f(km, manual):.2f}' for km in (1, 3, 5)], ['2.00', '4.00', '6.67'])


@override_settings(ZONA_PISAH=False, MEDIA_ROOT=MEDIA_TEST)
class KoinPremiuTest(TestCase):
    """Premiu tuir fitun: premiu iha orden ho fitun 5 (tuir viajen). Fitun nakonu -> bele foti; la foti ->
    kontinua ba premiu tuir mai; foti -> fitun fila ba mamuk; rejeita -> viajen fila fali. Menu mosu de'it se
    admin ativa."""

    def setUp(self):
        from .dadus_test import kria_driver_test, kria_kliente_test
        from .models import tb_koin_konfig
        for naran in ('Admin', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.admin = User.objects.create_user('adm-koin', password='x-Adm-12345')
        self.admin.groups.add(Group.objects.get(name='Admin'))
        self.driver, _ = kria_driver_test('motor_kiik')
        self.kliente = kria_kliente_test()
        self.konfig = tb_koin_konfig.atual()

    def _ativa(self):
        from django.utils import timezone
        self.konfig.ativu = True
        self.konfig.data_ativa = timezone.now()
        self.konfig.save()

    def _remata(self, dala=1):
        from .views import _remata
        for _ in range(dala):
            p = tb_pedidu.objects.create(kliente=self.kliente, driver=self.driver, foti_lat=-8.55, foti_lng=125.57,
                                         destinu_lat=-8.56, destinu_lng=125.58, distansia_km=Decimal('2'),
                                         distansia_total_km=Decimal('2'), tarifa=Decimal('2'), status='kaer')
            _remata(p)

    def _premiu(self, naran, viajen, ba='kliente'):
        from .models import tb_premiu
        return tb_premiu.objects.create(naran=naran, viajen=viajen, ba=ba, foto=foto())

    def test_fitun_nakonu_foti_reset_no_rejeita(self):
        from .koin import premiu_hau, viajen_progresu
        from .models import tb_premiu_hetan
        faru = self._premiu('Faru Kaos', 2)
        jaket = self._premiu('Jaket', 4)
        self._premiu('Kaos Driver', 2, ba='driver')
        self._remata()                                     # menu la ativu: la konta
        self.client.force_login(self.kliente)
        self.assertEqual(self.client.get(reverse('koin_hau')).status_code, 404)
        self.assertNotContains(self.client.get(reverse('lista_pedidu')), reverse('koin_hau'))
        self._ativa()
        self.assertEqual(viajen_progresu(self.kliente), 0)
        self._remata()
        d = premiu_hau(self.kliente)
        self.assertEqual((d['viajen'], d['lista'][0]['fitun'], d['lista'][0]['bele']), (1, 2, False))
        self.client.post(reverse('koin_foti', args=[faru.pk]))      # fitun seidauk nakonu
        self.assertFalse(tb_premiu_hetan.objects.exists())
        self._remata(3)                                    # la foti Faru: kontinua to'o Jaket nakonu
        d = premiu_hau(self.kliente)
        self.assertEqual([i['fitun'] for i in d['lista']], [5, 5])
        self.assertTrue(d['nakonu_hotu'])                  # nakonu hotu: tenke hili ida
        self._remata()
        self.assertEqual(viajen_progresu(self.kliente), 4)  # maksimu premiu boot liu
        self.assertContains(self.client.get(reverse('koin_hau')), 'Jaket')
        self.client.post(reverse('koin_foti', args=[jaket.pk]))
        hetan = tb_premiu_hetan.objects.get()
        self.assertEqual((hetan.premiu, hetan.status, hetan.viajen), (jaket, 'pendente', 4))
        self.assertEqual(viajen_progresu(self.kliente), 0)          # foti: fitun fila ba mamuk
        self.assertEqual(viajen_progresu(self.driver.user), 2)      # driver la mudansa
        # Admin rejeita: viajen fila fali; foti Faru, entrega
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('koin_admin')), 'Jaket')
        self.client.post(reverse('premiu_responde', args=[hetan.pk, 'rejeita']))
        self.assertEqual(viajen_progresu(self.kliente), 4)
        self.client.force_login(self.kliente)
        self.client.post(reverse('koin_foti', args=[faru.pk]))
        self.assertEqual(viajen_progresu(self.kliente), 0)
        faru_hetan = tb_premiu_hetan.objects.get(premiu=faru)
        self.client.force_login(self.admin)
        self.client.post(reverse('premiu_responde', args=[faru_hetan.pk, 'aprova']))
        faru_hetan.refresh_from_db()
        self.assertEqual((faru_hetan.status, faru_hetan.responde_husi), ('aprova', self.admin))
        self._remata()
        self.assertEqual(viajen_progresu(self.kliente), 1)          # hahú fali husi premiu dahuluk

    def test_admin_konfig_premiu_no_staff_la_bele(self):
        from .models import tb_premiu
        self.client.force_login(self.admin)
        self.client.post(reverse('koin_konfig'), {'ativu': 'on'})
        self.konfig.refresh_from_db()
        self.assertTrue(self.konfig.ativu)
        self.assertIsNotNone(self.konfig.data_ativa)
        r = self.client.post(reverse('premiu_tambah'), {'ba': 'driver', 'viajen': '0', 'naran': 'Kaos',
                                                      'deskrisaun': '', 'status': 'loke', 'foto': foto()})
        self.assertEqual(r.status_code, 200)                           # viajen 0 la bele
        r = self.client.post(reverse('premiu_tambah'), {'ba': 'driver', 'viajen': '10', 'naran': 'Kaos LIMORIDE',
                                                      'deskrisaun': '', 'status': 'loke', 'foto': foto()})
        self.assertRedirects(r, reverse('koin_admin'), fetch_redirect_response=False)
        p = tb_premiu.objects.get()
        self.assertEqual(p.viajen, 10)
        self.assertTrue(p.foto.name.startswith('premiu/'))
        self.client.post(reverse('premiu_hamoos', args=[p.pk]))
        self.assertFalse(tb_premiu.objects.exists())
        staff = User.objects.create_user('staff-koin', password='x-Stf-12345')
        staff.groups.add(Group.objects.get_or_create(name='Staff')[0])
        self.client.force_login(staff)
        self.assertNotEqual(self.client.get(reverse('koin_admin')).status_code, 200)

    def test_admin_rankin_fitun_foti_ona(self):
        from .koin import viajen_progresu
        from .models import tb_premiu_hetan
        self._ativa()
        faru = self._premiu('Faru Kaos', 2)
        self._premiu('Jaket', 4)
        self._remata(3)
        self.client.force_login(self.admin)
        r = self.client.get(reverse('koin_admin'))
        self.assertContains(r, f'fitun-kliente-{self.kliente.pk}')            # klik naran -> menu
        self.assertContains(r, reverse('premiu_foti_admin', args=[self.kliente.pk, faru.pk]))
        self.client.post(reverse('premiu_foti_admin', args=[self.kliente.pk, faru.pk]))
        hetan = tb_premiu_hetan.objects.get()
        self.assertEqual((hetan.user, hetan.status, hetan.responde_husi), (self.kliente, 'aprova', self.admin))
        self.assertEqual(viajen_progresu(self.kliente), 0)                     # Foti ona: fitun fila 0

    def test_api_premiu_driver(self):
        from rest_framework.authtoken.models import Token
        from rest_framework.test import APIClient
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.get_or_create(user=self.driver.user)[0].key)
        self.assertFalse(api.get('/api/v1/ime/').json()['koin_ativu'])
        self.assertEqual(api.get('/api/v1/koin/').json(), {'ativu': False})
        self._ativa()
        kaos = self._premiu('Kaos Driver', 2, ba='driver')
        self._premiu('Helm Driver', 5, ba='driver')
        self._remata(2)
        self.assertTrue(api.get('/api/v1/ime/').json()['koin_ativu'])
        j = api.get('/api/v1/koin/').json()
        self.assertEqual((j['viajen'], j['nakonu_hotu']), (2, False))
        self.assertEqual([(x['naran'], x['fitun'], x['bele']) for x in j['premiu']],
                         [('Kaos Driver', 5, True), ('Helm Driver', 2, False)])
        self.assertEqual(api.get(j['premiu'][0]['foto']).status_code, 200)
        r = api.post('/api/v1/koin/foti/', {'premiu': kaos.pk}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.json()['viajen'], r.json()['pendente']), (0, ['Kaos Driver']))
        self.assertEqual(api.post('/api/v1/koin/foti/', {'premiu': kaos.pk}, format='json').status_code, 400)


@override_settings(MEDIA_ROOT=MEDIA_TEST, ZONA_PISAH=False)
class KomentariuTest(TestCase):
    """Komentáriu / keixa: kliente / driver haruka (viajen rasik de'it, foto opsionál), Admin / Staff hatán,
    foto na'in ka internu de'it, API app."""

    def setUp(self):
        from .dadus_test import kria_driver_test, kria_kliente_test
        for naran in ('Admin', 'Staff', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.staff = User.objects.create_user('staff-kom', password='x-Stf-12345')
        self.staff.groups.add(Group.objects.get(name='Staff'))
        self.driver, _ = kria_driver_test('motor_kiik')
        self.kliente = kria_kliente_test()
        self.seluk = User.objects.create_user('kliente-seluk', email='seluk@x.tl', password='x-Kl-12345')
        self.seluk.groups.add(Group.objects.get(name='Kliente'))
        self.pedidu = tb_pedidu.objects.create(kliente=self.kliente, driver=self.driver, foti_lat=-8.55,
                                               foti_lng=125.57, destinu_lat=-8.56, destinu_lng=125.58,
                                               distansia_km=Decimal('2'), tarifa=Decimal('2'), status='remata')

    def test_kliente_haruka_staff_hatan(self):
        from .models import tb_komentariu
        self.client.force_login(self.seluk)                # viajen ema seluk nian la bele hili
        self.client.post(reverse('komentariu_hau'), {'tipu': 'viajen', 'pedidu': self.pedidu.pk, 'mensajem': 'x'})
        self.assertFalse(tb_komentariu.objects.exists())
        self.client.force_login(self.kliente)
        self.assertContains(self.client.get(reverse('komentariu_hau')), f'#{self.pedidu.pk}')
        # Kona-ba aplikasaun: viajen la rai (viajen ba 'Problema ho driver' de'it)
        self.client.post(reverse('komentariu_hau'), {'tipu': 'aplikasaun', 'pedidu': self.pedidu.pk, 'mensajem': 'Mapa lento'})
        self.assertIsNone(tb_komentariu.objects.get().pedidu)
        tb_komentariu.objects.all().delete()
        r = self.client.post(reverse('komentariu_hau'), {'tipu': 'viajen', 'pedidu': self.pedidu.pk,
                                                       'mensajem': 'Driver tarde liu', 'foto': foto()})
        self.assertRedirects(r, reverse('komentariu_hau'), fetch_redirect_response=False)
        k = tb_komentariu.objects.get()
        self.assertEqual((k.user, k.husi, k.pedidu, k.status), (self.kliente, 'kliente', self.pedidu, 'foun'))
        self.assertTrue(k.foto.name.startswith('komentariu/'))
        self.assertEqual(self.client.get(reverse('komentariu_foto', args=[k.pk])).status_code, 200)
        self.assertNotEqual(self.client.get(reverse('komentariu_lista')).status_code, 200)   # kliente la bele
        self.client.force_login(self.seluk)
        self.assertEqual(self.client.get(reverse('komentariu_foto', args=[k.pk])).status_code, 404)
        # Staff: haree, hatán
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('komentariu_lista')), 'Driver tarde liu')
        self.assertEqual(self.client.get(reverse('komentariu_foto', args=[k.pk])).status_code, 200)
        self.client.post(reverse('komentariu_detail', args=[k.pk]), {'status': 'rezolve', 'resposta': 'Ami koalia ona ho driver.'})
        k.refresh_from_db()
        self.assertEqual((k.status, k.resposta, k.responde_husi), ('rezolve', 'Ami koalia ona ho driver.', self.staff))
        self.client.force_login(self.kliente)
        self.assertContains(self.client.get(reverse('komentariu_hau')), 'Ami koalia ona ho driver.')

    def test_notifikasaun_resposta_no_muda_status(self):
        from unittest import mock
        from .models import tb_komentariu
        k = tb_komentariu.objects.create(user=self.kliente, husi='kliente', tipu='aplikasaun', mensajem='x')
        haruka = []
        self.client.force_login(self.staff)
        with mock.patch('Main.push.haruka_push', side_effect=lambda *a, **kw: haruka.append((a, kw))):
            # Muda status de'it (resposta mamuk) -> notifikasaun status
            self.client.post(reverse('komentariu_detail', args=[k.pk]), {'status': 'prosesu', 'resposta': ''})
            self.assertEqual(len(haruka), 1)
            self.assertEqual(haruka[0][0][0], self.kliente)
            self.assertEqual(haruka[0][1]['app'], 'kliente')
            # La muda buat ida -> la iha notifikasaun
            self.client.post(reverse('komentariu_detail', args=[k.pk]), {'status': 'prosesu', 'resposta': ''})
            self.assertEqual(len(haruka), 1)
            # Resposta foun -> notifikasaun resposta
            self.client.post(reverse('komentariu_detail', args=[k.pk]), {'status': 'rezolve', 'resposta': 'Diak ona'})
            self.assertEqual(len(haruka), 2)
            self.assertEqual(haruka[1][0][2], 'Diak ona')

    def test_api_driver_komentariu(self):
        from rest_framework.authtoken.models import Token
        from rest_framework.test import APIClient
        from .models import tb_komentariu
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.get_or_create(user=self.driver.user)[0].key)
        j = api.get('/api/v1/komentariu/').json()
        # Driver: la iha 'Problema ho driver' no lista viajen (kliente de'it mak fó komentáriu kona-ba driver)
        self.assertEqual([x['id'] for x in j['tipu']], ['aplikasaun', 'sujestaun', 'seluk'])
        self.assertEqual(j['pedidu'], [])
        self.assertEqual(api.post('/api/v1/komentariu/', {'tipu': 'viajen', 'pedidu': self.pedidu.pk,
                                                          'mensajem': 'x'}, format='json').status_code, 400)
        self.assertEqual(api.post('/api/v1/komentariu/', {'tipu': 'aplikasaun', 'mensajem': '  '}, format='json').status_code, 400)
        r = api.post('/api/v1/komentariu/', {'tipu': 'aplikasaun', 'mensajem': 'Mapa lento'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['lista'][0]['mensajem'], 'Mapa lento')
        self.assertEqual(tb_komentariu.objects.get().husi, 'driver')
        r = api.post('/api/v1/komentariu/', {'tipu': 'seluk', 'mensajem': 'Foto erro', 'foto': foto()}, format='multipart')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(api.get(r.json()['lista'][0]['foto']).status_code, 200)


@override_settings(ZONA_PISAH=False)
class FatinPatokanTest(TestCase):
    """Fatin LIMORIDE (Admin), patokan ba driver no fatin foti ne'ebé kliente dada."""

    def setUp(self):
        for naran in ('Admin', 'Staff', 'Driver', 'Kliente'):
            Group.objects.get_or_create(name=naran)
        self.admin = self._user('adm-f', 'Admin')
        self.kliente = self._user('kli-f', 'Kliente')
        user = self._user('drv-f', 'Driver')
        self.driver = tb_driver.objects.create(
            troka_password=False, user=user, naran_kompletu='Budi', data_moris='1990-01-01', hela_fatin='Dili',
            email='drv-f@example.com', numeru_telefone='77123456', merek_motor='Honda', naran_motor='Beat',
            plat_motor='DILI 1', tipu_sim='A1', numeru_sim='S-f', foto_driver='driver/foto/x.png', status='aktivu',
            latitude=-8.551, longitude=125.571, kor='#e6194b', jenis_kendaraan='ojek', lokasaun_data=timezone.now())

    def _user(self, naran, grupu):
        u = User.objects.create_user(naran, email=f'{naran}@example.com', password='x-Pass-12345')
        u.groups.add(Group.objects.get(name=grupu))
        return u

    def _fatin(self, **extra):
        dadus = {'naran': 'Merkadu Test', 'naran_seluk': 'Pasar, Market', 'patokan': 'Portaun boot',
                 'latitude': '-8.5560', 'longitude': '125.5790', 'status': 'loke'}
        dadus.update(extra)
        return dadus

    def test_admin_tambah_edit_hamoos(self):
        from .models import tb_fatin
        self.client.force_login(self.admin)
        r = self.client.post(reverse('fatin_tambah'), self._fatin())
        self.assertRedirects(r, reverse('fatin_lista'))
        f = tb_fatin.objects.get()
        self.assertContains(self.client.get(reverse('fatin_lista')), 'Merkadu Test')
        self.assertContains(self.client.get(reverse('fatin_edit', args=[f.pk])), 'value="-8.556"')
        self.client.post(reverse('fatin_edit', args=[f.pk]), self._fatin(naran='Merkadu Foun'))
        f.refresh_from_db()
        self.assertEqual(f.naran, 'Merkadu Foun')
        self.assertEqual(self.client.post(reverse('fatin_tambah'), self._fatin(latitude='95')).status_code, 200)
        self.client.post(reverse('fatin_hamoos', args=[f.pk]))
        self.assertFalse(tb_fatin.objects.exists())

    def test_kliente_la_bele_jere_fatin(self):
        from .models import tb_fatin
        self.client.force_login(self.kliente)
        self.client.post(reverse('fatin_tambah'), self._fatin())
        self.assertFalse(tb_fatin.objects.exists())

    def test_buka_fatin_naran_no_naran_seluk(self):
        from .models import tb_fatin
        for naran, status in (('Otel Pasar', 'loke'), ('Pasar Lama', 'loke'), ('Pasar Taka', 'taka')):
            tb_fatin.objects.create(naran=naran, latitude=-8.55, longitude=125.57, status=status)
        tb_fatin.objects.create(naran='Merkadu', naran_seluk='Pasar', latitude=-8.55, longitude=125.57)
        self.assertEqual(self.client.get(reverse('fatin_json') + '?q=pasar').status_code, 302)     # tenke login
        self.client.force_login(self.kliente)
        lista = self.client.get(reverse('fatin_json') + '?q=pasar').json()['fatin']
        self.assertEqual([f['naran'] for f in lista], ['Pasar Lama', 'Merkadu', 'Otel Pasar'])
        self.assertEqual(self.client.get(reverse('fatin_json') + '?q=p').json()['fatin'], [])

    def _pedidu(self, kliente, lat=-8.56, lng=125.58, **extra):
        return tb_pedidu.objects.create(
            kliente=kliente, driver=self.driver, foti_lat=-8.5 - kliente.pk / 100, foti_lng=125.5, destinu_lat=lat,
            destinu_lng=lng, destinu_deskrisaun='Kampus', distansia_km=1, tarifa=1, status='remata', **extra)

    def test_sujestaun_minimu_kliente_3(self):
        from .fatin_views import sujere_fatin
        from .models import tb_fatin
        for i in range(5):
            self._pedidu(self.kliente)                  # kliente ida de'it (bele uma): la mosu
        self.assertEqual(sujere_fatin(), [])
        for i in range(2):
            self._pedidu(self._user(f'kli-f{i}', 'Kliente'))
        s = sujere_fatin()
        self.assertEqual([(x['naran'], x['lat'], x['kliente'], x['total']) for x in s], [('Kampus', '-8.56', 3, 7)])
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('fatin_lista')), '?lat=-8.56&amp;lng=125.58&amp;naran=Kampus')
        tb_fatin.objects.create(naran='UNTL', latitude=-8.5601, longitude=125.5801)
        self.assertEqual(sujere_fatin(), [])            # rejista ona

    def test_patokan_to_o_driver_no_pasa_ba_driver_seluk(self):
        self.client.force_login(self.kliente)
        r = self.client.post(reverse('bokin', args=[self.driver.pk]), {
            'foti_lat': '-8.5512', 'foti_lng': '125.5713', 'destinu_lat': '-8.56', 'destinu_lng': '125.58',
            'destinu_deskrisaun': 'Pasar', 'patokan': 'Kios azul <b>', 'tipu_viajen': 'ba_deit'})
        p = tb_pedidu.objects.get()
        self.assertRedirects(r, reverse('pedidu_detail', args=[p.pk]), fetch_redirect_response=False)
        self.assertEqual((p.patokan, p.foti_lat), ('Kios azul <b>', -8.5512))
        self.assertIn('Kios azul', p.notifikasaun.first().mensajem)
        self.client.force_login(self.driver.user)
        j = self.client.get(reverse('driver_pedidu_json')).json()
        self.assertEqual(j['aktivu']['patokan'], 'Kios azul <b>')
        self.assertIn('Kios azul', j['ikus']['teks'])
        for url in (reverse('driver_dashboard'), reverse('pedidu_detail', args=[p.pk])):
            self.assertContains(self.client.get(url), 'Kios azul &lt;b&gt;')
        seluk = self._user('drv-g', 'Driver')
        tb_driver.objects.create(
            troka_password=False, user=seluk, naran_kompletu='Rui', data_moris='1990-01-01', hela_fatin='Dili',
            email='drv-g@example.com', numeru_telefone='77123457', merek_motor='Honda', naran_motor='Beat',
            plat_motor='DILI 2', tipu_sim='A1', numeru_sim='S-g', foto_driver='driver/foto/x.png', status='aktivu',
            latitude=-8.552, longitude=125.572, kor='#3cb44b', jenis_kendaraan='ojek', lokasaun_data=timezone.now())
        self.client.post(reverse('pedidu_rejeita', args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual(p.pedidu_foun.patokan, 'Kios azul <b>')

    def test_pajina_kliente_bele_dada_fatin_foti(self):
        self.client.force_login(self.kliente)
        r = self.client.get(reverse('home'))
        for xave in ('id="foti-info"', 'markaKliente.dragging.enable()', 'new FiltruGps()', 'id="modal-patokan"',
                     f'data-url="{reverse("fatin_json")}"'):
            self.assertContains(r, xave)
        r = self.client.get(reverse('driver_detail', args=[self.driver.pk]))
        for xave in ('name="patokan"', 'draggable: true', "q.get('flat')"):
            self.assertContains(r, xave)


def _apk_test(pakote='tl.limoride.limoride_driver', versaun='1.0.40'):
    """APK ki'ik ho AndroidManifest.xml bináriu (hanesan aapt halo)."""
    import struct
    import zipfile
    testu = ['versionName', 'package', 'manifest', versaun, pakote]
    pool, pos = b'', []
    for x in testu:
        pos.append(len(pool))
        pool += struct.pack('<H', len(x)) + x.encode('utf-16-le') + b'\0\0'
    pool += b'\0' * (-len(pool) % 4)
    inisiu = 28 + 4 * len(testu)
    chunk = struct.pack('<HHIIIIII', 1, 28, inisiu + len(pool), len(testu), 0, 0, inisiu, 0)
    chunk += b''.join(struct.pack('<I', p) for p in pos) + pool
    atributu = b''.join(struct.pack('<IIIHBBI', 0xFFFFFFFF, n, v, 8, 0, 3, v) for n, v in ((0, 3), (1, 4)))
    el = struct.pack('<IIIIHHHHHH', 1, 0xFFFFFFFF, 0xFFFFFFFF, 2, 20, 20, 2, 0, 0, 0) + atributu
    el = struct.pack('<HHI', 0x0102, 16, 8 + len(el)) + el
    axml = struct.pack('<HHI', 3, 8, 8 + len(chunk) + len(el)) + chunk + el
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('AndroidManifest.xml', axml)
    return SimpleUploadedFile('app.apk', buf.getvalue(), 'application/vnd.android.package-archive')


APK_TEST = tempfile.mkdtemp()


@override_settings(ZONA_PISAH=True, ZONA_FIXU='jalur', APK_ROOT=APK_TEST)
class AplikasaunUpdateTest(TestCase):
    """Update aplikasaun ho zona ativu (hanesan server): Admin iha /painel/, download públiku iha /aplikasaun/."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(APK_TEST, ignore_errors=True)

    def test_komandu_pasang_apk(self):
        """python manage.py pasang_apk <file>: aplikasaun no versaun husi APK, avizu loke, APK tuan hamoos."""
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from .models import tb_aplikasaun
        dalan = f'{APK_TEST}/LIMORIDE-Kliente.apk'
        with open(dalan, 'wb') as f:
            f.write(_apk_test('tl.limoride.limoride_kliente', '1.0.53').read())
        call_command('pasang_apk', dalan, '--mensajem', 'Tarifa metru', '--avizu', stdout=io.StringIO())
        k = tb_aplikasaun.objects.get(app='kliente')
        self.assertEqual((k.versaun, k.status, k.mensajem, k.obrigatoriu), ('1.0.53', 'loke', 'Tarifa metru', False))
        self.assertTrue(k.arkivu.storage.exists(k.arkivu.name))
        tuan = k.arkivu.name
        with open(dalan, 'wb') as f:
            f.write(_apk_test('tl.limoride.limoride_kliente', '1.0.54').read())
        call_command('pasang_apk', dalan, stdout=io.StringIO())
        k.refresh_from_db()
        self.assertEqual((k.versaun, k.status), ('1.0.54', 'loke'))
        self.assertFalse(k.arkivu.storage.exists(tuan))                  # APK tuan hamoos
        with open(dalan, 'wb') as f:
            f.write(b'la-os-apk')
        with self.assertRaises(CommandError):
            call_command('pasang_apk', dalan, stdout=io.StringIO())
        with self.assertRaises(CommandError):
            call_command('pasang_apk', 'http://exemplu.com/a.apk', stdout=io.StringIO())

    def setUp(self):
        from .models import tb_aplikasaun
        self.driver = tb_aplikasaun.objects.create(app='driver')
        self.admin = self._user('adm-a', 'Admin')

    def _user(self, naran, grupu):
        u = User.objects.create_user(naran, email=f'{naran}@example.com', password='x-Pass-12345')
        u.groups.add(Group.objects.get_or_create(name=grupu)[0])
        return u

    def _tama(self, user):
        self.client.force_login(user)
        self.client.cookies['painel_sessionid'] = self.client.cookies['sessionid'].value

    def _rai(self, **dadus):
        return self.client.post(f'/painel/aplikasaun/konfig/{self.driver.pk}/', {'status': 'loke', **dadus})

    def _husu(self, versaun, app='driver', **h):
        return self.client.get('/api/v1/aplikasaun/', {'app': app, 'versaun': versaun}, **h).json()

    def test_update_foun_tarifa_mosu_ho_link_fahe(self):
        """Admin muda tarifa: pájina Aplikasaun hatudu update automátiku ho folin loos + link WhatsApp."""
        self._tama(self.admin)
        self.assertContains(self.client.get('/painel/aplikasaun/konfig/'), 'Seidauk iha update foun')
        self.client.post('/painel/tarifa-km/', {'ojek-modu': 'otomatiku', 'ojek-folin_hahu': '1.00', 'ojek-metru_hahu': '1000',
                                                'ojek-aumenta': '0.25', 'ojek-pasu_metru': '1000'})
        r = self.client.get('/painel/aplikasaun/konfig/')
        self.assertNotContains(r, 'Seidauk iha update foun')
        self.assertContains(r, 'Motor Kiik: 1 km $1.00 · 2 km $1.25 · 5 km $2.00')
        self.assertContains(r, 'http://testserver/#folin')
        self.assertContains(r, 'https://wa.me/?text=LIMORIDE%20tarifa%20foun')
        self.assertContains(r, 'class="border rounded p-3 mb-3 update-foun"', count=1)   # tema ida, update ida

    def test_admin_upload_apk_no_aplikasaun_tuan_hetan_avizu(self):
        import os
        self.assertEqual(self._husu('1.0.31'), {'foun': False})
        self._tama(self.admin)
        r = self.client.get('/painel/aplikasaun/konfig/')
        self.assertContains(r, 'value="http://testserver/aplikasaun/"')
        self.assertContains(r, 'upload APK uluk', count=2)          # link diretu mosu de'it bainhira iha APK
        self.assertNotContains(r, 'value="http://testserver/aplikasaun/driver/"')
        self.assertRedirects(self._rai(arkivu=_apk_test(), mensajem='Troka foto'), '/painel/aplikasaun/konfig/',
                             fetch_redirect_response=False)
        self.driver.refresh_from_db()
        self.assertEqual(self.driver.versaun, '1.0.40')             # husi APK rasik
        r = self.client.get('/painel/aplikasaun/konfig/')
        self.assertContains(r, 'value="http://testserver/aplikasaun/driver/"')
        self.assertNotContains(r, 'value="http://testserver/aplikasaun/kliente/"')
        self.assertContains(r, 'ne%27e%3A%20http%3A//testserver/aplikasaun/driver/')      # WhatsApp: ne'e (la'ós &#x27;)
        self.client.logout()
        self.client.cookies.clear()
        j = self._husu('1.0.31')
        self.assertEqual((j['foun'], j['versaun'], j['mensajem'], j['obrigatoriu'], j['link']),
                         (True, '1.0.40', 'Troka foto', False, 'http://testserver/aplikasaun/driver/'))
        for v in ('1.0.40', '1.0.41', '1.1', '', 'x'):              # foun ona / la hatene: la avizu
            self.assertFalse(self._husu(v)['foun'], v)
        self.assertTrue(self._husu('1.0.9')['foun'])                # númeru, la'ós testu
        self.assertFalse(self._husu('1.0.1', app='kliente')['foun'])
        # Públiku: la presiza login
        self.assertContains(self.client.get('/aplikasaun/'), '/aplikasaun/driver/')
        r = self.client.get('/aplikasaun/driver/')
        self.assertEqual(r['Content-Type'], 'application/vnd.android.package-archive')
        self.assertIn('LIMORIDE-Driver-1.0.40.apk', r['Content-Disposition'])
        r.close()
        # Kliente seidauk upload: ba pájina download (la'ós erru 404); app la iha = 404
        r = self.client.get('/aplikasaun/kliente/', follow=True)
        self.assertEqual(r.redirect_chain, [('/aplikasaun/', 302)])
        self.assertContains(r, 'Seidauk iha download')
        self.assertNotContains(r, 'href="/aplikasaun/kliente/"')
        self.assertEqual(self.client.get('/aplikasaun/seluk/').status_code, 404)
        # APK foun: file tuan lakon
        tuan = self.driver.arkivu.path
        self._tama(self.admin)
        self._rai(arkivu=_apk_test(versaun='1.0.41'))
        self.assertFalse(os.path.exists(tuan))
        # Play Store
        self._rai(link='https://play.google.com/store/apps/details?id=x', versaun='1.0.42', obrigatoriu='on')
        j = self._husu('1.0.41')
        self.assertEqual((j['link'], j['obrigatoriu']), ('https://play.google.com/store/apps/details?id=x', True))
        self.assertRedirects(self.client.get('/aplikasaun/driver/'), j['link'], fetch_redirect_response=False)
        self._rai(link='https://play.google.com/store/apps/details?id=x', versaun='1.0.42', status='taka')
        self.assertFalse(self._husu('1.0.1')['foun'])

    def test_apk_sala_no_ema_seluk_la_bele(self):
        self._tama(self.admin)
        for dadus in ({'arkivu': _apk_test('tl.limoride.limoride_kliente')},          # APK kliente iha driver
                      {'arkivu': SimpleUploadedFile('a.apk', b'PK la loos')}, {}, {'link': 'https://x.com', 'versaun': 'abc'},
                      {'link': 'http://x.com', 'versaun': '1.0.1'}):
            self.assertEqual(self._rai(**dadus).status_code, 200, dadus)
        self.driver.refresh_from_db()
        self.assertEqual((self.driver.versaun, self.driver.status), ('', 'taka'))
        self._tama(self._user('stf-a', 'Staff'))
        self._rai(arkivu=_apk_test())
        self.driver.refresh_from_db()
        self.assertEqual(self.driver.versaun, '')

    def test_haruka_avizu_email_no_push(self):
        from unittest import mock
        from django.core import mail
        from account.models import tb_device
        from .dadus_test import KLIENTE_TEST
        from .models import tb_aplikasaun, tb_aplikasaun_avizu
        k = tb_aplikasaun.objects.create(app='kliente', versaun='1.0.38', link='https://play.google.com/x', mensajem="Mapa di'ak")
        ema = [self._user(f'k{i}', 'Kliente') for i in range(5)]
        blokeadu = self._user('k-blok', 'Kliente')
        blokeadu.is_active = False
        blokeadu.save()
        User.objects.filter(pk=self._user('k-test', 'Kliente').pk).update(email=KLIENTE_TEST['email'])
        self._user('drv-x', 'Driver')
        url = f'/painel/aplikasaun/konfig/{k.pk}/haruka/email/'
        self._tama(self._user('stf-h', 'Staff'))
        self.client.post(url)
        self.assertEqual(len(mail.outbox), 0)                       # Staff la bele
        self._tama(self.admin)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertContains(self.client.get('/painel/aplikasaun/konfig/'), 'Email (<span>5</span>)')
        self.assertEqual(self.client.post(url, {'hahu': 1}).json(), {'haruka': 3, 'falla': 0, 'resta': 2, 'para': ''})
        self.assertEqual(self.client.post(url).json()['resta'], 0)
        self.assertEqual(self.client.post(url, {'hahu': 1}).json()['haruka'], 0)      # la haruka dala rua
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), sorted(u.email for u in ema))   # ida-idak ketak
        m = mail.outbox[0]
        self.assertIn('1.0.38', m.subject)
        self.assertIn('http://testserver/aplikasaun/kliente/', m.body)
        self.assertIn('href="http://testserver/aplikasaun/kliente/"', m.alternatives[0][0])
        # Versaun foun: haruka fali. Email falla: para, no klik foun koko fali
        k.versaun = '1.0.39'
        k.save()
        with mock.patch('Ojek.aplikasaun_haruka.EmailMultiAlternatives.send', side_effect=RuntimeError('x')), \
                self.assertLogs('Ojek.aplikasaun_haruka', 'ERROR'):
            j = self.client.post(url, {'hahu': 1}).json()
        self.assertEqual((j['haruka'], j['falla']), (0, 3))
        self.assertIn('Email la sai', j['para'])
        # Kuota Google besik hotu: para (rezerva ba kodigu login)
        with mock.patch('Ojek.aplikasaun_haruka._email', return_value=30):
            j = self.client.post(url, {'hahu': 1}).json()
        self.assertEqual((j['haruka'], j['resta']), (1, 4))
        self.assertIn('Kuota', j['para'])
        # Notifikasaun: ema ho telemovel de'it; Firebase seidauk iha = hateten, la marka haruka ona
        tb_device.objects.create(user=ema[0], token='tk1', app='kliente')
        url = url.replace('email', 'push')
        with override_settings(FCM_PROJECT_ID=''):
            self.assertIn('Firebase', self.client.post(url, {'hahu': 1}).json()['para'])
        self.assertFalse(tb_aplikasaun_avizu.objects.filter(kanal='push').exists())
        with mock.patch('Ojek.aplikasaun_haruka.push_ativu', return_value=True), \
                mock.patch('Ojek.aplikasaun_haruka.haruka_push') as p:
            self.assertEqual(self.client.post(url, {'hahu': 1}).json(), {'haruka': 1, 'falla': 0, 'resta': 0, 'para': ''})
        self.assertEqual(p.call_args.args[0], ema[0])
        self.assertIn('/aplikasaun/kliente/', p.call_args.args[2])
        # Seidauk iha APK: la bele haruka
        self.assertEqual(self.client.post(f'/painel/aplikasaun/konfig/{self.driver.pk}/haruka/email/').status_code, 404)

    def test_link_pajina_rasik_la_uza(self):
        """Admin prense link /aplikasaun/driver/ iha kampu Play Store: la bele fila ba nia an."""
        rasik = 'https://tulahau.pythonanywhere.com/aplikasaun/driver/'
        self._tama(self.admin)
        r = self._rai(link=rasik, versaun='1.0.32')
        self.assertContains(r, 'Husik mamuk no upload APK')
        # Dadus tuan ne'ebé sala ona iha server
        self.driver.link, self.driver.versaun, self.driver.status = rasik, '1.0.32', 'loke'
        self.driver.save()
        self.assertRedirects(self.client.get('/aplikasaun/driver/'), '/aplikasaun/', fetch_redirect_response=False)
        self.assertFalse(self._husu('1.0.1')['foun'])
        self.assertContains(self.client.get('/painel/aplikasaun/konfig/'), 'upload APK uluk', count=2)
        self.assertNotContains(self.client.get(f'/painel/aplikasaun/konfig/{self.driver.pk}/'), rasik)
        # Upload APK ho link sala: link hamoos, APK bele download
        self.assertEqual(self._rai(link=rasik, arkivu=_apk_test()).status_code, 302)
        self.driver.refresh_from_db()
        self.assertEqual((self.driver.link, self.driver.versaun), ('', '1.0.40'))
        r = self.client.get('/aplikasaun/driver/')
        self.assertEqual(r['Content-Type'], 'application/vnd.android.package-archive')
        r.close()

    def test_viajen_la_o_hela_la_avizu(self):
        from rest_framework.authtoken.models import Token
        self.driver.versaun, self.driver.link, self.driver.status, self.driver.obrigatoriu = '2.0', 'https://x.com', 'loke', True
        self.driver.save()
        user = self._user('drv-a', 'Driver')
        d = tb_driver.objects.create(
            troka_password=False, user=user, naran_kompletu='Budi', data_moris='1990-01-01', hela_fatin='Dili',
            email='drv-a@example.com', numeru_telefone='77123456', merek_motor='Honda', naran_motor='Beat',
            plat_motor='DILI 1', tipu_sim='A1', numeru_sim='S-a', foto_driver='driver/foto/x.png', status='antar',
            kor='#e6194b')
        h = {'HTTP_AUTHORIZATION': f'Token {Token.objects.create(user=user).key}'}
        self.assertTrue(self._husu('1.0', **h)['foun'])
        p = tb_pedidu.objects.create(kliente=self.admin, driver=d, foti_lat=-8.5, foti_lng=125.5, destinu_lat=-8.6,
                                     destinu_lng=125.6, distansia_km=1, tarifa=1, status='kaer')
        self.assertFalse(self._husu('1.0', **h)['foun'])
        p.status = 'remata'
        p.save()
        self.assertTrue(self._husu('1.0', **h)['foun'])

    def test_pajina_foun_loke_iha_zona_painel(self):
        self._tama(self.admin)
        for url in ('/painel/fatin/', '/painel/fatin/tambah/', '/painel/aplikasaun/konfig/'):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertEqual(self.client.get('/fatin/').status_code, 404)          # zona kliente: la iha


class _RespostaGoogle:
    def __init__(self, dadus):
        self.dadus = json.dumps(dadus).encode()

    def read(self):
        return self.dadus

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@override_settings(ZONA_PISAH=False, GOOGLE_MAPS_KEY='xave-test')
class GoogleMapaTest(TestCase):
    """Google Maps liu husi server: key la sai ba browser / aplikasaun; Google falla = OpenStreetMap / OSRM."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        from .models import tb_fatin
        tb_fatin.objects.create(naran='Plaza LIMORIDE', patokan='Oin', latitude=-8.55, longitude=125.55)
        self.kliente = User.objects.create_user('kli-g', email='kli-g@example.com', password='x-Pass-12345')
        self.kliente.groups.add(Group.objects.get_or_create(name='Kliente')[0])
        self.client.force_login(self.kliente)
        self.husu = []

    def _google(self, dadus):
        def urlopen(pedidu, timeout=None):
            self.husu.append(pedidu)
            if isinstance(dadus, Exception):
                raise dadus
            return _RespostaGoogle(dadus)
        return mock.patch('Main.google_mapa.urllib.request.urlopen', side_effect=urlopen)

    def test_buka_fatin_google(self):
        places = {'places': [{'displayName': {'text': 'Timor Plaza'}, 'formattedAddress': 'Comoro, Dili, Timor-Leste',
                              'location': {'latitude': -8.5531234, 'longitude': 125.5412345}}]}
        with self._google(places):
            j = self.client.get('/fatin/json/', {'q': 'plaza', 'google': 1}).json()
            self.client.get('/fatin/json/', {'q': 'Plaza', 'google': 1})      # cache: la husu Google dala rua
        self.assertEqual([f['naran'] for f in j['fatin']], ['Plaza LIMORIDE'])
        self.assertEqual((j['google_ativu'], j['google']), (True, [
            {'naran': 'Timor Plaza', 'detalle': 'Comoro, Dili, Timor-Leste', 'lat': -8.553123, 'lng': 125.541235}]))
        self.assertEqual(len(self.husu), 1)
        p = self.husu[0]
        corpo = json.loads(p.data)
        self.assertEqual((p.get_header('X-goog-api-key'), corpo['regionCode'], corpo['languageCode']), ('xave-test', 'TL', 'pt'))
        self.assertIn('rectangle', corpo['locationRestriction'])
        # Pájina / aplikasaun tuan (la haruka google=1): resposta hanesan uluk
        self.assertEqual(set(self.client.get('/fatin/json/', {'q': 'plaza'}).json()), {'fatin'})
        # API aplikasaun
        from rest_framework.authtoken.models import Token
        h = {'HTTP_AUTHORIZATION': f'Token {Token.objects.create(user=self.kliente).key}'}
        j = self.client.get('/api/v1/kliente/fatin/', {'q': 'plaza', 'google': 1}, **h).json()
        self.assertEqual(j['google'][0]['naran'], 'Timor Plaza')

    def test_google_falla_ka_la_iha_key(self):
        import urllib.error
        with self._google(urllib.error.URLError('x')), self.assertLogs('Main.google_mapa', 'WARNING'):
            j = self.client.get('/fatin/json/', {'q': 'plaza', 'google': 1}).json()
        self.assertEqual((j['google_ativu'], j['google']), (True, []))           # JS uza OpenStreetMap
        with override_settings(GOOGLE_MAPS_KEY=''), self._google({}):
            j = self.client.get('/fatin/json/', {'q': 'plaza', 'google': 1}).json()
            self.assertEqual(self.client.get('/fatin/naran/json/', {'lat': -8.5, 'lng': 125.5}).json(),
                             {'google_ativu': False, 'naran': ''})
            self.assertNotContains(self.client.get('/'), 'GOOGLE_MAPA')
        self.assertFalse(j['google_ativu'])
        self.assertEqual(len(self.husu), 1)

    def test_naran_fatin_google(self):
        geo = {'status': 'OK', 'results': [
            {'types': ['plus_code'], 'formatted_address': 'QH4G+2X Dili'},
            {'types': ['route'], 'formatted_address': 'Rua de Comoro, Dili, Timor-Leste'}]}
        with self._google(geo):
            j = self.client.get('/fatin/naran/json/', {'lat': -8.55, 'lng': 125.56}).json()
            r = self.client.get('/')
        self.assertEqual(j, {'google_ativu': True, 'naran': 'Rua de Comoro, Dili'})
        self.assertIn('key=xave-test', self.husu[0].full_url)
        self.assertContains(r, 'window.GOOGLE_MAPA')
        self.assertNotContains(r, 'xave-test')                                 # key la sai ba browser
        self.assertEqual(self.client.get('/fatin/naran/json/', {'lat': 'x'}).json()['google_ativu'], False)

    def test_distansia_tarifa_google(self):
        from .distansia import kalkula_distansia_dalan_km
        with self._google({'routes': [{'distanceMeters': 4321}]}):
            self.assertEqual(kalkula_distansia_dalan_km(-8.55, 125.55, -8.56, 125.58), 4.321)
            j = self.client.get('/distansia/json/', {'lat1': -8.55, 'lng1': 125.55, 'lat2': -8.56, 'lng2': 125.58}).json()
        self.assertEqual(j, {'km': 4.32})
        self.assertEqual(len(self.husu), 1)                                    # cache
        corpo = json.loads(self.husu[0].data)
        self.assertEqual((corpo['travelMode'], self.husu[0].get_header('X-goog-fieldmask')), ('DRIVE', 'routes.distanceMeters'))
        # Google la hatán: liña-lurus (OSRM mamuk iha tes)
        with self._google({'error': {'code': 403}}):
            km = kalkula_distansia_dalan_km(-8.50, 125.50, -8.51, 125.51)
        self.assertAlmostEqual(km, 1.56, places=1)
        self.assertEqual(self.client.get('/distansia/json/', {'lat1': 'a'}).json(), {'km': None})

    def test_limite_kada_uza_nain(self):
        from Main import google_mapa
        with mock.patch.object(google_mapa, 'buka', return_value=[]):
            for i in range(120):
                self.assertTrue(self.client.get('/fatin/json/', {'q': f'x{i}', 'google': 1}).json()['google_ativu'])
            self.assertFalse(self.client.get('/fatin/json/', {'q': 'y', 'google': 1}).json()['google_ativu'])


@override_settings(ZONA_PISAH=False, GOOGLE_TILES_KEY_ANDROID='xave-android', GOOGLE_TILES_KEY_WEB='xave-web',
                   GOOGLE_ANDROID_SHA1='AB12')
class PetaGoogleTest(TestCase):
    """Peta Google (satelite / mapa foun liu): server kria sesaun, aplikasaun / web simu URL tile."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.husu = []

    def _google(self, dadus):
        def urlopen(pedidu, timeout=None):
            self.husu.append(pedidu)
            if dadus is None:
                import urllib.error
                raise urllib.error.URLError('x')
            return _RespostaGoogle(dadus)
        return mock.patch('Main.google_mapa.urllib.request.urlopen', side_effect=urlopen)

    def test_aplikasaun_simu_url_tile(self):
        import time
        expiry = int(time.time()) + 86400 * 14
        with self._google({'session': 'SES', 'expiry': str(expiry)}):
            j = self.client.get('/api/v1/peta/').json()
            self.client.get('/api/v1/peta/')                     # cache: sesaun la kria fali
        self.assertEqual(j, {'google': True, 'expiry': expiry, 'atribuisaun': 'Google', 'android_cert': 'AB12',
                             'mapa': 'https://tile.googleapis.com/v1/2dtiles/{z}/{x}/{y}?session=SES&key=xave-android',
                             'satelite': 'https://tile.googleapis.com/v1/2dtiles/{z}/{x}/{y}?session=SES&key=xave-android'})
        self.assertEqual(len(self.husu), 2)                          # mapa + satelite
        tipu = [json.loads(p.data)['mapType'] for p in self.husu]
        self.assertEqual(tipu, ['roadmap', 'satellite'])
        self.assertEqual(json.loads(self.husu[1].data)['layerTypes'], ['layerRoadmap'])   # naran dalan iha satelite
        self.assertEqual((self.husu[0].get_header('X-android-package'), self.husu[0].get_header('X-android-cert')),
                         ('tl.limoride.limoride_kliente', 'AB12'))

    def test_google_falla_ka_la_iha_key(self):
        with self._google(None), self.assertLogs('Main.google_mapa', 'WARNING'):
            self.assertEqual(self.client.get('/api/v1/peta/').json(), {'google': False})
            self.assertEqual(self.client.get('/api/v1/peta/').json(), {'google': False})
        self.assertEqual(len(self.husu), 1)                          # falla rai minutu 5: la husu Google beibeik
        with override_settings(GOOGLE_TILES_KEY_ANDROID=''), self._google({'session': 'x'}):
            self.assertEqual(self.client.get('/api/v1/peta/').json(), {'google': False})
        self.assertEqual(len(self.husu), 1)

    def test_web(self):
        import time
        with self._google({'session': 'WEB', 'expiry': str(int(time.time()) + 86400 * 14)}):
            r = self.client.get('/aplikasaun/')
        self.assertContains(r, 'id="peta-google"')
        self.assertContains(r, 'session=WEB')
        self.assertEqual(self.husu[0].get_header('Referer'), 'https://testserver/')
        with override_settings(GOOGLE_TILES_KEY_WEB=''):
            self.assertNotContains(self.client.get('/aplikasaun/'), 'peta-google')

    def test_mapbox_bainhira_google_la_iha(self):
        """Google la iha: satelite Mapbox (token pk.) ba aplikasaun no web; mapa normal hela OpenStreetMap."""
        token = 'pk.eyJ1IjoibGltb3JpZGUifQ.abc_DEF-123'
        with override_settings(GOOGLE_TILES_KEY_ANDROID='', GOOGLE_TILES_KEY_WEB='', MAPBOX_TOKEN=token), \
                self._google({'session': 'x'}):
            j = self.client.get('/api/v1/peta/').json()
            r = self.client.get('/aplikasaun/')
        self.assertEqual(self.husu, [])                              # la bolu Google
        self.assertTrue(j['google'])
        self.assertNotIn('mapa', j)
        self.assertEqual(j['atribuisaun'], '© Mapbox © OpenStreetMap')
        self.assertEqual(j['satelite'], 'https://api.mapbox.com/styles/v1/mapbox/satellite-streets-v12/tiles/256/'
                                        '{z}/{x}/{y}@2x?access_token=' + token)
        self.assertContains(r, 'id="peta-google"')
        self.assertContains(r, 'satellite-streets-v12')
        with override_settings(GOOGLE_TILES_KEY_ANDROID='', MAPBOX_TOKEN=''):
            self.assertEqual(self.client.get('/api/v1/peta/').json(), {'google': False})

    def test_token_mapbox_loos(self):
        from tulahau.settings import token_mapbox_loos
        self.assertEqual(token_mapbox_loos(' pk.abc.DEF_1-2 '), 'pk.abc.DEF_1-2')
        for sala in ('', None, 'sk.abc.def', 'pk.abc', 'token-mapbox', 'pk.a b.c'):
            self.assertEqual(token_mapbox_loos(sala), '')

    def test_komandu_pasang_mapbox(self):
        import io
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        env = Path(tempfile.mkdtemp()) / '.env'
        env.write_text('DJANGO_DEBUG=0\n', encoding='utf-8')
        token = 'pk.eyJ1IjoibGltb3JpZGUifQ.segredu123456'
        out = io.StringIO()
        with mock.patch('getpass.getpass', side_effect=['sk.segredu.x', token]):
            call_command('pasang_mapbox', file=str(env), stdout=out)
        self.assertIn(f'MAPBOX_TOKEN={token}', env.read_text(encoding='utf-8'))
        self.assertIn('SEGREDU (sk.)', out.getvalue())
        self.assertNotIn(token, out.getvalue())                      # ekran hatudu subar de'it
        out = io.StringIO()
        call_command('pasang_mapbox', file=str(env), haree=True, stdout=out)
        self.assertIn('MAPBOX_TOKEN = pk.eyJ...3456', out.getvalue())
        call_command('pasang_mapbox', file=str(env), hamoos=True, stdout=io.StringIO())
        self.assertIn('MAPBOX_TOKEN=\n', env.read_text(encoding='utf-8'))
