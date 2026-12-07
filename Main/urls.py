from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('instala/', views.instala_app, name='instala_app'),
    path('instala/ok/', views.instala_ok, name='instala_ok'),
    path('lian/<str:kodigu>/', views.troka_lian, name='troka_lian'),
    path('manifest.webmanifest', views.manifest, name='manifest'),
    path('sw.js', views.service_worker, name='service_worker'),
    path('push/rejistu/', views.push_rejistu, name='push_rejistu'),
]
