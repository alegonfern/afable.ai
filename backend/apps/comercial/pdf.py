"""El PDF de una cotización u orden (de venta o de compra), para descargar o mandar por correo."""

from io import BytesIO

from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.documentos.estilo import AIRE, SUAVE, TINTA, Estilo

from .facturacion import etapa
from .models import CLP, VENTA
from .operaciones import formato

MARGEN = 18 * mm


def logo_de(org, alto=16 * mm, ancho=50 * mm):
    """El logo de la empresa (Configuración › Documentos, el mismo de la barra lateral) para la cabecera
    de sus documentos: cotizaciones, órdenes y facturas. Cabe en `ancho` x `alto` sin deformarse.
    None si no tiene o no se puede leer: el documento sale igual, solo con el nombre."""
    if not getattr(org, 'logo', None):
        return None
    try:
        from PIL import Image as Imagen
        with org.logo.open('rb') as f:
            datos = BytesIO(f.read())
        with Imagen.open(datos) as im:
            w, h = im.size
        escala = min(ancho / w, alto / h)
        datos.seek(0)
        logo = Image(datos, width=w * escala, height=h * escala)
        logo.hAlign = 'LEFT'
        return logo
    except Exception:
        return None


def titulo_de(pedido):
    venta = pedido.tipo == VENTA
    if pedido.es_orden:
        return 'Orden de venta' if venta else 'Orden de compra'
    return 'Cotización' if venta else 'Solicitud de cotización'


def _cant(d):
    texto = f'{d.normalize():f}'
    return texto.replace('.', ',')


