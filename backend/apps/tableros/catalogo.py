"""El catálogo de indicadores de los Dashboards (19-11-2026).

Cada indicador es una pieza preconfigurada: una clave, su nombre, el módulo al que pertenece, cómo se
dibuja y la función que lo calcula con los datos reales de la empresa. Los cálculos son los mismos de
los módulos (finanzas/calculos, tesoreria, conciliacion; comercial/reportes, inventario): un dashboard
no tiene números propios, muestra los de Afable en otro orden.

Todo `calcular(org)` devuelve uno de estos formatos, que la pantalla sabe dibujar:

- cifras: {'cifras': [{'etiqueta', 'valor', 'formato', 'detalle'?, 'destacado'?}]}
- barras / lineas: {'series': ['Ingresos', …], 'puntos': [{'etiqueta': 'ene', 'valores': [n, …]}], 'formato'}
- lista: {'filas': [{'etiqueta', 'valor', 'detalle'?}], 'formato'}

`formato` es clp (pesos), pct (porcentaje), num (cantidad) o texto. Si no hay datos para calcularlo, el
resultado lleva `vacio` con la razón ("Cargue el Registro de Ventas del SII"), en vez de un cero que
parecería un dato.
"""

from datetime import date, timedelta

from django.utils import timezone

MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
MESES_LARGOS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
                'septiembre', 'octubre', 'noviembre', 'diciembre']
MAX_FILAS = 6

GRUPOS = [
    ('ventas', 'Ventas'),
    ('compras', 'Compras'),
    ('finanzas', 'Finanzas'),
    ('contabilidad', 'Contabilidad'),
    ('inventario', 'Inventario'),
]


# ── Ayudas ────────────────────────────────────────────────────────────────────

def _hoy():
    return timezone.localdate()


def _vacio(razon):
    return {'vacio': razon}


def _hay_documentos(org, **filtros):
    from apps.finanzas.models import DocumentoTributario
    return DocumentoTributario.objects.filter(organization=org, **filtros).exists()


def _mes_reciente(org, libro=None):
    """El año y mes más reciente con documentos del SII (el mes en curso suele venir vacío)."""
    from apps.finanzas.models import DocumentoTributario
    qs = DocumentoTributario.objects.filter(organization=org)
    if libro:
        qs = qs.filter(libro=libro)
    ultimo = qs.order_by('-fecha').values_list('fecha', flat=True).first()
    if not ultimo:
        hoy = _hoy()
        return hoy.year, hoy.month
    return ultimo.year, ultimo.month


def _nombre_mes(anio, mes):
    return f'{MESES_LARGOS[mes - 1]} {anio}'


def _sin_ventas():
    return _vacio('Todavía no hay ventas cargadas. Cargue el Registro de Ventas del SII.')


def _sin_documentos():
    return _vacio('Todavía no hay documentos del SII. Cargue el Registro de Compras y Ventas.')


def _sin_banco():
    return _vacio('Todavía no hay cartolas. Suba la cartola de su banco en Finanzas.')


def _sin_inventario(org):
    from apps.comercial.inventario import nivel
    from apps.comercial.models import SIN_INVENTARIO
    if nivel(org) == SIN_INVENTARIO:
        return _vacio('El inventario está apagado. Actívelo en la configuración de Inventario.')
    return None


def _ultimos_meses(anio, mes, n=12):
    """Los últimos n meses que terminan en (anio, mes), del más antiguo al más nuevo."""
    salida = []
    a, m = anio, mes
    for _ in range(n):
        salida.append((a, m))
        a, m = (a - 1, 12) if m == 1 else (a, m - 1)
    return list(reversed(salida))


def _resumen_meses(org, anio, mes, n=12):
    """Ingresos y gastos de los últimos n meses (pueden cruzar el año)."""
    from apps.finanzas import calculos
    por_anio = {}
    filas = []
    for a, m in _ultimos_meses(anio, mes, n):
        if a not in por_anio:
            por_anio[a] = calculos.resumen(org, a)
        filas.append(por_anio[a]['meses'][m - 1])
    return filas


# ── Ventas ────────────────────────────────────────────────────────────────────

