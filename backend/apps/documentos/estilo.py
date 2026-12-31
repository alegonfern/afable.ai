"""Cómo se dibuja el diseño que eligió la empresa: lo usan todos los PDF de Afable.

Los generadores (comercial/pdf.py, comercial/pdf_factura.py, dte/pdf.py y services/exportar_pdf.py)
piden `Estilo.de(org)` y de ahí sacan colores, letra, papel, tablas y pie. En los documentos
tributarios el recuadro del SII sigue rojo y el timbre, negro: eso lo fija el SII, no la empresa.
"""
import colorsys
from collections import defaultdict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit

from .models import EstiloDocumentos

TINTA = colors.HexColor('#1f2328')
SUAVE = colors.HexColor('#6b7280')
LINEA = colors.HexColor('#e5e7eb')
# reportlab le resta 6 puntos por lado al área de cada página: descontándolos del margen, el texto y
# las tablas quedan justo en el margen pedido.
AIRE = 6
LETRAS = {'moderna': ('Helvetica', 'Helvetica-Bold'), 'clasica': ('Times-Roman', 'Times-Bold')}
PAPELES = {'carta': LETTER, 'a4': A4}


# ── Colores ───────────────────────────────────────────────────────────────────

def mezclar(color, otro, parte):
    """`parte` de `otro` dentro de `color` (0 = color, 1 = otro)."""
    return colors.Color(*(a + (b - a) * parte for a, b in zip(color.rgb(), otro.rgb())))


def _luz(color):
    canal = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in color.rgb()]
    return 0.2126 * canal[0] + 0.7152 * canal[1] + 0.0722 * canal[2]


