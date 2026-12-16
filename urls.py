from django.urls import path

from . import views

urlpatterns = [
    path("", views.painel, name="painel"),
    path("ativos/", views.lista, name="lista"),
    path("ativos/novo/", views.novo, name="novo"),
    path("ativos/<int:pk>/", views.detalhe, name="detalhe"),
    path("ativos/<int:pk>/editar/", views.editar, name="editar"),
    path("ativos/<int:pk>/movimentar/", views.movimentar, name="movimentar"),
    path("ativos/<int:pk>/manutencao/", views.abrir_manutencao, name="abrir_manutencao"),
    path("ativos/<int:pk>/baixar/", views.baixar, name="baixar"),
    path("ativos/<int:pk>/qr.png", views.qr_png, name="qr_png"),
    path("ativos/<int:pk>/etiqueta/", views.etiqueta, name="etiqueta"),
    path("manutencao/<int:pk>/fechar/", views.fechar_manutencao, name="fechar_manutencao"),
]
