"""La herramienta del chat para Dashboards (19-11-2026).

"Créame un dashboard de cobranza y caja": el agente elige indicadores del catálogo, propone el dashboard
(la pantalla muestra la tarjeta con el botón Crear) y, cuando la persona confirma, lo crea. Agregar y quitar
indicadores también pasa por la confirmación: nada cambia sin que la persona lo diga.
"""

from . import servicio
from .catalogo import CATALOGO, CLAVES
from .models import Dashboard

ACCIONES = ['listar', 'crear', 'agregar', 'quitar']

ESPECIFICACION = {
    "name": "dashboards",
    "description": (
        "Crea y edita los Dashboards de la empresa: hojas con indicadores que se actualizan solos cada hora "
        "y quedan en el módulo Dashboards. Úsala cuando pidan crear un dashboard, un tablero o un panel, o "
        "agregar o quitar indicadores de uno. Elige los indicadores SOLO de este catálogo (clave: qué muestra): "
        + '; '.join(f'{k}: {v["descripcion"]}' for k, v in CATALOGO.items())
        + ". Crear, agregar y quitar se llaman primero SIN confirmado (la pantalla muestra la propuesta con "
        "un botón) y de nuevo con confirmado=true cuando la persona acepta."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "accion": {"type": "string", "enum": ACCIONES,
                       "description": "listar: los dashboards que hay · crear · agregar / quitar indicadores"},
            "nombre": {"type": "string", "description": "crear: nombre corto del dashboard, por ejemplo 'Cobranza y caja'"},
            "dashboard": {"type": "string", "description": "agregar / quitar: nombre o id del dashboard"},
            "indicadores": {"type": "array", "items": {"type": "string", "enum": CLAVES},
                            "description": "claves del catálogo"},
            "confirmado": {"type": "boolean", "description": "true solo cuando la persona ya aceptó"},
        },
        "required": ["accion"],
    },
}


def _buscar(org, ref):
    qs = Dashboard.objects.filter(organization=org)
    ref = str(ref or '').strip()
    if ref.isdigit():
        d = qs.filter(pk=int(ref)).first()
        if d:
            return d
    return qs.filter(nombre__iexact=ref).first() or (qs.filter(nombre__icontains=ref).first() if ref else None)


def _nombres(claves):
    return [CATALOGO[c]['nombre'] for c in claves]


def ejecutar(org, args, usuario=None):
    args = args or {}
    accion = args.get('accion')
    if accion not in ACCIONES:
        return {'error': f'accion debe ser una de: {", ".join(ACCIONES)}'}

    if accion == 'listar':
        return {'dashboards': [{'id': d.id, 'nombre': d.nombre, 'indicadores': _nombres(
            [i.clave for i in d.indicadores.all() if i.clave in CATALOGO])}
            for d in Dashboard.objects.filter(organization=org)]}

    buenas, malas = servicio.claves_validas(args.get('indicadores'))
    if malas:
        return {'error': f'Estos indicadores no existen en el catálogo: {", ".join(malas)}.'}
    if not buenas:
        return {'error': 'Falta elegir los indicadores del catálogo.'}
    confirmado = bool(args.get('confirmado'))

    if accion == 'crear':
        nombre = (args.get('nombre') or '').strip()[:120] or 'Mi dashboard'
        if not confirmado:
            return {'requiere_confirmacion': True, 'accion': 'crear', 'nombre': nombre,
                    'indicadores': _nombres(buenas),
                    'se_hara': f'Crear el dashboard «{nombre}» con {len(buenas)} indicadores.'}
        try:
            d = servicio.crear(org, nombre, buenas, usuario, origen='chat')
        except servicio.ErrorDashboard as e:
            return {'error': str(e)}
        return {'creado': True, 'id': d.id, 'nombre': d.nombre, 'indicadores': _nombres(buenas),
                'enlace': f'/app/dashboards/{d.id}',
                'nota': 'Ya está en el módulo Dashboards; los datos se actualizan cada hora.'}

    d = _buscar(org, args.get('dashboard'))
    if not d:
        return {'error': 'No encontré ese dashboard. Usa accion=listar para ver los que hay.'}

    if accion == 'agregar':
        if not confirmado:
            return {'requiere_confirmacion': True, 'accion': 'agregar', 'nombre': d.nombre,
                    'indicadores': _nombres(buenas),
                    'se_hara': f'Agregar {len(buenas)} indicadores al dashboard «{d.nombre}».'}
        try:
            servicio.agregar(d, buenas)
        except servicio.ErrorDashboard as e:
            return {'error': str(e)}
        return {'agregados': _nombres(buenas), 'id': d.id, 'nombre': d.nombre, 'enlace': f'/app/dashboards/{d.id}'}

    # quitar
    if not confirmado:
        return {'requiere_confirmacion': True, 'accion': 'quitar', 'nombre': d.nombre,
                'indicadores': _nombres(buenas),
                'se_hara': f'Quitar {len(buenas)} indicadores del dashboard «{d.nombre}».'}
    servicio.quitar(d, buenas)
    return {'quitados': _nombres(buenas), 'id': d.id, 'nombre': d.nombre, 'enlace': f'/app/dashboards/{d.id}'}