def ventas_del_mes(org):
    from apps.finanzas import calculos, constantes as c
    if not _hay_documentos(org, libro=c.LIBRO_VENTAS):
        return _sin_ventas()
    anio, mes = _mes_reciente(org, c.LIBRO_VENTAS)
    actual = calculos.ventas(org, anio)['meses'][mes - 1]
    pa, pm = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    previo = calculos.ventas(org, pa)['meses'][pm - 1]
    variacion = (round((actual['monto'] - previo['monto']) * 100 / previo['monto'], 1)
                 if previo['monto'] else None)
    return {'cifras': [
        {'etiqueta': f'Ventas de {_nombre_mes(anio, mes)}', 'valor': actual['monto'], 'formato': 'clp',
         'destacado': True, 'detalle': 'sin IVA'},
        {'etiqueta': 'Contra el mes anterior', 'valor': variacion, 'formato': 'pct', 'signo': True},
        {'etiqueta': 'Facturas', 'valor': actual['facturas'], 'formato': 'num'},
    ]}


def ventas_por_mes(org):
    from apps.finanzas import constantes as c
    if not _hay_documentos(org, libro=c.LIBRO_VENTAS):
        return _sin_ventas()
    anio, mes = _mes_reciente(org, c.LIBRO_VENTAS)
    filas = _resumen_meses(org, anio, mes)
    return {'series': ['Ventas'], 'formato': 'clp',
            'puntos': [{'etiqueta': f'{MESES[f["mes"] - 1]}', 'valores': [f['ingresos']]} for f in filas]}


def ticket_promedio(org):
    from apps.finanzas import calculos, constantes as c
    if not _hay_documentos(org, libro=c.LIBRO_VENTAS):
        return _sin_ventas()
    anio, mes = _mes_reciente(org, c.LIBRO_VENTAS)
    v = calculos.ventas(org, anio)
    del_mes = v['meses'][mes - 1]['promedio']
    return {'cifras': [
        {'etiqueta': 'Promedio por factura en el año', 'valor': v['promedio'], 'formato': 'clp', 'destacado': True},
        {'etiqueta': f'En {_nombre_mes(anio, mes)}', 'valor': del_mes, 'formato': 'clp'},
        {'etiqueta': 'Facturas en el año', 'valor': v['facturas'], 'formato': 'num'},
    ]}


def clientes_principales(org):
    from apps.finanzas import calculos, constantes as c
    if not _hay_documentos(org, libro=c.LIBRO_VENTAS):
        return _sin_ventas()
    anio, _ = _mes_reciente(org, c.LIBRO_VENTAS)
    v = calculos.ventas(org, anio)
    return {'formato': 'clp', 'filas': [
        {'etiqueta': x['cliente'], 'valor': x['monto'], 'detalle': f'{str(x["porcentaje"]).replace(".", ",")}% de las ventas'}
        for x in v['clientes'][:MAX_FILAS]]}


def concentracion_clientes(org):
    from apps.finanzas import calculos, constantes as c
    if not _hay_documentos(org, libro=c.LIBRO_VENTAS):
        return _sin_ventas()
    anio, _ = _mes_reciente(org, c.LIBRO_VENTAS)
    v = calculos.ventas(org, anio)
    return {'cifras': [
        {'etiqueta': 'Su cliente más grande', 'valor': v['concentracion_top1'], 'formato': 'pct', 'destacado': True,
         'detalle': v['clientes'][0]['cliente'] if v['clientes'] else ''},
        {'etiqueta': 'Sus tres clientes más grandes', 'valor': v['concentracion_top3'], 'formato': 'pct'},
        {'etiqueta': 'Clientes en el año', 'valor': len(v['clientes']), 'formato': 'num'},
    ]}


def _pedidos(org, tipo, estados):
    from apps.comercial.models import Pedido
    return Pedido.objects.filter(organization=org, tipo=tipo, estado__in=estados)


def cotizaciones_abiertas(org):
    from apps.comercial.models import VENTA, Pedido
    abiertas = list(_pedidos(org, VENTA, [Pedido.BORRADOR, Pedido.ENVIADO]))
    hoy = _hoy()
    vencidas = [p for p in abiertas if p.valida_hasta and p.valida_hasta < hoy]
    return {'cifras': [
        {'etiqueta': 'Cotizaciones abiertas', 'valor': len(abiertas), 'formato': 'num', 'destacado': True},
        {'etiqueta': 'Monto en juego', 'valor': sum(p.base_clp for p in abiertas), 'formato': 'clp', 'detalle': 'sin IVA'},
        {'etiqueta': 'Ya vencidas', 'valor': len(vencidas), 'formato': 'num'},
    ]}


