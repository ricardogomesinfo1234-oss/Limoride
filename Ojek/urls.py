from django.urls import path
from . import views, Lviews, Fviews, lokasaun_views, online_views, depozitu_views, chat_views, Oviews, tarifa_kareta, dadus_test, online_kliente, koin_views, komentariu_views, fatin_views, aplikasaun_views

urlpatterns = [
    # Mapa no bokin
    path('mapa-json/', views.mapa_json, name='mapa_json'),
    path('ojek/<int:pk>/', views.driver_detail, name='driver_detail'),
    path('ojek/<int:pk>/bokin/', views.bokin, name='bokin'),
    path('pedidu/', Lviews.lista_pedidu, name='lista_pedidu'),
    path('pedidu/kliente-json/', views.pedidu_kliente_json, name='pedidu_kliente_json'),
    path('pedidu/<int:pk>/', views.pedidu_detail, name='pedidu_detail'),
    path('pedidu/<int:pk>/json/', views.pedidu_json, name='pedidu_json'),
    path('pedidu/<int:pk>/kansela/', views.pedidu_kansela, name='pedidu_kansela'),
    # Chat kliente-driver (teks, voz, foto)
    path('chat/', chat_views.chat_lista, name='chat_lista'),
    path('chat/foun-json/', chat_views.chat_foun_json, name='chat_foun_json'),
    path('chat/<int:pk>/', chat_views.chat_pajina, name='chat_pajina'),
    path('pedidu/<int:pk>/chat/', chat_views.chat_json, name='chat_json'),
    path('pedidu/<int:pk>/chat/haruka/', chat_views.chat_haruka, name='chat_haruka'),
    path('chat/arkivu/<int:pk>/', chat_views.chat_arkivu, name='chat_arkivu'),
    path('chat/mensajem/<int:pk>/hamoos/', chat_views.chat_hamoos, name='chat_hamoos'),

    # Driver
    path('driver/', views.driver_dashboard, name='driver_dashboard'),
    path('driver/mapa/', views.driver_mapa, name='driver_mapa'),
    path('driver/mapa-hotu/', views.driver_mapa_hotu, name='driver_mapa_hotu'),
    path('driver/mapa-hotu/json/', views.driver_mapa_hotu_json, name='driver_mapa_hotu_json'),
    path('driver/notifikasaun/', views.driver_notifikasaun, name='driver_notifikasaun'),
    path('driver/lokasaun/', views.driver_lokasaun, name='driver_lokasaun'),
    path('driver/gps-erro/', views.driver_gps_erro, name='driver_gps_erro'),
    path('driver/pedidu-json/', views.driver_pedidu_json, name='driver_pedidu_json'),
    path('driver/status/', Fviews.driver_status, name='driver_status'),
    path('driver/foto/', Fviews.driver_foto, name='driver_foto'),
    path('driver/notifikasaun/<int:pk>/', views.notifikasaun_loke, name='notifikasaun_loke'),
    path('driver/pedidu/<int:pk>/simu/', views.pedidu_simu, name='pedidu_simu'),
    path('driver/pedidu/<int:pk>/rejeita/', views.pedidu_rejeita, name='pedidu_rejeita'),
    path('driver/pedidu/<int:pk>/kaer/', views.pedidu_kaer, name='pedidu_kaer'),
    path('driver/pedidu/<int:pk>/remata/', views.pedidu_remata, name='pedidu_remata'),
    path('driver/pedidu/<int:pk>/kansela/', views.pedidu_kansela_driver, name='pedidu_kansela_driver'),
    path('driver/pedidu/<int:pk>/multa-lunas/', views.pedidu_multa_lunas, name='pedidu_multa_lunas'),

    # Admin
    path('mapa-admin/', Lviews.mapa_admin, name='mapa_admin'),
    path('tarifa-km/', Fviews.tarifa_km, name='tarifa_km'),
    path('tarifa-kareta/', tarifa_kareta.tarifa_kareta, name='tarifa_kareta'),
    path('tarifa-kareta/eksporta/', tarifa_kareta.tarifa_kareta_eksporta, name='tarifa_kareta_eksporta'),
    path('tarifa-kareta/importa/', tarifa_kareta.tarifa_kareta_importa, name='tarifa_kareta_importa'),
    path('tarifa-kareta/tambah/', tarifa_kareta.tarifa_kareta_tambah, name='tarifa_kareta_tambah'),
    path('tarifa-kareta/<int:pk>/edit/', tarifa_kareta.tarifa_kareta_edit, name='tarifa_kareta_edit'),
    path('tarifa-kareta/<int:pk>/hamoos/', tarifa_kareta.tarifa_kareta_hamoos, name='tarifa_kareta_hamoos'),
    # Fatin LIMORIDE: database fatin rasik + buka fatin (kliente)
    path('fatin/', fatin_views.fatin_lista, name='fatin_lista'),
    path('fatin/json/', fatin_views.fatin_json, name='fatin_json'),
    path('fatin/tambah/', fatin_views.fatin_tambah, name='fatin_tambah'),
    path('fatin/<int:pk>/edit/', fatin_views.fatin_edit, name='fatin_edit'),
    path('fatin/<int:pk>/hamoos/', fatin_views.fatin_hamoos, name='fatin_hamoos'),

    # Aplikasaun telemovel: download / update (públiku) + versaun foun (Admin)
    path('aplikasaun/', aplikasaun_views.aplikasaun, name='aplikasaun'),
    path('aplikasaun/konfig/', aplikasaun_views.aplikasaun_admin, name='aplikasaun_admin'),
    path('aplikasaun/konfig/<int:pk>/', aplikasaun_views.aplikasaun_edit, name='aplikasaun_edit'),
    path('aplikasaun/konfig/<int:pk>/haruka/<slug:kanal>/', aplikasaun_views.aplikasaun_haruka, name='aplikasaun_haruka'),
    path('aplikasaun/<slug:app>/', aplikasaun_views.aplikasaun_download, name='aplikasaun_download'),
    path('dadus-test/', dadus_test.dadus_test, name='dadus_test'),
    path('online/', online_kliente.driver_online_kliente, name='driver_online_kliente'),
    path('dadus-test/<str:tipu>/kria/', dadus_test.dadus_test_kria, name='dadus_test_kria'),
    path('dadus-test/<str:tipu>/hamoos/', dadus_test.dadus_test_hamoos, name='dadus_test_hamoos'),
    path('dadus-test/<str:tipu>/online/', dadus_test.dadus_test_online, name='dadus_test_online'),
    path('dadus-test-tama/<str:token>/', dadus_test.dadus_test_tama, name='dadus_test_tama'),
    path('dadus-test-kliente/<str:aksaun>/', dadus_test.dadus_test_kliente, name='dadus_test_kliente'),
    # Koin no Premiu: admin (painel) + pájina Koin kliente / driver
    path('koin/', koin_views.koin_admin, name='koin_admin'),
    path('koin/konfig/', koin_views.koin_konfig, name='koin_konfig'),
    path('koin/premiu/tambah/', koin_views.premiu_tambah, name='premiu_tambah'),
    path('koin/premiu/<int:pk>/edit/', koin_views.premiu_edit, name='premiu_edit'),
    path('koin/premiu/<int:pk>/hamoos/', koin_views.premiu_hamoos, name='premiu_hamoos'),
    path('koin/hetan/<int:pk>/<str:aksaun>/', koin_views.premiu_responde, name='premiu_responde'),
    path('koin/foti/<int:user_pk>/<int:pk>/', koin_views.premiu_foti_admin, name='premiu_foti_admin'),
    path('koin-hau/', koin_views.koin_hau, name='koin_hau'),
    path('koin-hau/foti/<int:pk>/', koin_views.koin_foti, name='koin_foti'),
    # Komentáriu / keixa: kliente / driver haruka, Admin / Staff hatán
    path('komentariu-hau/', komentariu_views.komentariu_hau, name='komentariu_hau'),
    path('komentariu/', komentariu_views.komentariu_lista, name='komentariu_lista'),
    path('komentariu/<int:pk>/', komentariu_views.komentariu_detail, name='komentariu_detail'),
    path('komentariu/<int:pk>/foto/', komentariu_views.komentariu_foto, name='komentariu_foto'),
    path('tarifa-km/kurangu/tambah/', Fviews.komisaun_tambah, name='komisaun_tambah'),
    path('tarifa-km/kurangu/<int:pk>/edit/', Fviews.komisaun_edit, name='komisaun_edit'),
    path('tarifa-km/kurangu/<int:pk>/hamoos/', Fviews.komisaun_hamoos, name='komisaun_hamoos'),
    path('multa-kansela/', Fviews.multa_kansela, name='multa_kansela'),
    path('tempu-simu/', Fviews.tempu_simu, name='tempu_simu'),
    path('lista-driver/', Lviews.lista_driver, name='lista_driver'),
    path('lista-driver/<int:pk>/', Lviews.driver_admin_detail, name='driver_admin_detail'),
    path('lista-driver/<int:pk>/status/', Fviews.driver_status, name='driver_status_admin'),
    path('driver-foun/', Fviews.driver_foun, name='driver_foun'),
    path('lista-driver/<int:pk>/edit/', Fviews.driver_edit, name='driver_edit'),
    path('lista-driver/<int:pk>/aprova/', Fviews.driver_aprova, name='driver_aprova'),
    path('lista-driver/<int:pk>/hapus/', Fviews.driver_hapus, name='driver_hapus'),
    path('lista-driver/<int:pk>/reset-password/', Fviews.driver_reset_password, name='driver_reset_password'),
    path('relatoriu/', Lviews.relatoriu, name='relatoriu'),
    path('rankin/', Lviews.rankin, name='rankin'),
    path('owner/', Oviews.owner_dashboard, name='owner_dashboard'),

    # Lokasaun administrativu (munisipiu, postu, suku, aldeia)
    path('lokasaun/', lokasaun_views.lokasaun_lista, name='lokasaun_lista'),
    path('lokasaun/aumenta/', lokasaun_views.lokasaun_aumenta, name='lokasaun_aumenta'),
    path('lokasaun/hasai/', lokasaun_views.lokasaun_hasai, name='lokasaun_hasai'),

    # Dashboard driver online (ojek motor + kareta)
    path('driver-online/', online_views.online_dashboard, name='online_dashboard'),
    path('driver-online/relatoriu/', online_views.online_relatoriu, name='online_relatoriu'),
    path('driver-online/<str:tipu>/', online_views.online_dashboard, name='online_tipu'),

    # Depozitu driver (Admin/Superadmin) & pájina bloku driver
    path('depozitu/', depozitu_views.depozitu_lista, name='depozitu_lista'),
    path('depozitu/<int:pk>/', depozitu_views.depozitu_tambah, name='depozitu_tambah'),
    path('depozitu/<int:pk>/rekap-selu/', depozitu_views.rekap_selu, name='rekap_selu'),
    path('depozitu/transasaun/<int:pk>/edit/', depozitu_views.transasaun_edit, name='transasaun_edit'),
    path('depozitu/transasaun/<int:pk>/hamoos/', depozitu_views.transasaun_hamoos, name='transasaun_hamoos'),
    path('driver/bloku/', depozitu_views.driver_bloku, name='driver_bloku'),
    path('driver/depozitu/', depozitu_views.driver_depozitu, name='driver_depozitu'),
]


