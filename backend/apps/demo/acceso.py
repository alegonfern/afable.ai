"""El modo demo (31-12-2026): entrar a una empresa ficticia con un clic, sin cuenta ni preguntas.

Cada visita recibe SU copia de la empresa, para que nadie vea lo que otro escribió, y se borra al
día siguiente. Como entra cualquiera, desde la demo no sale nada: no manda correos ni invitaciones,
no conecta servicios, no paga y no sube archivos. Solo puede escribir en lo que está en PERMITIDO.
"""
import re
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS
from rest_framework_simplejwt.authentication import JWTAuthentication

DOMINIO = '@demo.afable.test'
DURACION = timedelta(hours=24)
MAX_ACTIVAS = 200           # copias a la vez, entre todas las visitas
MAX_LLAMADAS_IA = 120       # por copia: unas 40 preguntas en el chat

PERMITIDO = re.compile(r'^/api/v1/(workspaces/[^/]+/(finanzas|comercial|dashboards)/'
                       r'|agents/(direct-chat|conversations)/|notificaciones/)')
CORREO = re.compile(r'/pedidos/\d+/correo/$')
USA_IA = re.compile(r'/agents/direct-chat/|/sugerir/$')


class DemoLlena(Exception):
    pass


def es_demo(usuario):
    return (getattr(usuario, 'email', '') or '').endswith(DOMINIO)


def usuarios_demo():
    return get_user_model().objects.filter(email__endswith=DOMINIO)


def crear():
    """Una persona nueva con su copia de la empresa. Antes borra las copias vencidas."""
    from . import empresa
    limpiar()
    if usuarios_demo().count() >= MAX_ACTIVAS:
        raise DemoLlena
    clave = secrets.token_hex(6)
    with transaction.atomic():
        correo = f'{clave}{DOMINIO}'
        # Sin contraseña: solo se entra con el token que entrega el botón.
        usuario = get_user_model().objects.create_user(username=correo, email=correo, first_name='Modo', last_name='Demo')
        empresa.crear(usuario, f'demo-{clave}')
    return usuario


def limpiar(maximo=5):
    """Borra las copias vencidas, de a pocas para no hacer esperar a quien está entrando."""
    from apps.comercial.models import MovimientoStock, Pedido
    for usuario in usuarios_demo().filter(date_joined__lt=timezone.now() - DURACION).order_by('date_joined')[:maximo]:
        with transaction.atomic():
            # En este orden: stock y pedidos protegen a los productos y contactos.
            MovimientoStock.objects.filter(organization__owner=usuario).delete()
            Pedido.objects.filter(organization__owner=usuario).delete()
            usuario.owned_organizations.all().delete()
            usuario.delete()


class Autenticacion(JWTAuthentication):
    """El JWT de siempre. A la demo, además, solo la deja escribir en lo permitido."""

    def authenticate(self, request):
        r = super().authenticate(request)
        if r and request.method not in SAFE_METHODS and es_demo(r[0]):
            self._revisar(r[0], request.path)
        return r

    @staticmethod
    def _revisar(usuario, ruta):
        if CORREO.search(ruta):
            raise PermissionDenied('En el modo demo no se envían correos.')
        if not PERMITIDO.match(ruta):
            raise PermissionDenied('Esto no está disponible en el modo demo. Cree su cuenta para usarlo.')
        if USA_IA.search(ruta):
            from apps.payments.models import ConsumoTokens
            if ConsumoTokens.objects.filter(organization__owner=usuario).count() >= MAX_LLAMADAS_IA:
                raise PermissionDenied('Llegó al límite de preguntas del modo demo. Cree su cuenta para seguir.')
