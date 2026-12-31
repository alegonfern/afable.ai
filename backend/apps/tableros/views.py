"""API de Dashboards: `/api/v1/workspaces/<slug>/dashboards/...` (el slug es el de la Empresa).

Ver es de cualquier miembro; crear, ordenar y borrar es de editor para arriba.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.workspaces.permissions import IsEditor, IsMember

from . import servicio
from .catalogo import CATALOGO, publico
from .models import Dashboard


class _Base(APIView):
    def get_permissions(self):
        if self.request.method in ('GET', 'HEAD', 'OPTIONS'):
            return [IsAuthenticated(), IsMember()]
        return [IsAuthenticated(), IsEditor()]

    def dashboard(self, request, pk):
        return Dashboard.objects.filter(organization=request.empresa, pk=pk).first()


def _indicador(i):
    d = CATALOGO.get(i.clave, {})
    proximo = i.calculado_en + servicio.CADA if i.calculado_en else None
    return {
        'id': i.id, 'clave': i.clave, 'nombre': d.get('nombre', i.clave), 'grupo': d.get('grupo', ''),
        'visual': d.get('visual', 'cifras'), 'x': i.x, 'y': i.y, 'w': i.w, 'h': i.h,
        'datos': i.datos, 'error': i.error,
        'calculado_en': i.calculado_en.isoformat() if i.calculado_en else None,
        'proximo': proximo.isoformat() if proximo else None,
    }


def _resumen(d):
    return {'id': d.id, 'nombre': d.nombre, 'origen': d.origen,
            'indicadores': d.indicadores.count(),
            'creado_en': d.creado_en.isoformat(), 'actualizado_en': d.actualizado_en.isoformat()}


def _detalle(d):
    indicadores = list(d.indicadores.all())
    fechas = [i.calculado_en for i in indicadores if i.calculado_en]
    return {**_resumen(d), 'indicadores': [_indicador(i) for i in indicadores],
            'calculado_en': min(fechas).isoformat() if fechas else None}


def _error(mensaje, codigo=status.HTTP_400_BAD_REQUEST):
    return Response({'error': mensaje}, status=codigo)


NO_EXISTE = 'Ese dashboard no existe.'


class CatalogoView(_Base):
    def get(self, request, slug):
        return Response(publico())


class DashboardsView(_Base):
    def get(self, request, slug):
        return Response([_resumen(d) for d in Dashboard.objects.filter(organization=request.empresa)])

    def post(self, request, slug):
        try:
            d = servicio.crear(request.empresa, request.data.get('nombre'), request.data.get('indicadores') or [],
                               request.user, origen='pantalla')
        except servicio.ErrorDashboard as e:
            return _error(str(e))
        return Response(_detalle(d), status=status.HTTP_201_CREATED)


class DashboardView(_Base):
    def get(self, request, slug, pk):
        d = self.dashboard(request, pk)
        if not d:
            return _error(NO_EXISTE, status.HTTP_404_NOT_FOUND)
        # Si el servicio de automatizaciones no alcanzó a pasar, lo que lleva más de una hora se
        # recalcula al abrirlo.
        servicio.refrescar(d, solo_vencidos=True)
        return Response(_detalle(d))

    def patch(self, request, slug, pk):
        d = self.dashboard(request, pk)
        if not d:
            return _error(NO_EXISTE, status.HTTP_404_NOT_FOUND)
        if 'nombre' in request.data:
            nombre = (request.data.get('nombre') or '').strip()[:120]
            if not nombre:
                return _error('El nombre no puede quedar vacío.')
            d.nombre = nombre
            d.save(update_fields=['nombre', 'actualizado_en'])
        if 'posiciones' in request.data:
            servicio.acomodar(d, request.data.get('posiciones'))
        return Response(_detalle(d))

    def delete(self, request, slug, pk):
        d = self.dashboard(request, pk)
        if not d:
            return _error(NO_EXISTE, status.HTTP_404_NOT_FOUND)
        d.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class IndicadoresView(_Base):
    def post(self, request, slug, pk):
        d = self.dashboard(request, pk)
        if not d:
            return _error(NO_EXISTE, status.HTTP_404_NOT_FOUND)
        try:
            servicio.agregar(d, request.data.get('indicadores') or [])
        except servicio.ErrorDashboard as e:
            return _error(str(e))
        return Response(_detalle(d))


class IndicadorView(_Base):
    def delete(self, request, slug, pk, indicador):
        d = self.dashboard(request, pk)
        if not d:
            return _error(NO_EXISTE, status.HTTP_404_NOT_FOUND)
        d.indicadores.filter(pk=indicador).delete()
        return Response(_detalle(d))


class ActualizarView(_Base):
    """"Actualizar ahora": recalcula todo el dashboard sin esperar la hora."""

    def post(self, request, slug, pk):
        d = self.dashboard(request, pk)
        if not d:
            return _error(NO_EXISTE, status.HTTP_404_NOT_FOUND)
        servicio.refrescar(d, solo_vencidos=False)
        return Response(_detalle(d))
