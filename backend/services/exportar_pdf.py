"""Convertir un documento en un PDF con formato, listo para mandar.

⭐ **Es lo inverso de "editar un PDF", y a propósito.** Modificar un PDF existente
conservando su diseño sale mal casi siempre: el resultado tiene tipografías que no calzan y
párrafos corridos, y quien lo recibe lo nota. Generar uno nuevo desde el contenido sí sale
bien — y además resuelve algo que el producto no tenía: **un artefacto que sale de Afable**
y se le manda al cliente.

Entiende Markdown simple porque es lo que escriben los agentes: `#` para títulos, `-` para
listas, `**negrita**`. Nada más elaborado: un conversor completo de Markdown a PDF es un
proyecto en sí, y lo que hace falta acá es que una propuesta o un informe se vean prolijos.
"""

import io
import re

from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

MARGEN = 2.2 * cm


def _estilos(e):
    """Con la letra y el color de la empresa (Configuración › Documentos): este PDF es lo que
    ella le manda a su cliente."""
    base = getSampleStyleSheet()
    return {
        'titulo': ParagraphStyle(
            'TituloAfable', parent=base['Title'], fontName=e.negrita, fontSize=20, leading=25,
            textColor=e.acento, spaceAfter=18, alignment=0,
        ),
        'h2': ParagraphStyle(
            'H2Afable', parent=base['Heading2'], fontName=e.negrita, fontSize=13, leading=17,
            textColor=e.acento, spaceBefore=14, spaceAfter=6,
        ),
        'cuerpo': ParagraphStyle(
            'CuerpoAfable', parent=base['BodyText'], fontName=e.letra, fontSize=10.5, leading=15.5,
            alignment=TA_JUSTIFY, spaceAfter=8,
        ),
        'pie': ParagraphStyle(
            'PieAfable', parent=base['Normal'], fontName=e.letra, fontSize=8, textColor='#888888',
        ),
        'empresa': ParagraphStyle(
            'EmpresaAfable', parent=base['Normal'], fontName=e.negrita, fontSize=11, leading=14,
            textColor=e.acento,
        ),
    }


def _inline(texto):
    """Markdown en línea → las etiquetas que entiende reportlab."""
    texto = (texto
             .replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))
    texto = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', texto)
    texto = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<i>\1</i>', texto)
    return texto


def _membrete(org, e, estilos):
    """El logo y el nombre de la empresa, arriba de la primera página."""
    from apps.comercial.pdf import logo_de

    logo = logo_de(org)
    piezas = [logo, Spacer(1, 5)] if logo else []
    piezas.append(Paragraph(_inline(org.name), estilos['empresa']))
    for linea in (e.encabezado, f'RUT {org.rut}' if org.rut else ''):
        if linea:
            piezas.append(Paragraph(_inline(linea), estilos['pie']))
    return piezas + [HRFlowable(width='100%', thickness=0.9, color=e.principal, spaceBefore=8, spaceAfter=16)]


def desde_texto(titulo, contenido, *, org, pie='', estilo=None):
    """Devuelve los bytes de un PDF con ese título y ese contenido, con el diseño de `org`."""
    from apps.documentos.estilo import AIRE, Estilo

    e = estilo or Estilo.de(org)
    estilos = _estilos(e)
    buffer = io.BytesIO()
    documento = SimpleDocTemplate(
        buffer, pagesize=e.papel,
        leftMargin=MARGEN - AIRE, rightMargin=MARGEN - AIRE,
        topMargin=1.8 * cm, bottomMargin=e.margen_inferior(2 * cm, MARGEN),
        title=titulo,
    )

    piezas = [*_membrete(org, e, estilos), Paragraph(_inline(titulo), estilos['titulo'])]
    vinetas = []

    def cerrar_lista():
        if vinetas:
            piezas.append(ListFlowable(list(vinetas), bulletType='bullet', leftIndent=14))
            piezas.append(Spacer(1, 6))
            vinetas.clear()

    for linea in (contenido or '').split('\n'):
        limpia = linea.rstrip()
        if not limpia.strip():
            cerrar_lista()
            continue
        if limpia.startswith('#'):
            cerrar_lista()
            piezas.append(Paragraph(_inline(limpia.lstrip('# ').strip()), estilos['h2']))
        elif limpia.lstrip().startswith(('- ', '* ')):
            vinetas.append(ListItem(
                Paragraph(_inline(limpia.lstrip()[2:]), estilos['cuerpo']), leftIndent=10,
            ))
        else:
            cerrar_lista()
            piezas.append(Paragraph(_inline(limpia.strip()), estilos['cuerpo']))
    cerrar_lista()

    if pie:
        piezas.append(Spacer(1, 18))
        piezas.append(Paragraph(_inline(pie), estilos['pie']))

    pagina = e.pagina(MARGEN, titulo)
    documento.build(piezas, onFirstPage=pagina, onLaterPages=pagina)
    return buffer.getvalue()


def desde_documento(doc):
    """El PDF de un documento de la empresa, con su título y su contenido."""
    return desde_texto(
        doc.title,
        doc.extracted_text or '',
        org=doc.organization,
        pie='Generado con Afable',
    )