def conversion_cotizaciones(org):
    """De las cotizaciones creadas en los últimos 90 días, cuántas ya son orden."""
    from apps.comercial.models import VENTA, Pedido
    desde = _hoy() - timedelta(days=90)
    creadas = list(Pedido.objects.filter(organization=org, tipo=VENTA, fecha__gte=desde))
    if not creadas:
        return _vacio('No hay cotizaciones en los últimos 90 días.')
    ganadas = [p for p in creadas if p.estado == Pedido.CONFIRMADO]
    perdidas = [p for p in creadas if p.estado == Pedido.CANCELADO]
    return {'cifras': [
        {'etiqueta': 'Se convierten en venta', 'valor': round(len(ganadas) * 100 / len(creadas), 1),
         'formato': 'pct', 'destacado': True, 'detalle': 'últimos 90 días'},
        {'etiqueta': 'Ganadas', 'valor': len(ganadas), 'formato': 'num'},
        {'etiqueta': 'Perdidas', 'valor': len(perdidas), 'formato': 'num'},
    ]}


def ordenes_por_entregar(org):
    from apps.comercial.models import VENTA, Pedido
    ordenes = _pedidos(org, VENTA, [Pedido.CONFIRMADO]).prefetch_related('lineas')
    pendientes = [p for p in ordenes if any(l.pendiente_entrega > 0 for l in p.lineas.all())]
    hoy = _hoy()
    atrasadas = [p for p in pendientes if p.fecha_compromiso and p.fecha_compromiso < hoy]
    return {'cifras': [
        {'etiqueta': 'Órdenes por entregar', 'valor': len(pendientes), 'formato': 'num', 'destacado': True},
        {'etiqueta': 'Monto', 'valor': sum(p.base_clp for p in pendientes), 'formato': 'clp', 'detalle': 'sin IVA'},
        {'etiqueta': 'Atrasadas', 'valor': len(atrasadas), 'formato': 'num'},
    ]}


def _reporte(org, tipo, por, dias=90):
    from apps.comercial import reportes
    hasta = _hoy()
    return reportes.generar(org, tipo, hasta - timedelta(days=dias), hasta, por)


def productos_mas_vendidos(org):
    from apps.comercial.models import VENTA
    r = _reporte(org, VENTA, 'producto')
    if not r['filas']:
        return _vacio('No hay órdenes de venta confirmadas en los últimos 90 días.')
    return {'formato': 'clp', 'filas': [
        {'etiqueta': f['nombre'], 'valor': f['monto'], 'detalle': f'{f["cantidad"]} {f.get("unidad", "")} · últimos 90 días'.strip()}
        for f in r['filas'][:MAX_FILAS]]}


def margen_de_ventas(org):
    from apps.comercial.models import VENTA
    r = _reporte(org, VENTA, 'producto')
    t = r['total']
    if not t['pedidos']:
        return _vacio('No hay órdenes de venta confirmadas en los últimos 90 días.')
    return {'cifras': [
        {'etiqueta': 'Margen de lo vendido', 'valor': t['margen_pct'], 'formato': 'pct', 'destacado': True,
         'detalle': 'últimos 90 días'},
        {'etiqueta': 'Margen en pesos', 'valor': t['margen'], 'formato': 'clp'},
        {'etiqueta': 'Vendido', 'valor': t['monto'], 'formato': 'clp', 'detalle': 'sin IVA'},
    ]}


# ── Compras ───────────────────────────────────────────────────────────────────

def ordenes_compra_abiertas(org):
    from apps.comercial.models import COMPRA, Pedido
    ordenes = _pedidos(org, COMPRA, [Pedido.CONFIRMADO]).prefetch_related('lineas')
    por_recibir = [p for p in ordenes if any(l.pendiente_entrega > 0 for l in p.lineas.all())]
    solicitudes = _pedidos(org, COMPRA, [Pedido.BORRADOR, Pedido.ENVIADO]).count()
    return {'cifras': [
        {'etiqueta': 'Órdenes por recibir', 'valor': len(por_recibir), 'formato': 'num', 'destacado': True},
        {'etiqueta': 'Monto', 'valor': sum(p.base_clp for p in por_recibir), 'formato': 'clp', 'detalle': 'sin IVA'},
        {'etiqueta': 'Solicitudes en borrador', 'valor': solicitudes, 'formato': 'num'},
    ]}


