from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


class EmailBackend(ModelBackend):
    """Login ho email (driver, admin) ka username (admin). Kliente la iha password."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or password is None:
            return None
        user = (User.objects.filter(email__iexact=username.strip()).first()
                or User.objects.filter(username__iexact=username.strip()).first())
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
