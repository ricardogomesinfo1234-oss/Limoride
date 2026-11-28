from django.urls import path
from . import views

urlpatterns = [
    path('kartaun/', views.kartaun_lista, name='kartaun_lista'),
    path('kartaun/imprime/', views.kartaun_imprime, name='kartaun_imprime'),
]
