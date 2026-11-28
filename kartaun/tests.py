from datetime import date

from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from django.urls import reverse

from Ojek.models import tb_driver


@override_settings(ZONA_PISAH=False)
class KartaunTest(TestCase):
    def setUp(self):
        self.admin = self._user('admin@x.com', 'Admin')

    def _user(self, email, grupu, ativu=True):
        user = User.objects.create_user(username=email, email=email, password='x', is_active=ativu)
        user.groups.add(Group.objects.get_or_create(name=grupu)[0])
        return user

    def _driver(self, n, ativu=True):
        email = f'd{n}@x.com'
        return tb_driver.objects.create(
            user=self._user(email, 'Driver', ativu), naran_kompletu=f'Driver {n:02d}', data_moris=date(1994, 3, 12),
            hela_fatin='Dili', email=email, numeru_telefone='77000000', merek_motor='Honda', naran_motor='Beat',
            plat_motor=f'TL {n}', tipu_sim='A1', foto_driver='driver/foto/x.png')

    def test_imprime_barak_dala_ida(self):
        driver = [self._driver(n) for n in range(1, 7)]
        self.client.force_login(self.admin)
        r = self.client.get(reverse('kartaun_imprime'), {'id': [d.pk for d in driver]})
        self.assertEqual([len(p) for p in r.context['pajina']], [5, 1])
        self.assertContains(r, f'LMR-{driver[0].pk:05d}')
        self.assertContains(r, '<svg', count=6)
        r = self.client.get(reverse('kartaun_imprime'), {'id': [d.pk for d in driver], 'modu': 'duplex'})
        self.assertEqual([len(p) for p in r.context['pajina']], [6])

    def test_driver_seidauk_aprova_la_tama(self):
        ok, hein = self._driver(1), self._driver(2, ativu=False)
        self.client.force_login(self.admin)
        r = self.client.get(reverse('kartaun_lista'))
        self.assertEqual(list(r.context['driver']), [ok])
        r = self.client.get(reverse('kartaun_imprime'), {'id': [hein.pk]})
        self.assertRedirects(r, reverse('kartaun_lista'), fetch_redirect_response=False)

    def test_driver_la_bele_asesu(self):
        driver = self._driver(1)
        self.client.force_login(driver.user)
        r = self.client.get(reverse('kartaun_imprime'), {'id': [driver.pk]})
        self.assertNotEqual(r.status_code, 200)