def proveedores_principales(org):
    from apps.finanzas import calculos, constantes as c
    from apps.finanzas.models import DocumentoTributario
    if not _hay_documentos(org, libro=c.LIBRO_COMPRAS):
        return _vacio('Todavía no hay compras cargadas. Cargue el Registro de Compras del SII.')
    anio, _ = _mes_reciente(org, c.LIBRO_COMPRAS)
    montos = {}
    for d in DocumentoTributario.objects.filter(organization=org, libro=c.LIBRO_COMPRAS, fecha__year=anio).only(
            'tipo_documento', 'monto_neto', 'monto_exento', 'razon_social', 'rut'):
        clave = d.razon_social or d.rut
        montos[clave] = montos.get(clave, 0) + calculos._sin_iva(d)
    total = sum(montos.values())
    filas = sorted(montos.items(), key=lambda x: -x[1])[:MAX_FILAS]
    return {'formato': 'clp', 'filas': [
        {'etiqueta': k, 'valor': v,
         'detalle': f'{str(round(v * 100 / total, 1)).replace(".", ",")}% de las compras de {anio}' if total else ''}
        for k, v in filas]}


def compras_por_mes(org):
    from apps.finanzas import constantes as c
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, mes = _mes_reciente(org, c.LIBRO_COMPRAS)
    filas = _resumen_meses(org, anio, mes)
    return {'series': ['Compras y gastos'], 'formato': 'clp',
            'puntos': [{'etiqueta': MESES[f['mes'] - 1], 'valores': [f['gastos']]} for f in filas]}


# ── Finanzas ──────────────────────────────────────────────────────────────────

def caja(org):
    from apps.finanzas import tesoreria
    r = tesoreria.caja(org)
    if r['disponible'] is None:
        return _sin_banco()
    return {'cifras': [
        {'etiqueta': 'Disponible hoy', 'valor': r['disponible'], 'formato': 'clp', 'destacado': True},
        {'etiqueta': 'Puede retirar', 'valor': r['puede_retirar'], 'formato': 'clp',
         'detalle': 'sin dejar la caja corta'},
        {'etiqueta': 'Meses de caja', 'valor': r['meses_de_caja'], 'formato': 'num'},
    ]}


def flujo_30_dias(org):
    from apps.finanzas import tesoreria
    r = tesoreria.caja(org)
    return {'cifras': [
        {'etiqueta': 'Entra en 30 días', 'valor': r['entradas_esperadas'], 'formato': 'clp', 'detalle': 'por cobrar'},
        {'etiqueta': 'Sale en 30 días', 'valor': r['salidas_comprometidas'], 'formato': 'clp',
         'detalle': 'proveedores e impuestos'},
        {'etiqueta': 'Saldo en 30 días', 'valor': r['saldo_30_dias'], 'formato': 'clp', 'destacado': True,
         'detalle': '' if r['disponible'] is not None else 'falta la cartola para calcularlo'},
    ]}


def _cuentas(org, tipo):
    from apps.finanzas import tesoreria
    return tesoreria.cuentas(org, tipo)


def por_cobrar(org):
    r = _cuentas(org, 'cobrar')
    if not r['documentos'] and not _hay_documentos(org):
        return _sin_documentos()
    return {'cifras': [
        {'etiqueta': 'Por cobrar', 'valor': r['total'], 'formato': 'clp', 'destacado': True},
        {'etiqueta': 'Vencido', 'valor': r['vencido'], 'formato': 'clp',
         'detalle': f'{r["porcentaje_vencido"]}% del total'},
        {'etiqueta': 'Al cierre del mes anterior', 'valor': r['cierre_mes_anterior'], 'formato': 'clp'},
    ]}


TRAMOS = [('vencido_30', 'Vencido +30 d'), ('vencido', 'Vencido'), ('semana', '7 días'),
          ('mes', '30 días'), ('despues', 'Después')]


def por_cobrar_antiguedad(org):
    r = _cuentas(org, 'cobrar')
    if not r['total']:
        return _vacio('No hay nada por cobrar.')
    return {'series': ['Por cobrar'], 'formato': 'clp',
            'puntos': [{'etiqueta': nombre, 'valores': [r['tramos'][clave]]} for clave, nombre in TRAMOS]}


