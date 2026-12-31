"""Pruebas del plan Fundador: 6 meses gratis, sin tarjeta, 10 cupos."""

from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.organizations.models import Organization

from . import fundadores
from .models import MetodoPago, Plan, Subscription

User = get_user_model()


class PlanFundadorTests(TestCase):
    def setUp(self):
        call_command('seed_planes', stdout=StringIO())
        self.n = 0

    def empresa(self):
        self.n += 1
        dueno = User.objects.create_user(username=f'f{self.n}', email=f'f{self.n}@x.cl', password='x-Clave-123')
        return Organization.objects.create(owner=dueno, name=f'Empresa {self.n}')

    def test_el_plan_nace_inactivo_y_no_se_ofrece(self):
        plan = Plan.objects.get(id=fundadores.PLAN_FUNDADOR)
        self.assertFalse(plan.is_active)
        self.assertTrue(plan.es_a_medida)
        r = APIClient().get('/api/v1/payments/plans/')
        self.assertNotIn(fundadores.PLAN_FUNDADOR, [p['id'] for p in r.data])

    def test_correr_el_seed_de_nuevo_no_lo_activa(self):
        call_command('seed_planes', stdout=StringIO())
        self.assertFalse(Plan.objects.get(id=fundadores.PLAN_FUNDADOR).is_active)

    def test_dar_deja_6_meses_gratis_sin_medio_de_pago(self):
        org = self.empresa()
        sub, nueva = fundadores.dar(org)
        self.assertTrue(nueva)
        self.assertTrue(sub.vigente)
        self.assertEqual(sub.status, Subscription.ESTADO_PRUEBA)
        dias = (sub.trial_end - timezone.now()).days
        self.assertIn(dias, (179, 180))
        self.assertFalse(MetodoPago.objects.filter(organization=org).exists())

    def test_dar_dos_veces_no_alarga_ni_duplica(self):
        org = self.empresa()
        sub, _ = fundadores.dar(org)
        otra, nueva = fundadores.dar(org)
        self.assertFalse(nueva)
        self.assertEqual(otra.pk, sub.pk)
        self.assertEqual(fundadores.tomados(), 1)

    def test_cancela_el_plan_que_tenia(self):
        org = self.empresa()
        vieja = Subscription.objects.create(
            organization=org, plan_id='afable_starter_monthly', status=Subscription.ESTADO_ACTIVA,
            aprobada=True, current_period_end=timezone.now() + timedelta(days=10),
        )
        fundadores.dar(org)
        vieja.refresh_from_db()
        self.assertEqual(vieja.status, Subscription.ESTADO_CANCELADA)

    def test_tope_de_10_cupos(self):
        for _ in range(fundadores.CUPOS):
            fundadores.dar(self.empresa())
        with self.assertRaises(fundadores.SinCupos):
            fundadores.dar(self.empresa())
        fundadores.dar(self.empresa(), forzar=True)
        self.assertEqual(fundadores.cupos()['disponibles'], 0)

    def test_sin_seed_igual_se_puede_dar(self):
        Plan.objects.filter(id=fundadores.PLAN_FUNDADOR).delete()
        sub, _ = fundadores.dar(self.empresa())
        self.assertFalse(sub.plan.is_active)
        self.assertEqual(sub.plan.name, 'Fundador')

    def test_comando(self):
        org = self.empresa()
        org.slug = 'empresa-uno'
        org.save(update_fields=['slug'])
        out = StringIO()
        call_command('dar_fundador', 'empresa-uno', stdout=out)
        self.assertIn('plan Fundador gratis hasta', out.getvalue())
        self.assertIn('Quedan 9 de 10', out.getvalue())
        with self.assertRaises(CommandError):
            call_command('dar_fundador', 'no-existe', stdout=StringIO())
