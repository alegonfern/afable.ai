from django.urls import path

from . import views

P = '<slug:slug>/documentos/'

urlpatterns = [
    path(P + 'estilo/', views.EstiloView.as_view(), name='documentos-estilo'),
    path(P + 'ejemplo/', views.MuestraView.as_view(), name='documentos-ejemplo'),
]
