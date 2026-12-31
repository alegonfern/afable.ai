"""Dashboards colgados de la Empresa: `/api/v1/workspaces/<slug>/dashboards/...`."""

from django.urls import path

from . import views

P = '<slug:slug>/dashboards/'

urlpatterns = [
    path(P, views.DashboardsView.as_view(), name='dashboards'),
    path(P + 'catalogo/', views.CatalogoView.as_view(), name='dashboards-catalogo'),
    path(P + '<int:pk>/', views.DashboardView.as_view(), name='dashboard'),
    path(P + '<int:pk>/indicadores/', views.IndicadoresView.as_view(), name='dashboard-indicadores'),
    path(P + '<int:pk>/indicadores/<int:indicador>/', views.IndicadorView.as_view(), name='dashboard-indicador'),
    path(P + '<int:pk>/actualizar/', views.ActualizarView.as_view(), name='dashboard-actualizar'),
]
