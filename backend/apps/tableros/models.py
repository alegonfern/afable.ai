"""Dashboards de la empresa (19-11-2026).

Un Dashboard es una hoja con indicadores del catálogo (`catalogo.py`), creada desde el chat o desde su
pantalla. Cada Indicador guarda su posición en la cuadrícula y la última foto de sus datos: se calculan
de nuevo cada hora (`servicio.refrescar_vencidos`, en run_automations) y no en cada visita, para que
abrir un dashboard con veinte indicadores no recalcule la empresa entera.
"""

from django.conf import settings
from django.db import models


class Dashboard(models.Model):
    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE,
                                     related_name='dashboards')
    nombre = models.CharField(max_length=120)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='+')
    # 'chat' o 'pantalla': de dónde salió, para saber cuánto se usa crearlos conversando.
    origen = models.CharField(max_length=10, default='pantalla')
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tableros_dashboard'
        ordering = ['-actualizado_en']

    def __str__(self):
        return self.nombre


class Indicador(models.Model):
    dashboard = models.ForeignKey(Dashboard, on_delete=models.CASCADE, related_name='indicadores')
    clave = models.CharField(max_length=60)
    # Posición en la cuadrícula de 12 columnas.
    x = models.PositiveSmallIntegerField(default=0)
    y = models.PositiveSmallIntegerField(default=0)
    w = models.PositiveSmallIntegerField(default=6)
    h = models.PositiveSmallIntegerField(default=3)
    datos = models.JSONField(null=True, blank=True)
    calculado_en = models.DateTimeField(null=True, blank=True)
    error = models.CharField(max_length=300, blank=True)

    class Meta:
        db_table = 'tableros_indicador'
        ordering = ['y', 'x', 'id']

    def __str__(self):
        return f'{self.dashboard} · {self.clave}'
