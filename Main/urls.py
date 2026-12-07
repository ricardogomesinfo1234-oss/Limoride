from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('lian/<str:kodigu>/', views.troka_lian, name='troka_lian'),
]