def deudores_principales(org):
    r = _cuentas(org, 'cobrar')
    if not r['por_contraparte']:
        return _vacio('No hay nada por cobrar.')
    return {'formato': 'clp', 'filas': [
        {'etiqueta': x['razon_social'] or x['rut'], 'valor': x['monto'],
         'detalle': (f'vencido hace {x["dias_max"]} días' if x['dias_max'] else 'al día')}
        for x in r['por_contraparte'][:MAX_FILAS]]}


def por_pagar(org):
    r = _cuentas(org, 'pagar')
    if not r['documentos'] and not _hay_documentos(org):
        return _sin_documentos()
    return {'cifras': [
        {'etiqueta': 'Por pagar', 'valor': r['total'], 'formato': 'clp', 'destacado': True},
        {'etiqueta': 'Esta semana', 'valor': r['tramos']['semana'], 'formato': 'clp'},
        {'etiqueta': 'Vencido', 'valor': r['vencido'], 'formato': 'clp'},
    ]}


def por_pagar_antiguedad(org):
    r = _cuentas(org, 'pagar')
    if not r['total']:
        return _vacio('No hay nada por pagar.')
    return {'series': ['Por pagar'], 'formato': 'clp',
            'puntos': [{'etiqueta': nombre, 'valores': [r['tramos'][clave]]} for clave, nombre in TRAMOS]}


def conciliacion(org):
    from apps.finanzas import conciliacion as conc
    meses = conc.meses_con_movimientos(org)
    if not meses:
        return _sin_banco()
    anio, mes = meses[0]
    r = conc.cuadre(org, anio, mes)
    return {'cifras': [
        {'etiqueta': f'Cuadrado en {_nombre_mes(anio, mes)}', 'valor': r['porcentaje'], 'formato': 'pct',
         'destacado': True},
        {'etiqueta': 'Movimientos por explicar', 'valor': r['pendientes'], 'formato': 'num'},
        {'etiqueta': 'Monto sin explicar', 'valor': r['sin_explicar'], 'formato': 'clp'},
    ]}


def cuenta_del_dueno(org):
    from apps.finanzas import tesoreria
    r = tesoreria.cuenta_del_dueno(org)
    if not r['movimientos']:
        return _vacio('No hay retiros ni aportes identificados en el banco.')
    return {'cifras': [
        {'etiqueta': 'Retiros', 'valor': r['retiros'], 'formato': 'clp', 'destacado': True},
        {'etiqueta': 'Capital aportado', 'valor': r['capital'], 'formato': 'clp'},
    ]}


# ── Contabilidad ──────────────────────────────────────────────────────────────

def resultado_del_mes(org):
    from apps.finanzas import calculos
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, mes = _mes_reciente(org)
    m = calculos.resumen(org, anio)['meses'][mes - 1]
    return {'cifras': [
        {'etiqueta': f'Ganancia de {_nombre_mes(anio, mes)}', 'valor': m['ganancia'], 'formato': 'clp',
         'destacado': True},
        {'etiqueta': 'Ingresos', 'valor': m['ingresos'], 'formato': 'clp', 'detalle': 'sin IVA'},
        {'etiqueta': 'Gastos', 'valor': m['gastos'], 'formato': 'clp', 'detalle': 'sin IVA'},
        {'etiqueta': 'Margen', 'valor': m['margen'], 'formato': 'pct'},
    ]}


def resultado_del_anio(org):
    from apps.finanzas import calculos
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, _ = _mes_reciente(org)
    r = calculos.resumen(org, anio)
    return {'cifras': [
        {'etiqueta': f'Ganancia de {anio}', 'valor': r['ganancia'], 'formato': 'clp', 'destacado': True},
        {'etiqueta': 'Ingresos', 'valor': r['ingresos'], 'formato': 'clp', 'detalle': 'sin IVA'},
        {'etiqueta': 'Gastos', 'valor': r['gastos'], 'formato': 'clp', 'detalle': 'sin IVA'},
        {'etiqueta': 'Margen', 'valor': r['margen'], 'formato': 'pct'},
    ]}


def ingresos_vs_gastos(org):
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, mes = _mes_reciente(org)
    filas = _resumen_meses(org, anio, mes)
    return {'series': ['Ingresos', 'Gastos'], 'formato': 'clp',
            'puntos': [{'etiqueta': MESES[f['mes'] - 1], 'valores': [f['ingresos'], f['gastos']]} for f in filas]}


