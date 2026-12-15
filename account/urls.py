from django.urls import path
from django.contrib.auth.decorators import login_required
from . import views, Lviews

urlpatterns = [
    # Painel (staff/driver): email + password
    path('login/', views.LoginPainelView.as_view(), name='login'),
    path('login/hein/', views.login_hein, name='login_hein'),
    path('login/hein/status/', views.login_hein_json, name='login_hein_json'),
    path('login/konfirma/<str:token>/', views.login_konfirma, name='login_konfirma'),
    path('logout/', views.logout_view, name='logout'),
    path('troka-password/', login_required(views.TrokaPasswordView.as_view()), name='troka_password'),
    # Kliente no driver: hili nada notifikasaun
    path('nada/', views.nada_konfigurasaun, name='nada_konfigurasaun'),
    # Kliente: naran kompletu + email -> kodigu konfirmasaun
    path('rejistu/', views.rejistu_kliente, name='rejistu_kliente'),
    path('tama/', views.tama_kliente, name='tama_kliente'),     # kliente ne'ebé iha konta ona (telemóvel seluk)
    path('konfirma/', views.konfirma_kodigu, name='konfirma_kodigu'),
    path('konfirma/haruka-fali/', views.haruka_kodigu_fali, name='haruka_kodigu_fali'),

    # Painel: kliente (Superadmin, Admin, Staff)
    path('kliente/', Lviews.lista_kliente, name='lista_kliente'),
    path('notifikasaun-staff/', Lviews.notifikasaun_staff_json, name='notifikasaun_staff_json'),
    path('notifikasaun-staff/lee/', Lviews.notifikasaun_staff_lee, name='notifikasaun_staff_lee'),
    path('kliente/<int:pk>/', Lviews.kliente_detail, name='kliente_detail'),
    path('kliente/<int:pk>/haruka-kodigu/', Lviews.kliente_haruka_kodigu, name='kliente_haruka_kodigu'),
    path('kliente/<int:pk>/bloku/', Lviews.kliente_bloku, name='kliente_bloku'),

    # Painel: konta internu no log (Superadmin de'it)
    path('konta/', Lviews.lista_konta, name='lista_konta'),
    path('konta/foun/', Lviews.konta_foun, name='konta_foun'),
    path('konta/<int:pk>/toggle/', Lviews.konta_toggle, name='konta_toggle'),
    path('konta/<int:pk>/reset-password/', Lviews.konta_reset_password, name='konta_reset_password'),
    path('konta/<int:pk>/munisipiu/', Lviews.konta_munisipiu, name='konta_munisipiu'),
    path('log/', Lviews.lista_log, name='lista_log'),
]