def contraste(a, b):
    x, y = sorted((_luz(a), _luz(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def legible(color):
    """El mismo color, oscurecido lo justo para leerse como texto sobre papel blanco."""
    for paso in range(20):
        c = mezclar(color, colors.black, paso * 0.05)
        if contraste(c, colors.white) >= 4.5:
            return c
    return TINTA


def colores_del_logo(org):
    """Los colores que mandan en el logo, el principal primero (hasta tres, en #rrggbb). El blanco,
    los grises y lo transparente no cuentan: un logo negro no entrega colores."""
    if not getattr(org, 'logo', None):
        return []
    try:
        from PIL import Image
        with org.logo.open('rb') as f, Image.open(f) as im:
            im = im.convert('RGBA')
            im.thumbnail((96, 96))
            pixeles = list(im.getdata())
    except Exception:
        return []
    grupos, visibles = defaultdict(lambda: defaultdict(list)), 0
    for r, g, b, a in pixeles:
        if a < 128:
            continue
        visibles += 1
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < 0.25 or v < 0.2:
            continue
        grupos[int(h * 24) % 24][r >> 4, g >> 4, b >> 4].append((r, g, b))
    # Dos tonos vecinos son el mismo color con suavizado: se queda el que más pesa.
    elegidos = []
    peso = {tono: sum(map(len, parejos.values())) for tono, parejos in grupos.items()}
    for tono, n in sorted(peso.items(), key=lambda x: -x[1]):
        if n < visibles * (0.01 if elegidos else 0.03) or any(min((tono - t) % 24, (t - tono) % 24) <= 1 for t, _ in elegidos):
            continue
        # Dentro del tono, el color que más se repite: los bordes suavizados no lo ensucian.
        iguales = max(grupos[tono].values(), key=len)
        elegidos.append((tono, '#' + ''.join(f'{round(sum(c) / len(iguales)):02x}' for c in zip(*iguales))))
    return [c for _, c in elegidos[:3]]


# ── El estilo ─────────────────────────────────────────────────────────────────

class Estilo:
    def __init__(self, cfg, org, marca=''):
        del_logo = [] if cfg.color_principal and cfg.color_secundario else colores_del_logo(org)
        principal = cfg.color_principal or (del_logo[0] if del_logo else '')
        secundario = cfg.color_secundario or next((c for c in del_logo if c != principal), '') or principal
        self.principal = colors.HexColor(principal) if principal else TINTA
        self.secundario = colors.HexColor(secundario) if secundario else TINTA
        self.acento = legible(self.principal)                       # el principal, como texto
        self.sobre = max((colors.white, TINTA), key=lambda c: contraste(c, self.principal))  # texto encima de él
        self.tenue = mezclar(self.secundario, colors.white, 0.9)
        self.plantilla = cfg.plantilla
        self.letra, self.negrita = LETRAS.get(cfg.letra, LETRAS['moderna'])
        self.papel = PAPELES.get(cfg.papel, LETTER)
        self.encabezado, self.pie = cfg.encabezado.strip(), cfg.pie.strip()
        self.marca = marca

    @classmethod
    def de(cls, org):
        return cls(EstiloDocumentos.objects.filter(organization=org).first() or EstiloDocumentos(), org)

    @property
    def destacada(self):
        return self.plantilla == EstiloDocumentos.DESTACADA

    def anchos(self, medidas, margen):
        """Las columnas (en mm), ajustadas para llenar el ancho útil del papel."""
        factor = (self.papel[0] - 2 * margen) / (sum(medidas) * mm)
        return [m * mm * factor for m in medidas]

    # Textos
    def de_cabecera(self, base):
        """El rótulo de las columnas de una tabla."""
        return ParagraphStyle('cab', parent=base, fontName=self.negrita,
                              textColor=self.sobre if self.destacada else self.acento)

    def de_total(self, base):
        return ParagraphStyle('tot', parent=base, fontName=self.negrita,
                              textColor=self.sobre if self.destacada else self.acento)

    # Tablas
    def tabla(self, filas, aire=5):
        """El detalle: `filas` cuenta la cabecera."""
        orden = [('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), aire),
                 ('BOTTOMPADDING', (0, 0), (-1, -1), aire)]
        if self.destacada:
            return orden + [('BACKGROUND', (0, 0), (-1, 0), self.principal), ('LINEBELOW', (0, 1), (-1, -1), 0.4, LINEA)]
        if self.plantilla == EstiloDocumentos.FRANJAS:
            return orden + [('BACKGROUND', (0, i), (-1, i), self.tenue) for i in range(1, filas, 2)] + [
                ('LINEBELOW', (0, 0), (-1, 0), 1.2, self.principal), ('LINEBELOW', (0, -1), (-1, -1), 0.6, self.principal)]
        if self.plantilla == EstiloDocumentos.ENMARCADA:
            suave = mezclar(self.principal, colors.white, 0.65)
            return orden + [('BACKGROUND', (0, 0), (-1, 0), self.tenue), ('INNERGRID', (0, 0), (-1, -1), 0.4, suave),
                            ('BOX', (0, 0), (-1, -1), 0.9, self.principal)]
        return orden + [('LINEBELOW', (0, 0), (-1, 0), 0.9, self.principal), ('LINEBELOW', (0, 1), (-1, -1), 0.4, LINEA)]

    def totales(self, fila=-1):
        """La caja de totales; `fila` es la del total."""
        a, b = (0, fila), (-1, fila)
        orden = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]
        if self.destacada:
            return orden + [('BACKGROUND', a, b, self.principal), ('TOPPADDING', a, b, 5), ('BOTTOMPADDING', a, b, 5)]
        if self.plantilla == EstiloDocumentos.FRANJAS:
            return orden + [('BACKGROUND', a, b, self.tenue), ('LINEABOVE', a, b, 1.2, self.principal)]
        if self.plantilla == EstiloDocumentos.ENMARCADA:
            return orden + [('BOX', (0, 0), (-1, -1), 0.9, self.principal), ('LINEABOVE', a, b, 0.9, self.principal),
                            ('BACKGROUND', a, b, self.tenue)]
        return orden + [('LINEABOVE', a, b, 0.9, self.principal)]

    def recuadro(self):
        """El bloque con los datos del cliente y las fechas."""
        if self.plantilla == EstiloDocumentos.ENMARCADA:
            return [('BOX', (0, 0), (-1, -1), 0.9, self.principal), ('TOPPADDING', (0, 0), (-1, -1), 5),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]
        if self.plantilla == EstiloDocumentos.FRANJAS:
            return [('BACKGROUND', (0, 0), (-1, -1), self.tenue), ('LINEBEFORE', (0, 0), (0, -1), 2.4, self.principal),
                    ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]
        return []

    # Página
    def _lineas_pie(self, margen):
        return simpleSplit(self.pie, self.letra, 7.5, self.papel[0] - 2 * margen) if self.pie else []

    def margen_inferior(self, base, margen):
        n = len(self._lineas_pie(margen))
        return max(base, (10 + 3.4 * n) * mm) if n else base

    def pagina(self, margen, titulo='', antes=None, bandas=True):
        """Lo que va en cada página: las bandas del diseño, el pie y, desde la segunda, de qué
        documento es. `antes` dibuja algo más, debajo de todo."""
        def dibujar(canvas, documento):
            ancho, alto = self.papel
            canvas.saveState()
            if antes:
                canvas.saveState()
                antes(canvas, documento)
                canvas.restoreState()
            if bandas and self.destacada:
                canvas.setFillColor(self.principal)
                canvas.rect(0, alto - 5 * mm, ancho, 5 * mm, stroke=0, fill=1)
                canvas.setFillColor(self.secundario)
                canvas.rect(0, 0, ancho, 2.5 * mm, stroke=0, fill=1)
            elif bandas and self.plantilla == EstiloDocumentos.FRANJAS:
                canvas.setFillColor(self.principal)
                canvas.rect(0, alto - 2.5 * mm, ancho * 0.7, 2.5 * mm, stroke=0, fill=1)
                canvas.setFillColor(self.secundario)
                canvas.rect(ancho * 0.7, alto - 2.5 * mm, ancho * 0.3, 2.5 * mm, stroke=0, fill=1)
            lineas = self._lineas_pie(margen)
            if lineas:
                y = (5.5 + 3.4 * (len(lineas) - 1)) * mm
                canvas.setStrokeColor(mezclar(self.principal, colors.white, 0.5))
                canvas.setLineWidth(0.5)
                canvas.line(margen, y + 4 * mm, ancho - margen, y + 4 * mm)
                canvas.setFont(self.letra, 7.5)
                canvas.setFillColor(SUAVE)
                for i, linea in enumerate(lineas):
                    canvas.drawCentredString(ancho / 2, y - i * 3.4 * mm, linea)
            if documento.page > 1 and titulo:
                canvas.setFont(self.letra, 7.5)
                canvas.setFillColor(SUAVE)
                canvas.drawRightString(ancho - margen, alto - 9 * mm, f'{titulo} · página {documento.page}')
            if self.marca:
                canvas.translate(ancho / 2, alto / 2)
                canvas.rotate(35)
                canvas.setFillColor(colors.Color(0.5, 0.5, 0.55, alpha=0.13))
                canvas.setFont('Helvetica-Bold', 96)
                canvas.drawCentredString(0, -30, self.marca)
            canvas.restoreState()
        return dibujar
