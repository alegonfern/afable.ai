"""Dashboards: el catálogo calcula con datos reales, la API respeta roles y el chat crea con confirmación."""

from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.finanzas.importador import importar
from apps.organizations.models import Organization
from apps.workspaces.models import ROLE_ADMIN, ROLE_MEMBER

from . import herramienta, servicio
from .catalogo import CATALOGO, publico
from .models import Dashboard, Indicador

User = get_user_model()
EJEMPLOS = Path(__file__).resolve().parents[2] / 'pruebas' / 'finanzas'


def usuario(email):
    return User.objects.create_user(username=email, email=email, password='afable123')


class _ConEmpresa(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = usuario('admin@afable.test')
        self.miembro = usuario('miembro@afable.test')
        self.org = Organization.objects.create(owner=self.admin, name='Empresa de Ejemplo')
        self.org.agregar_miembro(self.admin, ROLE_ADMIN)
        self.org.agregar_miembro(self.miembro, ROLE_MEMBER)
        self.base = f'/api/v1/workspaces/{self.org.slug}/dashboards/'

    def _cargar_sii(self):
        for f in ('rcv_compras_ejemplo.csv', 'rcv_ventas_ejemplo.csv', 'honorarios_recibidos_ejemplo.csv'):
            importar(self.org, (EJEMPLOS / f).read_bytes(), f)


class CatalogoTests(_ConEmpresa):
    def test_todos_los_indicadores_calculan_sin_datos(self):
        """Una empresa recién creada no rompe ningún indicador: o calcula, o dice qué falta."""
        for clave, d in CATALOGO.items():
            with self.subTest(clave=clave):
                r = d['calcular'](self.org)
                self.assertIsInstance(r, dict)
                self.assertTrue({'vacio', 'cifras', 'puntos', 'filas'} & set(r), clave)

    def test_todos_los_indicadores_calculan_con_datos(self):
        self._cargar_sii()
        for clave, d in CATALOGO.items():
            with self.subTest(clave=clave):
                r = d['calcular'](self.org)
                self.assertTrue({'vacio', 'cifras', 'puntos', 'filas'} & set(r), clave)

    def test_con_ventas_cargadas_las_ventas_del_mes_tienen_monto(self):
        self._cargar_sii()
        r = CATALOGO['ventas_del_mes']['calcular'](self.org)
        self.assertNotIn('vacio', r)
        self.assertGreater(r['cifras'][0]['valor'], 0)
        r = CATALOGO['ingresos_vs_gastos']['calcular'](self.org)
        self.assertEqual(len(r['puntos']), 12)
        self.assertEqual(r['series'], ['Ingresos', 'Gastos'])

    def test_el_catalogo_publico_no_lleva_funciones(self):
        for grupo in publico():
            for ind in grupo['indicadores']:
                self.assertNotIn('calcular', ind)


class ServicioTests(_ConEmpresa):
    def test_crear_calcula_y_reparte_sin_encimar(self):
        self._cargar_sii()
        d = servicio.crear(self.org, 'Caja', ['caja', 'por_cobrar', 'ventas_por_mes', 'clientes_principales'])
        inds = list(d.indicadores.all())
        self.assertEqual(len(inds), 4)
        self.assertTrue(all(i.calculado_en for i in inds))
        for a in inds:
            for b in inds:
                if a.id < b.id:
                    encima = a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h
                    self.assertFalse(encima, (a.clave, b.clave))

    def test_clave_inexistente_no_crea_nada(self):
        with self.assertRaises(servicio.ErrorDashboard):
            servicio.crear(self.org, 'Malo', ['caja', 'no_existe'])
        self.assertFalse(Dashboard.objects.exists())

    def test_agregar_no_repite(self):
        d = servicio.crear(self.org, 'Caja', ['caja'])
        servicio.agregar(d, ['caja', 'por_pagar'])
        self.assertEqual(sorted(d.indicadores.values_list('clave', flat=True)), ['caja', 'por_pagar'])

    def test_se_recalcula_lo_que_lleva_una_hora(self):
        d = servicio.crear(self.org, 'Caja', ['caja', 'por_pagar'])
        viejo = timezone.now() - timedelta(hours=2)
        d.indicadores.filter(clave='caja').update(calculado_en=viejo)
        self.assertEqual(servicio.refrescar_vencidos(), 1)
        self.assertGreater(Indicador.objects.get(dashboard=d, clave='caja').calculado_en, viejo)
        self.assertEqual(servicio.refrescar_vencidos(), 0)

    def test_un_indicador_que_falla_queda_anotado(self):
        d = servicio.crear(self.org, 'Caja', ['caja'])
        ind = d.indicadores.get()
        ind.clave = 'ya_no_existe'
        ind.save()
        servicio.calcular(ind)
        ind.refresh_from_db()
        self.assertTrue(ind.error)
        self.assertIsNone(ind.datos)


class APITests(_ConEmpresa):
    def test_crear_ver_acomodar_y_borrar(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(self.base, {'nombre': 'Cobranza', 'indicadores': ['por_cobrar', 'deudores_principales']},
                             format='json')
        self.assertEqual(r.status_code, 201, r.data)
        pk = r.data['id']
        r = self.client.get(f'{self.base}{pk}/')
        self.assertEqual(len(r.data['indicadores']), 2)
        self.assertIsNotNone(r.data['indicadores'][0]['proximo'])
        ind = r.data['indicadores'][0]['id']
        r = self.client.patch(f'{self.base}{pk}/', {'posiciones': [{'id': ind, 'x': 6, 'y': 0, 'w': 6, 'h': 5}]},
                              format='json')
        movido = next(i for i in r.data['indicadores'] if i['id'] == ind)
        self.assertEqual((movido['x'], movido['h']), (6, 5))
        self.assertEqual(self.client.post(f'{self.base}{pk}/actualizar/').status_code, 200)
        self.assertEqual(self.client.delete(f'{self.base}{pk}/').status_code, 204)

    def test_un_miembro_ve_pero_no_crea(self):
        d = servicio.crear(self.org, 'Caja', ['caja'])
        self.client.force_authenticate(self.miembro)
        self.assertEqual(self.client.get(f'{self.base}{d.id}/').status_code, 200)
        r = self.client.post(self.base, {'nombre': 'X', 'indicadores': ['caja']}, format='json')
        self.assertEqual(r.status_code, 403)

    def test_otra_empresa_no_ve_el_dashboard(self):
        d = servicio.crear(self.org, 'Caja', ['caja'])
        ajeno = usuario('ajeno@afable.test')
        otra = Organization.objects.create(owner=ajeno, name='Otra')
        otra.agregar_miembro(ajeno, ROLE_ADMIN)
        self.client.force_authenticate(ajeno)
        r = self.client.get(f'/api/v1/workspaces/{otra.slug}/dashboards/{d.id}/')
        self.assertEqual(r.status_code, 404)

    def test_catalogo(self):
        self.client.force_authenticate(self.miembro)
        r = self.client.get(f'{self.base}catalogo/')
        self.assertEqual(sum(len(g['indicadores']) for g in r.data), len(CATALOGO))


class HerramientaChatTests(_ConEmpresa):
    def test_crear_pide_confirmacion_y_despues_crea(self):
        args = {'accion': 'crear', 'nombre': 'Cobranza', 'indicadores': ['por_cobrar', 'caja']}
        r = herramienta.ejecutar(self.org, args, self.admin)
        self.assertTrue(r['requiere_confirmacion'])
        self.assertFalse(Dashboard.objects.exists())
        r = herramienta.ejecutar(self.org, {**args, 'confirmado': True}, self.admin)
        self.assertTrue(r['creado'])
        d = Dashboard.objects.get()
        self.assertEqual(d.origen, 'chat')
        self.assertEqual(r['enlace'], f'/app/dashboards/{d.id}')

    def test_la_tarjeta_de_la_propuesta_trae_el_boton_crear(self):
        from services import tarjetas_chat
        args = {'accion': 'crear', 'nombre': 'Cobranza', 'indicadores': ['por_cobrar']}
        t = tarjetas_chat.de('dashboards', args, herramienta.ejecutar(self.org, args, self.admin), self.org)
        self.assertEqual((t['tipo'], t['boton']), ('confirmar', 'Crear dashboard'))
        self.assertEqual(t['items'], ['Por cobrar'])

    def test_agregar_a_un_dashboard_por_su_nombre(self):
        servicio.crear(self.org, 'Cobranza', ['por_cobrar'])
        r = herramienta.ejecutar(self.org, {'accion': 'agregar', 'dashboard': 'cobranza',
                                            'indicadores': ['caja'], 'confirmado': True}, self.admin)
        self.assertEqual(r['agregados'], ['Caja'])

    def test_clave_inventada_es_error(self):
        r = herramienta.ejecutar(self.org, {'accion': 'crear', 'nombre': 'X', 'indicadores': ['ebitda']}, self.admin)
        self.assertIn('error', r)

    def test_la_herramienta_se_ofrece_en_el_chat(self):
        from services.agent_tools import _tools_spec
        self.assertIn('dashboards', [t['name'] for t in _tools_spec(self.org)])
