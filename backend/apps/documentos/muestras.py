"""Un ejemplo de cada documento, con los datos de la empresa y un cliente inventado: la vista previa
de Configuración › Documentos. No toca la base, no usa folios y lleva la marca EJEMPLO cruzada."""
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

from lxml import etree

from apps.comercial import pdf as pdf_pedido
from apps.comercial.models import CLP, COMPRA, VENTA, ConfiguracionComercial, LineaPedido, Pedido
from apps.dte import pdf as pdf_dte
from apps.dte.nucleo import ErrorDTE, documento as d
from apps.dte.nucleo import rut as ruts
from apps.dte.nucleo.caf import Caf
from apps.dte.sii import CERTIFICACION
from apps.finanzas.models import Contacto
from services.exportar_pdf import desde_texto

TIPOS = [('cotizacion', 'Cotización'), ('orden_venta', 'Orden de venta'),
         ('solicitud_cotizacion', 'Solicitud de cotización'), ('orden_compra', 'Orden de compra'),
         ('factura', 'Factura electrónica'), ('factura_cedible', 'Factura electrónica, copia cedible'),
         ('factura_exenta', 'Factura exenta electrónica'), ('guia', 'Guía de despacho electrónica'),
         ('nota_credito', 'Nota de crédito electrónica'), ('nota_debito', 'Nota de débito electrónica'),
         ('documento', 'Documento de Archivos')]

LINEAS = [('Asesoría mensual', '1', 'mes', 450000, 0), ('Instalación en terreno', '2', 'un', 85000, 0),
          ('Material de reposición', '12', 'un', 12500, 10)]
TEXTO = """Este es un documento guardado en Archivos y descargado como PDF.

## Resumen

El título, los subtítulos y el encabezado usan el color y la letra que eligió la empresa.

- Primer punto del documento
- Segundo punto, con una parte en **negrita**

## Próximos pasos

El pie de página se repite en todas las hojas."""


def generar(org, tipo, estilo):
    if tipo == 'documento':
        return desde_texto('Informe de ejemplo', TEXTO, org=org, estilo=estilo, pie='Generado con Afable')
    if tipo in ('cotizacion', 'orden_venta', 'solicitud_cotizacion', 'orden_compra'):
        return pdf_pedido.generar(_pedido(org, tipo), estilo=estilo)
    return pdf_dte.generar(_emitido(org, tipo), cedible=tipo == 'factura_cedible', estilo=estilo)


def _pedido(org, tipo):
    venta = tipo in ('cotizacion', 'orden_venta')
    orden = tipo in ('orden_venta', 'orden_compra')
    hoy = date.today()
    lineas = [LineaPedido(descripcion=n, cantidad=Decimal(c), unidad=u, precio_unitario=Decimal(p),
                          descuento_pct=Decimal(dto)) for n, c, u, p, dto in LINEAS]
    neto = sum(x.subtotal for x in lineas)
    iva = (neto * Decimal('0.19')).quantize(Decimal(1))
    quien = 'Cliente' if venta else 'Proveedor'
    return SimpleNamespace(
        organization=org, tipo=VENTA if venta else COMPRA, estado=Pedido.CONFIRMADO if orden else Pedido.BORRADOR,
        es_orden=orden, numero='OV-0001' if venta else 'OC-0001', fecha=hoy, valida_hasta=hoy + timedelta(days=30),
        fecha_compromiso=hoy + timedelta(days=7), plazo_dias=30, referencia='', moneda=CLP, tipo_cambio=Decimal(1),
        neto=neto, exento=Decimal(0), iva=iva, total=neto + iva, notas='',
        condiciones=ConfiguracionComercial.de(org).condiciones_venta if venta else '',
        contacto=Contacto(razon_social=f'{quien} de Ejemplo SpA', rut='11.111.111-1', giro='Servicios',
                          direccion='Calle Ejemplo 123', comuna='Santiago', email=f'{quien.lower()}@ejemplo.test'),
        lineas=SimpleNamespace(all=lambda: lineas))


class _CafDeEjemplo(Caf):
    """Un timbre con la forma del real y una firma de relleno: ningún lector lo da por válido."""

    def __init__(self, tipo, rut):
        self.tipo, self.rut, self.desde, self.hasta = tipo, rut, 1, 1
        self.caf_plano = (f'<CAF version="1.0"><DA><RE>{rut}</RE><RS>EJEMPLO</RS><TD>{tipo}</TD><RNG><D>1</D><H>1</H></RNG>'
                          f'<FA>2026-01-01</FA><RSAPK><M>{"EJEMPLO0" * 21}</M><E>Aw==</E></RSAPK><IDK>100</IDK></DA>'
                          f'<FRMA algoritmo="SHA1withRSA">{"EJEMPLO0" * 10}</FRMA></CAF>')

    def firmar(self, mensaje):
        return b'EJEMPLO SIN VALIDEZ ' * 5


def _emitido(org, tipo):
    from apps.dte import servicio
    hoy = date.today()
    em = servicio.emisor(org)
    try:
        em.rut = ruts.normalizar(em.rut)
    except ErrorDTE:
        em.rut = '76000000-0'           # la empresa todavía no escribe su RUT
    em.giro, em.direccion = em.giro or 'Giro de la empresa', em.direccion or 'Dirección de la empresa'
    em.comuna, em.actecos = em.comuna or 'Santiago', em.actecos or ['620200']
    codigo = {'factura_exenta': d.FACTURA_EXENTA, 'guia': d.GUIA, 'nota_credito': d.NOTA_CREDITO,
              'nota_debito': d.NOTA_DEBITO}.get(tipo, d.FACTURA)
    lineas = [d.Linea(n, cantidad=c, precio=p, unidad=u, descuento_pct=dto or None) for n, c, u, p, dto in LINEAS]
    extra = {}
    if codigo in (d.FACTURA, d.FACTURA_EXENTA):
        extra = {'forma_pago': 2, 'fecha_vencimiento': hoy + timedelta(days=30)}
    elif codigo == d.GUIA:
        extra = {'indicador_traslado': 1, 'transporte': d.Transporte(
            patente='AABB11', direccion_destino='Calle Ejemplo 123', comuna_destino='Santiago')}
    else:
        credito = codigo == d.NOTA_CREDITO
        lineas = [d.Linea('Material de reposición', cantidad=2, precio=12500, unidad='un') if credito
                  else d.Linea('Intereses por pago fuera de plazo', cantidad=1, precio=15000)]
        extra = {'referencias': [d.Referencia('33', '1', hoy, d.CORRIGE_MONTOS,
                                              'Devolución de 2 unidades' if credito else 'Intereses por mora')]}
    doc = d.Documento(tipo=codigo, folio=1, fecha=hoy, emisor=em, lineas=lineas, receptor=d.Receptor(
        rut='11111111-1', razon_social='Cliente de Ejemplo SpA', giro='Servicios', direccion='Calle Ejemplo 123',
        comuna='Santiago'), **extra)
    xml = etree.tostring(d.construir(doc, _CafDeEjemplo(codigo, em.rut)), encoding='ISO-8859-1').decode('iso-8859-1')
    return SimpleNamespace(xml=xml, organization=org, ambiente=CERTIFICACION)
