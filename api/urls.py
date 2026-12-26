from django.urls import path

from . import views, Kviews, Dviews, Xviews, Tviews, Pviews, Fviews

# API v1 ba aplikasaun Flutter (LIMORIDE Kliente no LIMORIDE Driver). Header: 'Authorization: Token <token>'
urlpatterns = [
    # Autentikasaun
    path('auth/nasaun/', views.nasaun_lista, name='api_nasaun'),
    path('auth/kliente/rejistu/', views.kliente_rejistu, name='api_kliente_rejistu'),
    path('auth/kliente/tama/', views.kliente_tama, name='api_kliente_tama'),
    path('auth/kliente/haruka-fali/', views.kliente_haruka_fali, name='api_kliente_haruka_fali'),
    path('auth/kliente/konfirma/', views.kliente_konfirma, name='api_kliente_konfirma'),
    path('auth/driver/login/', views.driver_login, name='api_driver_login'),
    path('auth/troka-password/', views.troka_password, name='api_troka_password'),
    path('auth/logout/', views.logout, name='api_logout'),
    path('ime/', views.ime, name='api_ime'),
    path('device/', views.device, name='api_device'),
    path('aplikasaun/', Xviews.aplikasaun, name='api_aplikasaun'),
    path('server/', Xviews.server, name='api_server'),
    path('peta/', Xviews.peta, name='api_peta'),

    # Kliente
    path('kliente/driver/', Kviews.driver_lista, name='api_driver_lista'),
    path('kliente/fatin/', Kviews.fatin, name='api_fatin'),
    path('fatin/naran/', Kviews.fatin_naran, name='api_fatin_naran'),
    path('kliente/estimasaun/', Kviews.estimasaun, name='api_estimasaun'),
    path('kliente/bokin/', Kviews.bokin, name='api_bokin'),

    # Komun (kliente no driver)
    path('pedidu/', Kviews.pedidu_lista, name='api_pedidu_lista'),
    path('pedidu/<int:pk>/', Kviews.pedidu_detail, name='api_pedidu_detail'),
    path('pedidu/<int:pk>/kansela/', Kviews.pedidu_kansela, name='api_pedidu_kansela'),
    path('pedidu/<int:pk>/chat/', Kviews.chat, name='api_chat'),
    path('razaun-kansela/', Kviews.razaun_kansela, name='api_razaun_kansela'),
    path('chat/arkivu/<int:pk>/', Kviews.chat_arkivu, name='api_chat_arkivu'),
    path('chat/mensajem/<int:pk>/hamoos/', Kviews.chat_hamoos, name='api_chat_hamoos'),
    path('foto/driver/<int:pk>/', Kviews.foto_driver, name='api_foto_driver'),

    # Driver
    path('driver/lokasaun/', Dviews.lokasaun, name='api_driver_lokasaun'),
    path('driver/status/', Dviews.status, name='api_driver_status'),
    path('driver/foto/', Dviews.foto, name='api_driver_foto'),
    path('driver/pedidu/', Dviews.pedidu, name='api_driver_pedidu'),
    path('driver/pedidu/<int:pk>/simu/', Dviews.simu, name='api_driver_simu'),
    path('driver/pedidu/<int:pk>/rejeita/', Dviews.rejeita, name='api_driver_rejeita'),
    path('driver/pedidu/<int:pk>/kaer/', Dviews.kaer, name='api_driver_kaer'),
    path('driver/pedidu/<int:pk>/remata/', Dviews.remata, name='api_driver_remata'),
    path('driver/pedidu/<int:pk>/multa-lunas/', Dviews.multa_lunas, name='api_driver_multa_lunas'),
    path('driver/depozitu/', Dviews.depozitu, name='api_driver_depozitu'),
    path('driver/notifikasaun/', Dviews.notifikasaun, name='api_driver_notifikasaun'),

    # Hanesan web: driver hotu ho status, lista chat, nada, disionáriu lian
    path('driver/mapa-hotu/', Dviews.mapa_hotu, name='api_driver_mapa_hotu'),
    path('kliente/driver/hotu/', Xviews.driver_hotu, name='api_driver_hotu'),
    path('chat/', Xviews.chat_lista, name='api_chat_lista'),
    path('chat/foun/', Xviews.chat_foun, name='api_chat_foun'),
    path('nada/', Xviews.nada, name='api_nada'),
    path('lian/', Xviews.lian, name='api_lian'),
    path('tarifa/', Xviews.tarifa, name='api_tarifa'),
    # Dadus Test (KLIENTE TEST de'it): tarifa tuir kadeira + driver test
    path('kliente/dadus-test/', Tviews.dadus_test, name='api_dadus_test'),
    # Premiu tuir fitun (kliente no driver)
    path('koin/', Pviews.koin, name='api_koin'),
    path('koin/foti/', Pviews.koin_foti, name='api_koin_foti'),
    path('koin/premiu/<int:pk>/foto/', Pviews.premiu_foto, name='api_premiu_foto'),
    # Komentáriu / keixa (kliente no driver)
    path('komentariu/', Fviews.komentariu, name='api_komentariu'),
    path('komentariu/<int:pk>/foto/', Fviews.komentariu_foto, name='api_komentariu_foto'),
]
