from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.comercial.models import VENTA, Pedido
from apps.finanzas import automatizaciones, tesoreria
from apps.finanzas.models import AutomatizacionModulo, MovimientoBancario
from apps.organizations.models import Organization
from apps.payments.models import ConsumoTokens

from . import acceso


class DemoTests(TestCase):
    def setUp(self):
        cache.clear()

    def _entrar(self):
        c = APIClient()
        r = c.post('/api/v1/auth/demo/')
        self.assertEqual(r.status_code, 201, r.content)
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {r.data["access"]}')
        org = Organization.objects.filter(owner__email__endswith=acceso.DOMINIO).order_by('-id').first()
        return c, org, f'/api/v1/workspaces/{org.slug}'

    def test_entra_sin_preguntas_a_una_empresa_con_datos(self):
        c, org, base = self._entrar()
        self.assertEqual(org.name, 'Afable')
        self.assertEqual(len(c.get(f'{base}/comercial/pedidos/?tipo=venta&vista=ordenes').data), 26)
        self.assertGreater(c.get(f'{base}/finanzas/caja/').data['disponible'], 0)
        self.assertGreater(tesoreria.cuentas(org, 'cobrar')['vencido'], 0)
        estados = set(MovimientoBancario.objects.filter(organization=org).values_list('estado', flat=True))
        self.assertEqual(estados, {'conciliado', 'identificado', 'pendiente'})

    def test_cada_visita_tiene_su_copia_y_no_ve_las_otras(self):
        a, _, base_a = self._entrar()
        b, _, base_b = self._entrar()
        self.assertNotEqual(base_a, base_b)
        self.assertIn(b.get(f'{base_a}/finanzas/caja/').status_code, (403, 404))

    def test_puede_trabajar_pero_nada_sale_de_la_demo(self):
        c, org, base = self._entrar()
        borrador = Pedido.objects.filter(organization=org, tipo=VENTA, estado='borrador').first()
        self.assertEqual(c.post(f'{base}/comercial/pedidos/{borrador.id}/accion/', {'accion': 'confirmar'}, format='json').status_code, 200)
        r = c.post(f'{base}/comercial/pedidos/{borrador.id}/correo/', {'para': 'alguien@ejemplo.cl'}, format='json')
        self.assertEqual(r.status_code, 403)
        for ruta in (f'{base}/invitations/', '/api/v1/organizations/', '/api/v1/soporte/', '/api/v1/archivos/',
                     '/api/v1/agents/chat-attachment/', '/api/v1/agents/automations/', f'{base}/conectores/'):
            self.assertEqual(c.post(ruta, {}, format='json').status_code, 403, ruta)
        for ruta in ('/api/v1/user/me/', '/api/v1/user/change-password/'):
            self.assertEqual(c.patch(ruta, {'email': 'otro@ejemplo.cl'}, format='json').status_code, 403, ruta)
        # Tampoco por la puerta del chat ni por las automatizaciones.
        from apps.comercial import correo
        from apps.comercial.operaciones import ErrorComercial
        with self.assertRaises(ErrorComercial):
            correo.enviar(borrador, 'alguien@ejemplo.cl')
        AutomatizacionModulo.objects.filter(organization=org).update(proxima_ejecucion=timezone.now() - timedelta(hours=1))
        self.assertEqual(automatizaciones.correr_pendientes(), 0)
        self.assertEqual(mail.outbox, [])

    def test_el_chat_tiene_un_limite(self):
        c, org, _ = self._entrar()
        ConsumoTokens.objects.bulk_create([ConsumoTokens(organization=org, proveedor='x', modelo='x')
                                           for _ in range(acceso.MAX_LLAMADAS_IA)])
        r = c.post('/api/v1/agents/direct-chat/stream/', {'message': 'hola'}, format='json')
        self.assertEqual(r.status_code, 403)

    def test_las_vencidas_se_borran_y_las_demas_no(self):
        _, vieja, _ = self._entrar()
        _, vigente, _ = self._entrar()
        real = get_user_model().objects.create_user(username='r', email='real@ejemplo.cl')
        ajena = Organization.objects.create(owner=real, name='Real')
        hace_dias = timezone.now() - timedelta(days=9)
        get_user_model().objects.filter(id__in=[vieja.owner_id, real.id]).update(date_joined=hace_dias)
        acceso.limpiar()
        self.assertEqual(set(Organization.objects.values_list('id', flat=True)), {vigente.id, ajena.id})
        self.assertFalse(get_user_model().objects.filter(pk=vieja.owner_id).exists())

    def test_con_el_cupo_lleno_avisa(self):
        with mock.patch.object(acceso, 'MAX_ACTIVAS', 0):
            self.assertEqual(APIClient().post('/api/v1/auth/demo/').status_code, 503)

    def test_a_las_cuentas_normales_no_les_cambia_nada(self):
        from rest_framework_simplejwt.tokens import RefreshToken
        u = get_user_model().objects.create_user(username='n', email='normal@ejemplo.cl')
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(u).access_token}')
        self.assertNotEqual(c.patch('/api/v1/user/me/', {'first_name': 'Ana'}, format='json').status_code, 403)
