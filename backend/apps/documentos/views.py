"""`/api/v1/workspaces/<slug>/documentos/...`: el diseño de los documentos y su vista previa.

Lo ve cualquier miembro; lo cambia el administrador, como el resto de los datos de la empresa.
"""
import threading
from io import BytesIO

from django.http import HttpResponse
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.workspaces.permissions import IsAdmin, IsMember

from . import muestras
from .estilo import Estilo, colores_del_logo
from .models import EstiloDocumentos

_pdfium = threading.Lock()      # pdfium no admite dos hilos a la vez


class EstiloSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstiloDocumentos
        fields = ['plantilla', 'color_principal', 'color_secundario', 'letra', 'papel', 'encabezado', 'pie']


def _actual(org):
    return EstiloDocumentos.objects.filter(organization=org).first() or EstiloDocumentos(organization=org)


def _opciones(lista):
    return [{'valor': v, 'nombre': n} for v, n in lista]


class EstiloView(APIView):
    def get_permissions(self):
        return [IsAuthenticated(), IsMember() if self.request.method in ('GET', 'HEAD', 'OPTIONS') else IsAdmin()]

    def _respuesta(self, org):
        return Response({
            'estilo': EstiloSerializer(_actual(org)).data,
            'colores_logo': colores_del_logo(org),
            'plantillas': _opciones(EstiloDocumentos.PLANTILLAS), 'letras': _opciones(EstiloDocumentos.LETRAS),
            'papeles': _opciones(EstiloDocumentos.PAPELES), 'tipos': _opciones(muestras.TIPOS),
        })

    def get(self, request, slug):
        return self._respuesta(request.empresa)

    def patch(self, request, slug):
        s = EstiloSerializer(_actual(request.empresa), data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return self._respuesta(request.empresa)


class MuestraView(APIView):
    """GET ?tipo=cotizacion&formato=png|pdf y, si se están probando cambios, los campos del estilo sin
    guardar. Es GET para que sirva también a quien solo mira."""

    def get_permissions(self):
        return [IsAuthenticated(), IsMember()]

    def get(self, request, slug):
        tipo = request.query_params.get('tipo', 'cotizacion')
        if tipo not in dict(muestras.TIPOS):
            return Response({'detail': 'No existe ese documento.'}, status=400)
        cfg = _actual(request.empresa)
        s = EstiloSerializer(cfg, data=request.query_params.dict(), partial=True)
        s.is_valid(raise_exception=True)
        for campo, valor in s.validated_data.items():
            setattr(cfg, campo, valor)
        contenido = muestras.generar(request.empresa, tipo, Estilo(cfg, request.empresa, marca='EJEMPLO'))
        if request.query_params.get('formato') != 'pdf':
            return HttpResponse(primera_pagina(contenido), content_type='image/png')
        r = HttpResponse(contenido, content_type='application/pdf')
        r['Content-Disposition'] = f'inline; filename="ejemplo-{tipo}.pdf"'
        return r


def primera_pagina(contenido, escala=2):
    """La primera página de un PDF como imagen: se ve igual en el computador y en el teléfono."""
    import pypdfium2
    with _pdfium:
        pdf = pypdfium2.PdfDocument(contenido)
        try:
            imagen = pdf[0].render(scale=escala).to_pil()
        finally:
            pdf.close()
    salida = BytesIO()
    imagen.save(salida, 'PNG')
    return salida.getvalue()
