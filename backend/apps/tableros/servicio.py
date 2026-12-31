"""Crear dashboards, ordenar sus indicadores y mantener sus datos al día (cada una hora)."""

import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .catalogo import CATALOGO
from .models import Dashboard, Indicador

log = logging.getLogger(__name__)

CADA = timedelta(hours=1)
COLUMNAS = 12
MAX_INDICADORES = 24


class ErrorDashboard(Exception):
    pass


def claves_validas(claves):
    """Las claves del catálogo, sin repetir y en el orden pedido; avisa las que no existen."""
    vistas, buenas, malas = set(), [], []
    for c in claves or []:
        c = str(c).strip()
        if c in CATALOGO and c not in vistas:
            vistas.add(c)
            buenas.append(c)
        elif c not in CATALOGO:
            malas.append(c)
    return buenas, malas


def _siguiente_lugar(ocupados, w, h):
    """La primera posición libre, de arriba abajo y de izquierda a derecha."""
    y = 0
    while True:
        for x in range(0, COLUMNAS - w + 1):
            if not any(x < o.x + o.w and o.x < x + w and y < o.y + o.h and o.y < y + h for o in ocupados):
                return x, y
        y += 1


def calcular(indicador):
    """Recalcula un indicador. Un error queda anotado en el indicador; no tumba el dashboard."""
    definicion = CATALOGO.get(indicador.clave)
    try:
        if not definicion:
            raise ErrorDashboard('Este indicador ya no existe.')
        indicador.datos = definicion['calcular'](indicador.dashboard.organization)
        indicador.error = ''
    except ErrorDashboard as e:
        indicador.datos = None
        indicador.error = str(e)
    except Exception:  # noqa: BLE001 — un indicador roto se muestra como tal, sin tumbar el dashboard
        log.exception('Indicador %s del dashboard %s', indicador.clave, indicador.dashboard_id)
        indicador.datos = None
        indicador.error = 'No se pudo calcular.'
    indicador.calculado_en = timezone.now()
    indicador.save(update_fields=['datos', 'error', 'calculado_en'])
    return indicador


@transaction.atomic
def agregar(dashboard, claves):
    buenas, malas = claves_validas(claves)
    if malas:
        raise ErrorDashboard(f'No existen en el catálogo: {", ".join(malas)}.')
    ocupados = list(dashboard.indicadores.all())
    ya = {i.clave for i in ocupados}
    nuevas = [c for c in buenas if c not in ya]
    if len(ocupados) + len(nuevas) > MAX_INDICADORES:
        raise ErrorDashboard(f'Un dashboard tiene como máximo {MAX_INDICADORES} indicadores.')
    creados = []
    for clave in nuevas:
        d = CATALOGO[clave]
        x, y = _siguiente_lugar(ocupados, d['w'], d['h'])
        ind = Indicador.objects.create(dashboard=dashboard, clave=clave, x=x, y=y, w=d['w'], h=d['h'])
        ocupados.append(ind)
        creados.append(ind)
    for ind in creados:
        calcular(ind)
    if creados:
        dashboard.save(update_fields=['actualizado_en'])
    return creados


def crear(org, nombre, claves, usuario=None, origen='pantalla'):
    nombre = (nombre or '').strip()[:120]
    if not nombre:
        raise ErrorDashboard('Falta el nombre del dashboard.')
    buenas, malas = claves_validas(claves)
    if malas:
        raise ErrorDashboard(f'No existen en el catálogo: {", ".join(malas)}.')
    if not buenas:
        raise ErrorDashboard('Elija al menos un indicador.')
    with transaction.atomic():
        dashboard = Dashboard.objects.create(organization=org, nombre=nombre, creado_por=usuario, origen=origen)
        agregar(dashboard, buenas)
    return dashboard


def quitar(dashboard, claves):
    borrados, _ = dashboard.indicadores.filter(clave__in=list(claves or [])).delete()
    if borrados:
        dashboard.save(update_fields=['actualizado_en'])
    return borrados


def acomodar(dashboard, posiciones):
    """Guarda lo que la persona movió o agrandó en la pantalla: [{id, x, y, w, h}]."""
    por_id = {i.id: i for i in dashboard.indicadores.all()}
    cambiados = []
    for p in posiciones or []:
        ind = por_id.get(p.get('id'))
        if not ind:
            continue
        for campo in ('x', 'y', 'w', 'h'):
            try:
                valor = max(0, int(p.get(campo, getattr(ind, campo))))
            except (TypeError, ValueError):
                continue
            setattr(ind, campo, valor)
        ind.w = min(max(ind.w, 2), COLUMNAS)
        ind.h = max(ind.h, 2)
        cambiados.append(ind)
    Indicador.objects.bulk_update(cambiados, ['x', 'y', 'w', 'h'])
    return len(cambiados)


def vencido(indicador, ahora=None):
    ahora = ahora or timezone.now()
    return indicador.calculado_en is None or ahora - indicador.calculado_en >= CADA


def refrescar(dashboard, solo_vencidos=True):
    ahora = timezone.now()
    n = 0
    for ind in dashboard.indicadores.select_related('dashboard__organization'):
        if not solo_vencidos or vencido(ind, ahora):
            calcular(ind)
            n += 1
    return n


def refrescar_vencidos():
    """Para run_automations: recalcula lo que lleva una hora o más sin calcularse."""
    limite = timezone.now() - CADA
    n = 0
    for ind in (Indicador.objects.filter(calculado_en__lt=limite) | Indicador.objects.filter(calculado_en__isnull=True)) \
            .select_related('dashboard__organization'):
        calcular(ind)
        n += 1
    return n
