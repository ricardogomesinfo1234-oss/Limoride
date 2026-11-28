from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse
from .decorators import SUPERADMIN, grupu_user
from .models import tb_log
from .seguransa import liu_limite


def _bele_tama_admin(request):
    """Django admin: Superadmin de'it (aktivu, superuser, grupu Superadmin)."""
    user = request.user
    return user.is_active and user.is_superuser and grupu_user(user) == SUPERADMIN


admin.site.has_permission = _bele_tama_admin
admin.site.site_header = 'LIMORIDE - Superadmin'
admin.site.site_title = 'LIMORIDE Superadmin'

_login_admin_asli = admin.site.login


def _login_admin_limite(request, extra_context=None):
    """Login Django admin: limite tentativa sala hanesan login painel (admin default la iha limite)."""
    if request.method == 'POST' and liu_limite(request, 'admin_login', settings.LOGIN_TENTATIVA_MAKS,
                                               settings.LOGIN_BLOKU_SEGUNDU, konta=False):
        return HttpResponse('Tentativa liu limite. Hein uitoan.', status=429)
    resposta = _login_admin_asli(request, extra_context)
    if request.method == 'POST' and resposta.status_code != 302:
        liu_limite(request, 'admin_login', settings.LOGIN_TENTATIVA_MAKS, settings.LOGIN_BLOKU_SEGUNDU)
    return resposta


admin.site.login = _login_admin_limite


@admin.register(tb_log)
class LogAdmin(admin.ModelAdmin):
    list_display = ('data', 'aksaun', 'naran_user', 'zona', 'ip', 'deskrisaun')
    list_filter = ('aksaun', 'zona')
    search_fields = ('naran_user', 'deskrisaun')

    # Log la bele troka/hamoos (audit)
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
