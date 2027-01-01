"""La empresa ficticia del modo demo (31-12-2026): «Afable», con seis meses de operación.

Todo es inventado: nombres, RUT y correos (terminan en .test, un dominio que no existe). Las fechas
salen de hoy, así los datos nunca se ven viejos. Se arma con las mismas funciones que usa la app
(órdenes, entregas, importador del SII, cartolas y cruce), por eso los números cuadran.
"""
import csv
import io
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.comercial import inventario, operaciones as op
from apps.comercial.models import (COMPRA, VENTA, Bodega, ConfiguracionComercial, Entrega, MovimientoStock, PagoPedido,
                                   Pedido, PedidoFactura, PrecioContacto, Producto)
from apps.finanzas import automatizaciones, calculos, conciliacion, constantes as fc, importador
from apps.finanzas.models import (AutomatizacionModulo, Carga, Cartola, Categoria, ConfiguracionTributaria, Contacto, Contraparte, CuentaBancaria,
                                  DeclaracionF29, DocumentoTributario, MovimientoBancario, Proyecto)
from apps.organizations.models import Organization, OrganizationContext


def rut(n):
    s, m = 0, 2
    for d in reversed(str(n)):
        s += int(d) * m
        m = 2 if m == 7 else m + 1
    r = 11 - s % 11
    return f'{n}-{"0" if r == 11 else "K" if r == 10 else r}'


def fechar(modelo, pk, **campos):
    modelo.objects.filter(pk=pk).update(**campos)


def mes_atras(n):
    """El primer día del mes, n meses atrás."""
    hoy = timezone.localdate()
    a, m = hoy.year, hoy.month - n
    while m < 1:
        a, m = a - 1, m + 12
    return date(a, m, 1)


CLIENTES = [
    ('Cafetería Lluvia de Abril SpA', 'Cafetería', 'Av. Los Aromos 1240', 'Providencia', 'Marta Rivas', 30),
    ('Ferretería Don Anselmo Ltda', 'Venta de artículos de ferretería', 'Calle Larga 315', 'Quillota', 'Anselmo Peña', 30),
    ('Clínica Dental Sonrisa Norte SpA', 'Servicios odontológicos', 'Pasaje Coral 88', 'La Serena', 'Paula Ibarra', 30),
    ('Constructora Piedra Azul SpA', 'Construcción de edificios', 'Camino El Alba 4500', 'Las Condes', 'Rodrigo Salas', 45),
    ('Panadería Trigo Lento Ltda', 'Elaboración de pan', 'San Martín 702', 'Limache', 'Elsa Cárcamo', 15),
    ('Hotel Bahía Serena SpA', 'Hotelería', 'Costanera 2100', 'Viña del Mar', 'Ignacio Lobos', 30),
    ('Librería El Faro SpA', 'Venta de libros', 'Cerro Alegre 41', 'Valparaíso', 'Camila Duarte', 30),
    ('Transportes Ruta Larga Ltda', 'Transporte de carga', 'Parcela 12, Ruta 60', 'Los Andes', 'Héctor Vidal', 30),
    ('Viña Tres Colinas SpA', 'Elaboración de vinos', 'Fundo Tres Colinas s/n', 'Casablanca', 'Josefa Leiva', 45),
    ('Estudio Contable Mora y Asociados Ltda', 'Asesoría contable', 'Agustinas 950, of. 602', 'Santiago', 'Luis Mora', 30),
]
PROVEEDORES = [
    # nombre, giro, comuna, categoría (None: queda por clasificar), plazo
    ('Distribuidora Tecno Andes Ltda', 'Venta de equipos computacionales', 'Quilicura', 'Costo de mercadería', 30),
    ('Importadora Pacífico Digital SpA', 'Importación de equipos electrónicos', 'Pudahuel', 'Costo de mercadería', 45),
    ('Inmobiliaria Plaza Uno SpA', 'Arriendo de oficinas', 'Providencia', 'Arriendo', 5),
    ('Nube Sur Hosting SpA', 'Servicios informáticos', 'Santiago', 'Software y suscripciones', 15),
    ('Eléctrica del Valle Ficticia SA', 'Distribución de electricidad', 'Santiago', 'Servicios básicos', 20),
    ('Telecom Cordillera Ficticia SA', 'Telecomunicaciones', 'Santiago', 'Servicios básicos', 20),
    ('Agencia Eco Visual SpA', 'Publicidad', 'Ñuñoa', 'Marketing', 30),
    ('Despachos Punto a Punto Ltda', 'Transporte de encomiendas', 'Maipú', None, 30),
    ('Café y Oficina SpA', 'Venta de insumos de oficina', 'Santiago', None, 30),
]
PRODUCTOS = [
    # código, nombre, tipo, familia, precio, costo, inicial, mínimo, máximo, ubicación
    ('TAB-10', 'Tablet 10" para punto de venta', 'almacenable', 'Equipos', 189900, 118000, 60, 10, 60, 'A-01'),
    ('LEC-2D', 'Lector de códigos 2D inalámbrico', 'almacenable', 'Equipos', 74900, 41500, 80, 12, 80, 'A-02'),
    ('IMP-80', 'Impresora térmica 80 mm', 'almacenable', 'Equipos', 119900, 72000, 50, 8, 50, 'A-03'),
    ('CAJ-GAV', 'Gaveta de dinero metálica', 'almacenable', 'Equipos', 64900, 36800, 30, 6, 30, 'B-01'),
    ('ROL-80', 'Caja de 50 rollos térmicos 80 mm', 'almacenable', 'Insumos', 32900, 18200, 140, 40, 160, 'B-02'),
    ('SOP-TAB', 'Soporte de mesón para tablet', 'almacenable', 'Accesorios', 27900, 12400, 60, 15, 60, 'B-03'),
    ('PLAN-MES', 'Plan mensual de agentes', 'servicio', 'Servicios', 149000, 0, 0, 0, 0, ''),
    ('IMPL', 'Implementación y carga inicial', 'servicio', 'Servicios', 680000, 0, 0, 0, 0, ''),
    ('CAP-HR', 'Capacitación al equipo (hora)', 'servicio', 'Servicios', 48000, 0, 0, 0, 0, ''),
]