def margen_por_mes(org):
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, mes = _mes_reciente(org)
    filas = _resumen_meses(org, anio, mes)
    return {'series': ['Margen'], 'formato': 'pct',
            'puntos': [{'etiqueta': MESES[f['mes'] - 1], 'valores': [f['margen']]} for f in filas]}


def f29_estimado(org):
    from apps.finanzas import calculos
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, mes = _mes_reciente(org)
    fila = next((x for x in calculos.f29(org, anio)['meses'] if x['mes'] == mes), None)
    if not fila:
        return _sin_documentos()
    vence = date.fromisoformat(fila['vence'])
    return {'cifras': [
        {'etiqueta': f'F29 de {_nombre_mes(anio, mes)}', 'valor': fila['estimado'], 'formato': 'clp', 'destacado': True,
         'detalle': 'pagado' if fila['pagado'] else f'provisión estimada · vence el {vence.day} de {MESES_LARGOS[vence.month - 1]}'},
        {'etiqueta': 'IVA a pagar', 'valor': max(fila['iva_neto'], 0), 'formato': 'clp'},
        {'etiqueta': 'PPM', 'valor': fila['ppm'], 'formato': 'clp'},
        {'etiqueta': 'Retención de honorarios', 'valor': fila['retencion'], 'formato': 'clp'},
    ]}


def f29_por_mes(org):
    from apps.finanzas import calculos
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, _ = _mes_reciente(org)
    filas = calculos.f29(org, anio)['meses']
    return {'series': ['F29 estimado'], 'formato': 'clp',
            'puntos': [{'etiqueta': MESES[x['mes'] - 1], 'valores': [x['estimado']]} for x in filas]}


def gasto_por_categoria(org):
    from apps.finanzas import calculos
    if not _hay_documentos(org):
        return _sin_documentos()
    anio, _ = _mes_reciente(org)
    r = calculos.por_categoria(org, 'anio', anio)['gastos']
    return {'formato': 'clp', 'filas': [
        {'etiqueta': f['categoria'], 'valor': f['monto'],
         'detalle': f'{str(f["porcentaje"]).replace(".", ",")}% del gasto de {anio}'}
        for f in r['filas'][:MAX_FILAS]]}


def margen_por_proyecto(org):
    from apps.finanzas import calculos
    anio, _ = _mes_reciente(org)
    r = calculos.margen_por_proyecto(org, anio)
    proyectos = [p for p in r['proyectos'] if p['documentos']]
    if not proyectos:
        return _vacio('Ningún documento tiene proyecto asignado todavía.')
    return {'formato': 'clp', 'filas': [
        {'etiqueta': p['nombre'], 'valor': p['ganancia'],
         'detalle': f'margen {str(p["margen"]).replace(".", ",")}%' if p['margen'] is not None else 'sin ingresos'}
        for p in proyectos[:MAX_FILAS]]}


def documentos_por_clasificar(org):
    from apps.finanzas.models import DocumentoTributario
    if not _hay_documentos(org):
        return _sin_documentos()
    qs = DocumentoTributario.objects.filter(organization=org)
    sin = qs.filter(categoria__isnull=True).count()
    total = qs.count()
    return {'cifras': [
        {'etiqueta': 'Sin categoría', 'valor': sin, 'formato': 'num', 'destacado': True},
        {'etiqueta': 'Clasificados', 'valor': round((total - sin) * 100 / total, 1) if total else None, 'formato': 'pct'},
        {'etiqueta': 'Documentos', 'valor': total, 'formato': 'num'},
    ]}


# ── Inventario ────────────────────────────────────────────────────────────────

def inventario_valorizado(org):
    from apps.comercial import inventario
    apagado = _sin_inventario(org)
    if apagado:
        return apagado
    k = inventario.resumen(org)['kpis']
    return {'cifras': [
        {'etiqueta': 'Valor del inventario', 'valor': k['valor_total'], 'formato': 'clp', 'destacado': True,
         'detalle': 'a costo promedio'},
        {'etiqueta': 'Productos con stock', 'valor': k['con_stock'], 'formato': 'num'},
        {'etiqueta': 'Sin stock', 'valor': k['sin_stock'], 'formato': 'num'},
    ]}


