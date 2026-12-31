"""El diseño de los documentos: los colores salen del logo, se guardan por empresa y llegan a todos los PDF."""
import io
import tempfile

from django.core.files.base import ContentFile
from django.test import override_settings
from PIL import Image
from pypdf import PdfReader

from apps.comercial.tests import _Base
from apps.comercial.tests_facturar import configurar_emisor
from apps.dte import pdf as pdf_dte

from . import muestras
from .estilo import Estilo, colores_del_logo, contraste
from .models import EstiloDocumentos


def _texto(contenido):
    return ' '.join(' '.join(p.extract_text() for p in PdfReader(io.BytesIO(contenido)).pages).split())


def _dibujo(contenido):
    """Las instrucciones de dibujo del PDF, donde se ven los colores."""
    return b''.join(p.get_contents().get_data() for p in PdfReader(io.BytesIO(contenido)).pages).decode('latin-1')


class EstiloTests(_Base):
    def setUp(self):
        super().setUp()
        self.url = f'/api/v1/workspaces/{self.org.slug}/documentos'
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        ajustes = override_settings(MEDIA_ROOT=carpeta.name)
        ajustes.enable()
        self.addCleanup(ajustes.disable)

    def _logo(self, *franjas):
        im = Image.new('RGBA', (120, 60), (255, 255, 255, 0))
        for i, color in enumerate(franjas):
            im.paste(color, (0, i * 20, 120 - i * 40, i * 20 + 20))
        png = io.BytesIO()
        im.save(png, 'PNG')
        self.org.logo.save('logo.png', ContentFile(png.getvalue()), save=True)

    def test_los_colores_salen_del_logo(self):
        self.assertEqual(colores_del_logo(self.org), [])
        self._logo((0, 90, 160), (240, 120, 20))
        self.assertEqual(colores_del_logo(self.org), ['#005aa0', '#f07814'])
        self._logo((20, 20, 20))
        self.assertEqual(colores_del_logo(self.org), [])        # un logo negro deja los documentos en negro

    def test_solo_el_administrador_lo_cambia(self):
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.client.get(f'{self.url}/estilo/').status_code, 200)
        self.assertEqual(self.client.patch(f'{self.url}/estilo/', {'pie': 'x'}, format='json').status_code, 403)
        self.client.force_authenticate(self.admin)
        r = self.client.patch(f'{self.url}/estilo/', {'plantilla': 'destacada', 'color_principal': '#0a7d4f'}, format='json')
        self.assertEqual(r.data['estilo']['plantilla'], 'destacada')
        self.assertEqual(self.client.patch(f'{self.url}/estilo/', {'color_principal': 'verde'}, format='json').status_code, 400)

    def test_el_diseno_llega_a_la_cotizacion_real(self):
        self.client.force_authenticate(self.editor)
        p = self._cotizacion()
        EstiloDocumentos.objects.create(organization=self.org, plantilla='destacada', color_principal='#0a7d4f',
                                        encabezado='Desde 1998', pie='Banco Ejemplo, cuenta 123')
        contenido = self.client.get(f'{self.base}/pedidos/{p["id"]}/pdf/').content
        self.assertIn('Desde 1998', _texto(contenido))
        self.assertIn('Banco Ejemplo, cuenta 123', _texto(contenido))
        self.assertIn('.039216 .490196 .309804 rg', _dibujo(contenido))
        self.assertNotIn('EJEMPLO', _texto(contenido))

    def test_un_ejemplo_de_cada_documento_en_cada_diseno(self):
        configurar_emisor(self.org)
        for plantilla, _ in EstiloDocumentos.PLANTILLAS:
            for papel in ('carta', 'a4'):
                e = Estilo(EstiloDocumentos(plantilla=plantilla, papel=papel, color_principal='#0a7d4f', pie='Pie ' * 60),
                           self.org, marca='EJEMPLO')
                for tipo, nombre in muestras.TIPOS:
                    with self.subTest(plantilla=plantilla, papel=papel, tipo=tipo):
                        contenido = muestras.generar(self.org, tipo, e)
                        self.assertEqual(len(PdfReader(io.BytesIO(contenido)).pages), 1)
                        self.assertIn('EJEMPLO', _texto(contenido))

    def test_el_recuadro_del_sii_sigue_rojo(self):
        e = Estilo(EstiloDocumentos(color_principal='#0a7d4f'), self.org)
        self.assertIn('.784314 .062745 .180392 RG', _dibujo(pdf_dte.generar(muestras._emitido(self.org, 'factura'), estilo=e)))

    def test_un_color_claro_se_lee_igual(self):
        e = Estilo(EstiloDocumentos(color_principal='#ffe600'), self.org)
        from reportlab.lib import colors
        self.assertGreaterEqual(contraste(e.acento, colors.white), 4.5)
        self.assertGreaterEqual(contraste(e.sobre, e.principal), 4.5)

    def test_la_vista_previa_prueba_cambios_sin_guardarlos(self):
        self.client.force_authenticate(self.editor)
        r = self.client.get(f'{self.url}/ejemplo/', {'tipo': 'factura', 'plantilla': 'franjas', 'color_principal': '#0a7d4f'})
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'image/png'))
        self.assertFalse(EstiloDocumentos.objects.exists())
        r = self.client.get(f'{self.url}/ejemplo/', {'tipo': 'cotizacion', 'formato': 'pdf'})
        self.assertTrue(r.content.startswith(b'%PDF'))
        self.assertEqual(self.client.get(f'{self.url}/ejemplo/', {'tipo': 'otro'}).status_code, 400)