def generar(pedido, estilo=None):
    from .models import ConfiguracionComercial
    org = pedido.organization
    e = estilo or Estilo.de(org)
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=e.papel, leftMargin=MARGEN - AIRE, rightMargin=MARGEN - AIRE,
                            topMargin=16 * mm, bottomMargin=e.margen_inferior(16 * mm, MARGEN),
                            title=f'{titulo_de(pedido)} {pedido.numero}', author=org.name)
    base = getSampleStyleSheet()['Normal']
    normal = ParagraphStyle('n', parent=base, fontName=e.letra, fontSize=9, leading=12, textColor=TINTA)
    suave = ParagraphStyle('s', parent=normal, textColor=SUAVE, fontSize=8.5)
    grande = ParagraphStyle('g', parent=normal, fontName=e.negrita, fontSize=16, leading=20, alignment=TA_RIGHT,
                            textColor=e.sobre if e.destacada else e.acento)
    derecha = ParagraphStyle('d', parent=normal, alignment=TA_RIGHT)
    negrita = ParagraphStyle('b', parent=normal, fontName=e.negrita)
    nombre = ParagraphStyle('nom', parent=negrita, fontSize=11, leading=14, textColor=e.acento)
    numero = ParagraphStyle('num', parent=derecha, textColor=e.sobre if e.destacada else TINTA)
    rotulo, rotulo_d = e.de_cabecera(suave), ParagraphStyle('cabd', parent=e.de_cabecera(suave), alignment=TA_RIGHT)

    def p(texto, estilo=normal):
        return Paragraph(str(texto).replace('&', '&amp;').replace('<', '&lt;').replace('\n', '<br/>'), estilo)

    contacto = pedido.contacto
    venta = pedido.tipo == VENTA
    logo = logo_de(org)
    em = ConfiguracionComercial.de(org).emisor
    emisor = ([logo, Spacer(1, 2 * mm)] if logo else []) + [p(org.name, nombre)]
    if e.encabezado:
        emisor.append(p(e.encabezado, suave))
    for linea in (em['razon_social'] if em['razon_social'] != org.name else '', f'RUT {org.rut}' if org.rut else '', em['giro'],
                  ', '.join(x for x in (em['direccion'], em['comuna'], em['ciudad']) if x)):
        if linea:
            emisor.append(p(linea, suave))
    titulo = [p(titulo_de(pedido), grande), p(f'N° {pedido.numero}', numero)]
    columnas = e.anchos([100, 80], MARGEN)
    if e.destacada:
        titulo = Table([[titulo]], colWidths=[columnas[1]], style=[
            ('BACKGROUND', (0, 0), (-1, -1), e.principal), ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 10)])
    cabecera = Table([[emisor, titulo]], colWidths=columnas)
    cabecera.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                                  ('LEFTPADDING', (0, 0), (0, 0), 0), ('RIGHTPADDING', (1, 0), (1, 0), 0),
                                  ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]
                                 + ([('LEFTPADDING', (1, 0), (1, 0), 0)] if e.destacada else [])
                                 + ([('LINEBELOW', (0, 0), (-1, 0), 0.9, e.principal)] if e.plantilla == 'clara' else [])))

    datos_contacto = [p('CLIENTE' if venta else 'PROVEEDOR', suave), p(contacto.razon_social, negrita)]
    for linea in (f'RUT {contacto.rut}' if contacto.rut else '', contacto.giro,
                  ', '.join(x for x in (contacto.direccion, contacto.comuna, contacto.ciudad) if x),
                  contacto.persona_contacto, contacto.email, contacto.telefono):
        if linea:
            datos_contacto.append(p(linea))
    fechas = [p('Fecha', suave), p(pedido.fecha.strftime('%d-%m-%Y'))]
    if pedido.valida_hasta and not pedido.es_orden:
        fechas += [p('Válida hasta', suave), p(pedido.valida_hasta.strftime('%d-%m-%Y'))]
    if pedido.fecha_compromiso:
        fechas += [p('Entrega' if venta else 'Llegada esperada', suave), p(pedido.fecha_compromiso.strftime('%d-%m-%Y'))]
    if pedido.plazo_dias is not None:
        fechas += [p('Plazo de pago', suave), p(f'{pedido.plazo_dias} días')]
    if pedido.referencia:
        fechas += [p('Su referencia' if venta else 'Cotización del proveedor', suave), p(pedido.referencia)]
    if pedido.moneda != CLP:
        fechas += [p('Moneda', suave), p(f'{pedido.get_moneda_display()} (1 = {formato(pedido.tipo_cambio, CLP)})')]
    bloque = Table([[datos_contacto, fechas]], colWidths=e.anchos([115, 65], MARGEN))
    bloque.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')] + e.recuadro()))

    filas = [[p('Descripción', rotulo), p('Cantidad', rotulo_d), p('Precio', rotulo_d), p('Desc.', rotulo_d), p('Total', rotulo_d)]]
    for l in pedido.lineas.all():
        filas.append([
            p(l.descripcion + (' (exento)' if l.exento else '')),
            p(f'{_cant(l.cantidad)} {l.unidad}', derecha),
            p(formato(l.precio_unitario, pedido.moneda), derecha),
            p(f'{_cant(l.descuento_pct)}%' if l.descuento_pct else '', derecha),
            p(formato(l.subtotal, pedido.moneda), derecha),
        ])
    tabla = Table(filas, colWidths=e.anchos([78, 24, 28, 16, 34], MARGEN), repeatRows=1)
    tabla.setStyle(TableStyle(e.tabla(len(filas))))

    totales = [[p('Neto', suave), p(formato(pedido.neto, pedido.moneda), derecha)]]
    if pedido.exento:
        totales.append([p('Exento', suave), p(formato(pedido.exento, pedido.moneda), derecha)])
    totales += [[p('IVA 19%', suave), p(formato(pedido.iva, pedido.moneda), derecha)],
                [p('Total', e.de_total(normal)), p(formato(pedido.total, pedido.moneda), e.de_total(derecha))]]
    if pedido.moneda != CLP:
        totales.append([p('Total en pesos (referencial)', suave), p(formato(pedido.a_pesos(pedido.total), CLP), derecha)])
    caja = Table(totales, colWidths=[45 * mm, 35 * mm], hAlign='RIGHT')
    caja.setStyle(TableStyle(e.totales(-1 if pedido.moneda == CLP else -2)))

    historia = [cabecera, Spacer(1, 8 * mm), bloque, Spacer(1, 8 * mm), tabla, Spacer(1, 5 * mm), caja]
    if pedido.condiciones:
        historia += [Spacer(1, 8 * mm), p('Condiciones', suave), p(pedido.condiciones)]
    if pedido.notas:
        historia += [Spacer(1, 4 * mm), p('Notas', suave), p(pedido.notas)]
    historia += [Spacer(1, 10 * mm), p(f'{etapa(pedido)} · generado con Afable', suave)]
    pagina = e.pagina(MARGEN, f'{titulo_de(pedido)} {pedido.numero}')
    doc.build(historia, onFirstPage=pagina, onLaterPages=pagina)
    return buf.getvalue()
