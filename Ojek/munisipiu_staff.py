"""Limite Staff tuir munisípiu: Staff haree no jere driver (no nia depozitu, viajen, mapa, relatoriu)
iha munisípiu ne'ebé Admin hili ba nia de'it. Superadmin / Admin / Owner haree hotu."""
from django.shortcuts import get_object_or_404

from account.decorators import STAFF, grupu_user


def limita(user):
    """True = Staff (dadus tenke filtra tuir munisípiu)."""
    return grupu_user(user) == STAFF


def munisipiu_staff(user):
    """Munisípiu Staff nian (tb_munisipiu) ka None (seidauk hili / la'ós Staff)."""
    rel = getattr(user, 'staff_munisipiu', None) if user.is_authenticated else None
    return rel.munisipiu if rel else None


def filtra_driver(qs, user, campu=''):
    """Filtra queryset tuir munisípiu driver. campu = dalan ba driver (ex. 'driver__', 'depozitu__driver__').
    Staff seidauk iha munisípiu: la haree buat ida."""
    if not limita(user):
        return qs
    mun = munisipiu_staff(user)
    if mun is None:
        return qs.none()
    return qs.filter(**{f'{campu}municipiu': mun})


def driver_ka_404(user, pk, qs=None):
    """Driver ida (404 se Staff no driver iha munisípiu seluk)."""
    from .models import tb_driver
    return get_object_or_404(filtra_driver(qs if qs is not None else tb_driver.objects.all(), user), pk=pk)