@transaction.atomic
def crear(u, slug):
    """La empresa ficticia de esa persona, con todos sus datos."""
    azar = random.Random(2026)          # siempre los mismos números
    hoy = timezone.localdate()

    def hace(n):
        return hoy - timedelta(days=n)

    def hora(d, h=None, minuto=None):
        t = timezone.make_aware(datetime.combine(d, time(h or azar.randint(9, 17), azar.randint(0, 59) if minuto is None else minuto)))
        return min(t, timezone.now() - timedelta(minutes=2))

    org = Organization.crear_para_dueno(u, 'Afable')
    org.slug, org.rut, org.employees, org.onboarding_oculto = slug, rut(99900001), '5-20', True
    org.description = 'Empresa ficticia para conocer Afable.'
    org.save()
    OrganizationContext.objects.update_or_create(organization=org, defaults={
        'business_description': 'Empresa ficticia de prueba. Vende e instala agentes y equipos de punto de venta para pequeñas empresas.',
        'products_services': 'Plan mensual de agentes, implementación, capacitación y equipos (tablets, lectores, impresoras).',
        'target_customers': 'Pequeñas empresas de 5 a 20 personas.'})

    cfg = ConfiguracionComercial.de(org)
    cfg.nivel_inventario = 'completo'
    cfg.condiciones_venta = 'Precios en pesos, más IVA. Pago por transferencia. Garantía de 6 meses en equipos.'
    cfg.emisor_giro, cfg.emisor_direccion = 'Servicios de software', 'Calle de Prueba 123'
    cfg.emisor_comuna = cfg.emisor_ciudad = 'Santiago'
    cfg.save()
    trib = ConfiguracionTributaria.de(org)
    trib.tasa_ppm_confirmada = True
    trib.save()
    Categoria.asegurar_iniciales(org)
    cat = {x.nombre: x for x in Categoria.objects.filter(organization=org)}
    proyectos = [Proyecto.objects.create(organization=org, nombre=n) for n in ('Punto de venta', 'Plan mensual', 'Implementaciones')]

    # ── Contactos, cada uno con su plazo y su regla de clasificación ──
    def contacto(n, nombre, giro, comuna, libro, plazo, categoria, direccion='', persona='', proyecto=None):
        dominio = ''.join(ch for ch in importador._clave(nombre).replace(' ', '')[:14]) + '.test'
        co = Contacto.objects.create(organization=org, rut=rut(n), razon_social=nombre, giro=giro, comuna=comuna, ciudad=comuna,
                                     direccion=direccion, persona_contacto=persona, email=f'contacto@{dominio}', telefono='+56 9 0000 0000',
                                     es_cliente=libro == 'ventas', es_proveedor=libro != 'ventas')
        Contraparte.objects.create(organization=org, contacto=co, libro=libro, rut=co.rut, razon_social=nombre, plazo_dias=plazo,
                                   regla_activa=categoria is not None, categoria=cat.get(categoria), medio_pago='Transferencia',
                                   reparto=[{'proyecto': proyecto.id, 'porcentaje': '100'}] if proyecto else [])
        return co

    cl = [contacto(99900100 + i, n, g, com, 'ventas', pl, 'Venta de productos' if i % 3 else 'Venta de servicios', d, per, proyectos[i % 3])
          for i, (n, g, d, com, per, pl) in enumerate(CLIENTES)]
    pr = [contacto(99900200 + i, n, g, com, 'compras', pl, c) for i, (n, g, com, c, pl) in enumerate(PROVEEDORES)]
    hon = [contacto(99900300 + i, n, g, 'Santiago', 'honorarios', 10, 'Honorarios')
           for i, (n, g) in enumerate([('Valentina Ossandón Prueba', 'Diseño'), ('Matías Quezada Prueba', 'Soporte técnico')])]

    # ── Productos, bodegas y stock inicial ──
    bp = Bodega.principal_de(org)
    sala = Bodega.objects.create(organization=org, nombre='Sala de ventas', codigo='SV')
    prod = {}
    inicio = mes_atras(5)
    for cod, nom, tipo, fam, precio, costo, ini, mn, mx, ub in PRODUCTOS:
        p = prod[cod] = Producto.objects.create(
            organization=org, codigo=cod, nombre=nom, tipo=tipo, familia=fam, precio_venta=precio, costo=costo, stock_minimo=mn,
            stock_maximo=mx, ubicacion=ub, se_compra=tipo != 'servicio', unidad='hr' if cod == 'CAP-HR' else 'un',
            categoria_venta=cat['Venta de servicios' if tipo == 'servicio' else 'Venta de productos'], categoria_compra=cat['Costo de mercadería'])
        if tipo == 'servicio':
            continue
        inventario.entrada_manual(org, p, bp.id, ini, costo, 'inicial', fecha=inicio, usuario=u)
        PrecioContacto.objects.create(organization=org, producto=p, contacto=pr[0], tipo=COMPRA, precio=costo, preferido=True)
        PrecioContacto.objects.create(organization=org, producto=p, contacto=pr[1], tipo=COMPRA, precio=round(costo * 1.04))

    # ── Pedidos ──
    def pedido(tipo, quien, d, lineas, hasta='confirmado', compromiso=None, **mas):
        p = op.crear_pedido(org, tipo, quien, u, fecha=d.isoformat(), **mas)
        if tipo == VENTA:
            p.valida_hasta = d + timedelta(days=30)
        p.fecha_compromiso = compromiso
        p.save()
        op.guardar_lineas(p, [{'producto': prod[c].id, 'cantidad': n, **({'descuento_pct': x[0]} if x else {})} for c, n, *x in lineas])
        t = hora(d, 9 + azar.randint(0, 2))
        campos = {'creado_en': t}
        if hasta != 'borrador':
            op.marcar_enviado(p)
            campos['enviado_en'] = min(t + timedelta(minutes=25), timezone.now() - timedelta(minutes=1))
        if hasta == 'confirmado':
            op.confirmar(p)
            campos['confirmado_en'] = min(t + timedelta(hours=4), timezone.now() - timedelta(minutes=1))
        if hasta == 'cancelado':
            op.cancelar(p)
        fechar(Pedido, p.pk, **campos)
        p.refresh_from_db()
        return p

    def entregar(p, d, parte=None):
        cant = {l.id: max(1, int(l.cantidad * Decimal(str(parte)))) for l in p.lineas.all()} if parte else None
        e = op.registrar_entrega(p, cant, u, d)
        fechar(Entrega, e.pk, creado_en=hora(d, 15))
        return e

    ventas, compras, honorarios = [], [], []       # lo que después llega del SII
    folio = {'v': 1000, 'c': 5000}

    def facturar(libro, quien, d, neto, cobro=None, pedido=None, tipo='33'):
        """Una línea del Registro del SII. `cobro`: días hasta el pago (None: sigue impaga)."""
        lista = ventas if libro == 'v' else compras
        lista.append({'quien': quien, 'fecha': d, 'neto': int(neto), 'pago': d + timedelta(days=cobro) if cobro is not None else None,
                      'pedido': pedido, 'tipo': tipo})

    combos = [
        [('TAB-10', 3), ('LEC-2D', 3), ('IMPL', 1)], [('IMP-80', 4), ('ROL-80', 6)], [('TAB-10', 5), ('SOP-TAB', 5), ('CAP-HR', 6)],
        [('CAJ-GAV', 2), ('IMP-80', 2), ('LEC-2D', 2)], [('IMPL', 1), ('CAP-HR', 10)], [('ROL-80', 12), ('LEC-2D', 4)],
        [('TAB-10', 4), ('IMP-80', 3), ('CAJ-GAV', 3), ('CAP-HR', 4)],
    ]
    orden_de = {}
    k = 0
    for m in range(5, 0, -1):                                   # cinco meses cerrados, creciendo
        base = mes_atras(m)
        for j in range(3 + (m < 4) + (m < 2)):
            quien = cl[(k * 3 + m) % len(cl)]
            d = base + timedelta(days=3 + j * 5)
            p = pedido(VENTA, quien, d, combos[k % len(combos)], compromiso=d + timedelta(days=4), referencia=f'OC-{2100 + k}' if k % 2 else '')
            entregar(p, d + timedelta(days=3))
            facturar('v', quien, d + timedelta(days=4), p.base_clp, cobro=azar.randint(12, 28), pedido=p)
            k += 1

    for m in range(5, -1, -1):                                  # los planes mensuales, sin orden; cada mes hay más clientes
        d = mes_atras(m) + timedelta(days=1)
        for i, quien in enumerate(cl[:10 - m]):
            cobro = azar.randint(6, 24)
            if d <= hoy:
                facturar('v', quien, d, 149000 * (2 + i % 3), cobro=cobro if d + timedelta(days=cobro) < hoy else None)

    # Lo que se compró para vender
    for m, prov, lineas in ((4, 0, [('TAB-10', 15), ('IMP-80', 10)]), (3, 1, [('LEC-2D', 20), ('SOP-TAB', 15)]),
                            (2, 0, [('TAB-10', 12), ('ROL-80', 40)]), (1, 1, [('IMP-80', 10), ('CAJ-GAV', 8)])):
        d = mes_atras(m) + timedelta(days=6)
        p = pedido(COMPRA, pr[prov], d, lineas, compromiso=d + timedelta(days=7))
        entregar(p, d + timedelta(days=6))
        facturar('c', pr[prov], d + timedelta(days=7), p.base_clp, cobro=22, pedido=p)

    # Gastos de todos los meses
    for m in range(5, -1, -1):
        base = mes_atras(m)
        for i, dia, neto, cobro in ((2, 1, 980000, 4), (3, 4, 214000, 12), (4, 9, 96000 + azar.randint(0, 30) * 1000, 14),
                                    (5, 11, 78900, 14), (6, 14, 350000, 20), (7, 17, 60000 + azar.randint(0, 40) * 1000, 18),
                                    (8, 19, 42000 + azar.randint(0, 25) * 1000, 18)):
            d = base + timedelta(days=dia)
            if d <= hoy:
                pago = cobro if d + timedelta(days=cobro) < hoy else None
                facturar('c', pr[i], d, neto, cobro=pago)
        for i, bruto in ((0, 420000), (1, 560000)):
            d = base + timedelta(days=24)
            if d <= hoy:
                honorarios.append({'quien': hon[i], 'fecha': d, 'bruto': bruto, 'pago': d + timedelta(days=6) if d + timedelta(days=6) < hoy else None})

    # ── Lo que está pasando ahora: un caso de cada situación ──
    a = pedido(VENTA, cl[3], hace(90), combos[2], compromiso=hace(86)); entregar(a, hace(86)); facturar('v', cl[3], hace(86), a.base_clp, pedido=a)
    b = pedido(VENTA, cl[7], hace(48), combos[3], compromiso=hace(45)); entregar(b, hace(45)); facturar('v', cl[7], hace(43), b.base_clp, pedido=b)
    c_ = pedido(VENTA, cl[5], hace(20), combos[6], compromiso=hace(15)); entregar(c_, hace(16)); facturar('v', cl[5], hace(15), c_.base_clp, pedido=c_)
    d_ = pedido(VENTA, cl[8], hace(12), combos[0], compromiso=hace(8)); entregar(d_, hace(8))                   # entregada, sin facturar
    e_ = pedido(VENTA, cl[1], hace(9), [('ROL-80', 20), ('LEC-2D', 6)], compromiso=hace(2)); entregar(e_, hace(6), .5)   # a medias y atrasada
    pedido(VENTA, cl[9], hace(3), combos[4], compromiso=hoy + timedelta(days=6))                             # recién confirmada
    pedido(VENTA, cl[0], hoy, [('TAB-10', 2), ('SOP-TAB', 2), ('CAP-HR', 3)], compromiso=hoy + timedelta(days=5))
    facturar('v', cl[2], hace(6), 298000); facturar('v', cl[4], hace(4), 149000); facturar('v', cl[6], hace(2), 447000)
    abono = op.registrar_pago(c_, int(c_.total * Decimal('0.4')), u, hace(5), referencia='Anticipo')
    fechar(PagoPedido, abono.pk, creado_en=hora(hace(5), 12))

    pedido(VENTA, cl[2], hoy, [('LEC-2D', 2), ('ROL-80', 4)], 'borrador')
    pedido(VENTA, cl[6], hace(1), [('PLAN-MES', 12, 10), ('IMPL', 1)], 'borrador')
    pedido(VENTA, cl[4], hace(2), [('CAJ-GAV', 1), ('IMP-80', 1), ('ROL-80', 2)], 'enviado')
    pedido(VENTA, cl[8], hace(11), [('TAB-10', 8, 5), ('LEC-2D', 8, 5), ('IMPL', 1)], 'enviado')              # sin respuesta
    pedido(VENTA, cl[3], hace(41), [('PLAN-MES', 6), ('CAP-HR', 8)], 'enviado')                               # vencida
    pedido(VENTA, cl[7], hace(26), [('SOP-TAB', 10)], 'cancelado')

    f = pedido(COMPRA, pr[0], hace(16), [('TAB-10', 10), ('LEC-2D', 10)], compromiso=hace(4)); entregar(f, hace(7), .5)     # llegó la mitad
    facturar('c', pr[0], hace(7), round(f.base_clp / 2), pedido=f)
    pedido(COMPRA, pr[1], hace(5), [('CAJ-GAV', 6)], compromiso=hoy + timedelta(days=4))
    pedido(COMPRA, pr[1], hace(1), [('SOP-TAB', 20)], 'enviado')
    facturar('c', pr[1], hace(52), 1240000)                                                                  # proveedor vencido

    # ── Inventario: traspaso, merma y algo bajo el mínimo ──
    for cod, n in (('TAB-10', 4), ('LEC-2D', 6), ('ROL-80', 15)):
        op.traspasar(org, prod[cod], bp.id, sala.id, n, u)
    MovimientoStock.objects.filter(organization=org, tipo=MovimientoStock.TRASPASO).update(fecha=hace(13))
    inventario.salida_manual(org, prod['ROL-80'], bp.id, 2, 'merma', 'Caja mojada', hace(10), u)
    rollos = sum(v for (pid, _), v in inventario.stock(org).items() if pid == prod['ROL-80'].id)
    prod['ROL-80'].stock_minimo, prod['ROL-80'].stock_maximo = rollos + 12, rollos + 90
    prod['ROL-80'].save()
    op.reponer_stock(org, u)                                                                                 # la arma Afable sola

    # ── Los libros del SII, mes por mes, por el mismo importador que usa la pantalla ──
    def subir(filas, encabezado, fila, libro, nombre):
        meses = sorted({(x['fecha'].year, x['fecha'].month) for x in filas})
        for am in meses:
            grupo = sorted((x for x in filas if (x['fecha'].year, x['fecha'].month) == am), key=lambda x: x['fecha'])
            s = io.StringIO()
            w = csv.writer(s, delimiter=';')
            w.writerow(encabezado)
            w.writerows(fila(x) for x in grupo)
            carga = importador.previsualizar(org, s.getvalue().encode(), f'{nombre} {am[1]:02d}-{am[0]}.csv', libro, u)
            importador.confirmar(carga, {n: {'pagado': False} for n in range(len(grupo))})
            cuando = date(am[0] + (am[1] == 12), am[1] % 12 + 1, 3)
            fechar(Carga, carga.pk, creada_en=hora(min(cuando, hace(1)), 10))

    def linea_rcv(letra):
        def f(x):
            folio[letra] += azar.randint(1, 3) if letra == 'v' else azar.randint(7, 90)
            x['folio'], iva = folio[letra], round(x['neto'] * Decimal('0.19'))
            return [x['tipo'], x['quien'].rut, x['quien'].razon_social, x['folio'], x['fecha'].strftime('%d/%m/%Y'), 0, x['neto'], iva, x['neto'] + iva]
        return f

    def linea_bhe(x):
        x['folio'] = azar.randint(100, 9000)
        ret = round(x['bruto'] * fc.retencion_honorarios(x['fecha'].year) / 100)
        x['liquido'] = x['bruto'] - ret
        return [x['folio'], x['fecha'].strftime('%d/%m/%Y'), 'VIGENTE', x['quien'].rut, x['quien'].razon_social, x['bruto'], ret, x['liquido']]

    resto = ['Razon Social', 'Folio', 'Fecha Docto', 'Monto Exento', 'Monto Neto', 'Monto IVA', 'Monto total']
    subir(ventas, ['Tipo Doc', 'Rut cliente'] + resto, linea_rcv('v'), 'ventas', 'RCV Ventas')
    subir(compras, ['Tipo Doc', 'RUT Proveedor'] + resto, linea_rcv('c'), 'compras', 'RCV Compras')
    subir(honorarios, ['N° Boleta', 'Fecha', 'Estado', 'Rut Emisor', 'Nombre', 'Brutos', 'Retenido', 'Pagado'], linea_bhe, 'honorarios', 'Boletas de honorarios')

    # Las que no se vincularon solas a su orden, y los cobros de las órdenes ya pagadas.
    from apps.comercial import facturacion
    for libro, lista in (('ventas', ventas), ('compras', compras)):
        for x in lista:
            if not x['pedido']:
                continue
            doc = DocumentoTributario.objects.get(organization=org, libro=libro, rut=x['quien'].rut, folio=str(x['folio']))
            v = PedidoFactura.objects.filter(documento=doc, pedido=x['pedido']).first()
            if v is None:
                PedidoFactura.objects.filter(documento=doc).delete()
                v = facturacion.vincular(x['pedido'], doc, usuario=u)
            fechar(PedidoFactura, v.pk, creado_en=hora(x['fecha'], 17))
            if x['pago'] and x['pago'] < hoy:
                pg = op.registrar_pago(x['pedido'], x['pedido'].a_pesos(x['pedido'].total), u, x['pago'])
                fechar(PagoPedido, pg.pk, creado_en=hora(x['pago'], 12))

    # ── El banco: cartolas de dos cuentas, cruzadas por el conciliador real ──
    movs = []
    for x in ventas:
        if x['pago'] and x['pago'] < hoy:
            movs.append((x['pago'], f'TRANSFERENCIA DE {x["quien"].razon_social.upper()}', x['neto'] + round(x['neto'] * Decimal('0.19'))))
    movs.append((hace(5), f'TRANSFERENCIA DE {cl[5].razon_social.upper()} ANTICIPO', abono.monto))
    for x in compras:
        if x['pago'] and x['pago'] < hoy:
            movs.append((x['pago'], f'PAGO PROVEEDOR {x["quien"].razon_social.upper()}', -(x['neto'] + round(x['neto'] * Decimal('0.19')))))
    for x in honorarios:
        if x['pago'] and x['pago'] < hoy:
            movs.append((x['pago'], f'TRANSFERENCIA A {x["quien"].razon_social.upper()}', -x['liquido']))
    for m in range(5, -1, -1):
        base = mes_atras(m)
        for dia, glosa, monto in ((27, 'PAGO REMUNERACIONES DEL MES', -2850000), (28, 'COMISION MANTENCION CUENTA CORRIENTE', -9850),
                                  (15, 'TRANSFERENCIA A SOCIO', -600000)):
            if base + timedelta(days=dia) < hoy:
                movs.append((base + timedelta(days=dia), glosa, monto))
    for anio in {mes_atras(6).year, hoy.year}:
        for x in calculos.f29(org, anio)['meses']:
            vence = date.fromisoformat(x['vence'])
            if vence < hoy and x['estimado'] > 0:
                movs.append((vence, 'PAGO F29 TESORERIA GENERAL', -x['estimado']))
                DeclaracionF29.objects.create(organization=org, anio=x['anio'], mes=x['mes'], pagado=True, monto_pagado=x['estimado'], fecha_pago=vence)
    movs += [(hace(9), 'TRASPASO A CUENTA VISTA', -1500000), (hace(4), 'COMPRA COMERCIO SIN DETALLE', -86400), (hace(3), 'DEPOSITO EN EFECTIVO', 215000),
             (inicio + timedelta(days=1), 'APORTE SOCIO', 6000000)]

    def cartola(banco, nombre, numero, lista, saldo):
        cuenta = CuentaBancaria.objects.create(organization=org, banco=banco, nombre=nombre, numero=numero)
        lista.sort(key=lambda x: x[0])
        for a_, m_ in sorted({(x[0].year, x[0].month) for x in lista}):
            s = io.StringIO()
            w = csv.writer(s, delimiter=';')
            w.writerow(['Fecha', 'Descripcion', 'Cargo', 'Abono', 'Saldo'])
            for d, glosa, monto in (x for x in lista if (x[0].year, x[0].month) == (a_, m_)):
                saldo += monto
                w.writerow([d.strftime('%d/%m/%Y'), glosa, -int(monto) if monto < 0 else '', int(monto) if monto > 0 else '', int(saldo)])
            ct = conciliacion.cargar_cartola(cuenta, s.getvalue().encode(), f'Cartola {nombre} {m_:02d}-{a_}.csv', u)
            fechar(Cartola, ct.pk, creada_en=hora(min(date(a_ + (m_ == 12), m_ % 12 + 1, 2), hace(1)), 11))

    cartola('Banco de Prueba', 'Cuenta corriente', '000-111-22', movs, 5400000)
    cartola('Banco de Prueba', 'Cuenta vista', '000-333-44', [(inicio + timedelta(days=2), 'ABONO INICIAL', 800000), (hace(8), 'ABONO TRASPASO', 1500000)], 0)
    for mv in MovimientoBancario.objects.filter(organization=org, estado='pendiente'):
        tipo = {'TRANSFERENCIA A SOCIO': 'retiro_dueno', 'APORTE SOCIO': 'aporte_capital', 'ABONO INICIAL': 'aporte_capital'}.get(mv.descripcion)
        if tipo:
            conciliacion.identificar(mv, tipo)

    # ── Automatizaciones activas, sin correo ──
    for clave in ('cotizaciones_sin_respuesta', 'ventas_por_facturar', 'stock_bajo', 'cobros_vencidos', 'f29_aviso'):
        auto = AutomatizacionModulo(organization=org, clave=clave, por_correo=False)
        automatizaciones.reprogramar(auto)
        auto.save()
    return org
