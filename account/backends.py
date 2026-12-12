from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


def _tenke_troka_se_default(user, password):
    """Driver tama ho password default (DRIVER_PASSWORD_BASE / password antigu): tenke troka uluk molok
    loke dashboard (web: TrokaPasswordMiddleware, app: API 403 troka_password)."""
    if password not in {settings.DRIVER_PASSWORD_BASE, settings.DRIVER_PASSWORD_TUAN} - {''}:
        return
    driver = getattr(user, 'driver', None)
    if driver is not None and not driver.troka_password:
        driver.troka_password = True
        driver.save(update_fields=['troka_password'])


class EmailBackend(ModelBackend):
    """Login ho email (driver, admin) ka username (admin). Kliente la iha password."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or password is None:
            return None
        user = (User.objects.filter(email__iexact=username.strip()).first()
                or User.objects.filter(username__iexact=username.strip()).first())
        if user and user.check_password(password) and self.user_can_authenticate(user):
            _tenke_troka_se_default(user, password)
            return user
        return None
