"""Empresas fundadoras: la campaña de los primeros 10 usuarios (19-11-2026).

Lo decidido por Alexis el 12-11-2026:

- **10 cupos.**
- **6 meses gratis, sin tarjeta al entrar.** El medio de pago se pide al mes 6.
- Desde el mes 7, **2 UF al mes para siempre** mientras la empresa siga, por un plan que vale
  4 UF. Los precios no se muestran en la landing.

El plan Fundador **no pasa por una pasarela** (`es_a_medida`): se da a mano con
`manage.py dar_fundador <empresa>`, y el cobro desde el mes 7 se acuerda con cada empresa.
Está inactivo, así que no aparece en la lista de planes ni se puede elegir desde la
pantalla de facturación: solo se entra por invitación.

La campaña no se muestra en la landing (Alexis, 19-11-2026: no se dice que se está
partiendo). Se ofrece por mensaje directo; `cupos()` es para el comando `dar_fundador --cupos`.
"""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .facturacion import suscripcion_vigente
from .models import Plan, Subscription

PLAN_FUNDADOR = 'afable_fundador'
CUPOS = 10
DIAS_GRATIS = 180


class SinCupos(Exception):
    pass


def tomados():
    """Cuántas empresas distintas tienen hoy el plan Fundador vigente."""
    return (
        Subscription.objects
        .filter(plan_id=PLAN_FUNDADOR, status__in=Subscription.ESTADOS_VIGENTES)
        .values('organization').distinct().count()
    )


def cupos():
    t = tomados()
    return {'cupos': CUPOS, 'tomados': t, 'disponibles': max(CUPOS - t, 0)}


def _plan():
    """El plan Fundador; si el ambiente todavía no lo tiene (seed_planes no corre en cada
    despliegue), se crea inactivo con los datos de seed_planes."""
    from .management.commands.seed_planes import PLANES

    datos = dict(next(p for p in PLANES if p['id'] == PLAN_FUNDADOR))
    datos.pop('id')
    plan, _ = Plan.objects.get_or_create(id=PLAN_FUNDADOR, defaults={**datos, 'is_active': False})
    return plan


@transaction.atomic
def dar(empresa, forzar=False):
    """Le da el plan Fundador a la empresa: 6 meses en prueba, sin pasarela.

    Si ya lo tiene, devuelve la que tiene (no alarga los 6 meses). Las demás suscripciones
    vigentes se cancelan, como al activar cualquier plan: no puede haber dos a la vez.
    """
    actual = suscripcion_vigente(empresa)
    if actual and actual.plan_id == PLAN_FUNDADOR:
        return actual, False
    if not forzar and tomados() >= CUPOS:
        raise SinCupos(f'Ya se dieron los {CUPOS} cupos de fundadoras.')

    plan = _plan()
    sub = Subscription.objects.create(
        organization=empresa,
        plan=plan,
        status=Subscription.ESTADO_PRUEBA,
        aprobada=True,
        trial_end=timezone.now() + timedelta(days=DIAS_GRATIS),
    )
    Subscription.objects.filter(
        organization=empresa, status__in=Subscription.ESTADOS_VIGENTES,
    ).exclude(pk=sub.pk).update(status=Subscription.ESTADO_CANCELADA)
    return sub, True
