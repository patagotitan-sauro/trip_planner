from django.urls import path

from . import views

app_name = "despesas"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("nova/", views.criar, name="criar"),
    path("compras/nova/", views.criar_compra, name="criar_compra"),
    path("compras/extrato/", views.extrato, name="extrato"),
    path("compras/sacar/<str:tipo>/<str:moeda>/", views.sacar, name="sacar"),
    path("saques/<int:pk>/excluir/", views.excluir_saque, name="excluir_saque"),
    path("compras/<int:pk>/editar/", views.editar_compra, name="editar_compra"),
    path("compras/<int:pk>/excluir/", views.excluir_compra, name="excluir_compra"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/excluir/", views.excluir, name="excluir"),
    path("<int:pk>/efetivar/", views.efetivar, name="efetivar"),
]