def alertas_de_stock(org):
    from apps.comercial import inventario
    apagado = _sin_inventario(org)
    if apagado:
        return apagado
    alertas = inventario.resumen(org)['alertas']
    if not alertas:
        return _vacio('Sin alertas: todo el stock está sobre el mínimo.')
    return {'formato': 'texto', 'filas': [
        {'etiqueta': a['nombre'], 'valor': a['detalle']} for a in alertas[:MAX_FILAS]]}


def stock_inmovilizado(org):
    from apps.comercial import inventario
    apagado = _sin_inventario(org)
    if apagado:
        return apagado
    k = inventario.resumen(org)['kpis']
    return {'cifras': [
        {'etiqueta': 'Inmovilizado', 'valor': k['inmovilizado_valor'], 'formato': 'clp', 'destacado': True,
         'detalle': 'con stock y sin ventas en 90 días'},
        {'etiqueta': 'Productos', 'valor': k['inmovilizado_productos'], 'formato': 'num'},
    ]}


def inventario_por_familia(org):
    from apps.comercial import inventario
    apagado = _sin_inventario(org)
    if apagado:
        return apagado
    familias = inventario.resumen(org)['por_familia']
    if not familias:
        return _vacio('Todavía no hay productos con stock.')
    return {'formato': 'clp', 'filas': [
        {'etiqueta': f['familia'], 'valor': f['valor'], 'detalle': f'{f["productos"]} productos'}
        for f in familias[:MAX_FILAS]]}


# ── El catálogo ───────────────────────────────────────────────────────────────
# (clave, grupo, nombre, visual, ancho, alto, función, descripción para el agente)

