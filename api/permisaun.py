"""Permisaun API tuir grupu (role): Kliente ka Driver. Driver ho password husi admin tenke troka uluk."""
from rest_framework.permissions import BasePermission

from account.decorators import DRIVER, KLIENTE, grupu_user
from .erro import ErroApi


class EhKliente(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if grupu_user(request.user) != KLIENTE or not request.user.is_active:
            raise ErroApi('api_la_kliente', 403, 'la_kliente')
        return True


class EhDriver(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if grupu_user(request.user) != DRIVER or not request.user.is_active or not hasattr(request.user, 'driver'):
            raise ErroApi('api_la_driver', 403, 'la_driver')
        if request.user.driver.troka_password:
            raise ErroApi('api_troka_password', 403, 'troka_password')
        return True


class EhKlienteKaDriver(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        grupu = grupu_user(request.user)
        if grupu not in (KLIENTE, DRIVER) or not request.user.is_active:
            raise ErroApi('api_la_bele', 403, 'la_bele')
        if grupu == DRIVER and request.user.driver.troka_password:
            raise ErroApi('api_troka_password', 403, 'troka_password')
        return True
