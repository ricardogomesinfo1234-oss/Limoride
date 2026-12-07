from django.contrib import admin
from django.urls import path, re_path, include
from django.conf import settings
from Main.views import media_aman

urlpatterns = [
    # Enderesu Django admin bele troka iha .env (DJANGO_ADMIN_URL=naran-segredu/), default 'admin/'
    path(settings.ADMIN_URL, admin.site.urls),
    # API REST ba aplikasaun telemovel Flutter (LIMORIDE Kliente / LIMORIDE Driver)
    path('api/v1/', include('api.urls')),
    path('', include('Main.urls')),
    path('', include('account.urls')),
    path('', include('Ojek.urls')),
    path('', include('kartaun.urls')),
    # Media (foto/SIM/dokumentu): liuhusi Django ho login, la direta husi web server
    re_path(r'^%s(?P<path>.*)$' % settings.MEDIA_URL.lstrip('/'), media_aman),
]