_DEF = [
    ('ventas_del_mes', 'ventas', 'Ventas del mes', 'cifras', 6, 3, ventas_del_mes,
     'ventas del último mes sin IVA, variación contra el mes anterior y facturas'),
    ('ventas_por_mes', 'ventas', 'Ventas por mes', 'barras', 6, 4, ventas_por_mes, 'ventas de los últimos 12 meses'),
    ('ticket_promedio', 'ventas', 'Ticket promedio', 'cifras', 6, 3, ticket_promedio, 'promedio por factura'),
    ('clientes_principales', 'ventas', 'Clientes principales', 'lista', 6, 4, clientes_principales,
     'clientes que más compran en el año'),
    ('concentracion_clientes', 'ventas', 'Dependencia de clientes', 'cifras', 6, 3, concentracion_clientes,
     'cuánto pesan el cliente más grande y los tres más grandes'),
    ('cotizaciones_abiertas', 'ventas', 'Cotizaciones abiertas', 'cifras', 6, 3, cotizaciones_abiertas,
     'cotizaciones sin cerrar, monto y vencidas'),
    ('conversion_cotizaciones', 'ventas', 'Conversión de cotizaciones', 'cifras', 6, 3, conversion_cotizaciones,
     '% de cotizaciones que terminan en venta (90 días)'),
    ('ordenes_por_entregar', 'ventas', 'Órdenes por entregar', 'cifras', 6, 3, ordenes_por_entregar,
     'órdenes de venta con entregas pendientes y atrasadas'),
    ('productos_mas_vendidos', 'ventas', 'Productos más vendidos', 'lista', 6, 4, productos_mas_vendidos,
     'productos con más ventas en 90 días'),
    ('margen_de_ventas', 'ventas', 'Margen de ventas', 'cifras', 6, 3, margen_de_ventas,
     'margen de lo vendido con el costo de los productos (90 días)'),

    ('ordenes_compra_abiertas', 'compras', 'Órdenes de compra abiertas', 'cifras', 6, 3, ordenes_compra_abiertas,
     'órdenes de compra por recibir y solicitudes'),
    ('proveedores_principales', 'compras', 'Proveedores principales', 'lista', 6, 4, proveedores_principales,
     'proveedores a los que más se compra en el año'),
    ('compras_por_mes', 'compras', 'Compras y gastos por mes', 'barras', 6, 4, compras_por_mes,
     'compras, gastos y honorarios de los últimos 12 meses'),

    ('caja', 'finanzas', 'Caja', 'cifras', 6, 3, caja, 'disponible hoy, cuánto puede retirar y meses de caja'),
    ('flujo_30_dias', 'finanzas', 'Flujo a 30 días', 'cifras', 6, 3, flujo_30_dias,
     'lo que entra y sale en 30 días y el saldo esperado'),
    ('por_cobrar', 'finanzas', 'Por cobrar', 'cifras', 6, 3, por_cobrar, 'total por cobrar y vencido'),
    ('por_cobrar_antiguedad', 'finanzas', 'Por cobrar por antigüedad', 'barras', 6, 4, por_cobrar_antiguedad,
     'por cobrar repartido en vencido, 7 días, 30 días y después'),
    ('deudores_principales', 'finanzas', 'Quién le debe', 'lista', 6, 4, deudores_principales,
     'clientes con más deuda y días de atraso'),
    ('por_pagar', 'finanzas', 'Por pagar', 'cifras', 6, 3, por_pagar, 'total por pagar, esta semana y vencido'),
    ('por_pagar_antiguedad', 'finanzas', 'Por pagar por antigüedad', 'barras', 6, 4, por_pagar_antiguedad,
     'por pagar repartido por vencimiento'),
    ('conciliacion', 'finanzas', 'Conciliación bancaria', 'cifras', 6, 3, conciliacion,
     '% cuadrado con el banco y lo que falta explicar'),
    ('cuenta_del_dueno', 'finanzas', 'Cuenta del dueño', 'cifras', 6, 3, cuenta_del_dueno,
     'retiros y capital aportado'),

    ('resultado_del_mes', 'contabilidad', 'Resultado del mes', 'cifras', 6, 3, resultado_del_mes,
     'ingresos, gastos, ganancia y margen del último mes'),
    ('resultado_del_anio', 'contabilidad', 'Resultado del año', 'cifras', 6, 3, resultado_del_anio,
     'ingresos, gastos, ganancia y margen del año'),
    ('ingresos_vs_gastos', 'contabilidad', 'Ingresos vs. gastos', 'barras', 6, 4, ingresos_vs_gastos,
     'ingresos y gastos de los últimos 12 meses'),
    ('margen_por_mes', 'contabilidad', 'Margen por mes', 'lineas', 6, 4, margen_por_mes,
     'margen % de los últimos 12 meses'),
    ('f29_estimado', 'contabilidad', 'F29 del mes', 'cifras', 6, 3, f29_estimado,
     'provisión del F29: IVA, PPM, retención y vencimiento'),
    ('f29_por_mes', 'contabilidad', 'F29 por mes', 'barras', 6, 4, f29_por_mes, 'F29 estimado de cada mes del año'),
    ('gasto_por_categoria', 'contabilidad', 'Gasto por categoría', 'lista', 6, 4, gasto_por_categoria,
     'en qué se gasta, por categoría, en el año'),
    ('margen_por_proyecto', 'contabilidad', 'Margen por proyecto', 'lista', 6, 4, margen_por_proyecto,
     'ganancia y margen de cada proyecto'),
    ('documentos_por_clasificar', 'contabilidad', 'Documentos por clasificar', 'cifras', 6, 3,
     documentos_por_clasificar, 'documentos del SII sin categoría'),

    ('inventario_valorizado', 'inventario', 'Inventario valorizado', 'cifras', 6, 3, inventario_valorizado,
     'valor del inventario y productos con y sin stock'),
    ('alertas_de_stock', 'inventario', 'Alertas de stock', 'lista', 6, 4, alertas_de_stock,
     'productos bajo el mínimo, sin stock o comprometidos'),
    ('stock_inmovilizado', 'inventario', 'Stock inmovilizado', 'cifras', 6, 3, stock_inmovilizado,
     'valor del stock que no se vende hace 90 días'),
    ('inventario_por_familia', 'inventario', 'Inventario por familia', 'lista', 6, 4, inventario_por_familia,
     'valor del inventario por familia de productos'),
]

CATALOGO = {
    clave: {'clave': clave, 'grupo': grupo, 'nombre': nombre, 'visual': visual, 'w': w, 'h': h,
            'calcular': fn, 'descripcion': desc}
    for clave, grupo, nombre, visual, w, h, fn, desc in _DEF
}
CLAVES = list(CATALOGO)


def publico():
    """El catálogo para la pantalla y el agente, agrupado por módulo y sin las funciones."""
    return [{'grupo': g, 'nombre': nombre,
             'indicadores': [{k: v for k, v in x.items() if k != 'calcular'}
                             for x in CATALOGO.values() if x['grupo'] == g]}
            for g, nombre in GRUPOS]
