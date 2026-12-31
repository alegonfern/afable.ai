"""Le da el plan Fundador a una empresa (ver `apps/payments/fundadores.py`).

    python manage.py dar_fundador <slug-o-id-de-la-empresa>
    python manage.py dar_fundador --cupos      # cuántos quedan

Sin argumentos de empresa, muestra los cupos. `--forzar` pasa por encima del tope de 10.
"""

from django.core.management.base import BaseCommand, CommandError

from apps.organizations.models import Organization
from apps.payments import fundadores


class Command(BaseCommand):
    help = 'Da el plan Fundador (6 meses gratis, sin tarjeta) a una empresa.'

    def add_arguments(self, parser):
        parser.add_argument('empresa', nargs='?', help='slug o id de la empresa')
        parser.add_argument('--cupos', action='store_true', help='solo muestra los cupos')
        parser.add_argument('--forzar', action='store_true', help='pasa por encima del tope')

    def handle(self, *args, **opts):
        c = fundadores.cupos()
        if opts['cupos'] or not opts['empresa']:
            self.stdout.write(f'Fundadoras: {c["tomados"]} de {c["cupos"]} · quedan {c["disponibles"]}')
            return

        clave = opts['empresa']
        empresa = Organization.objects.filter(slug=clave).first()
        if empresa is None and clave.isdigit():
            empresa = Organization.objects.filter(pk=int(clave)).first()
        if empresa is None:
            raise CommandError(f'No existe la empresa "{clave}".')

        try:
            sub, nueva = fundadores.dar(empresa, forzar=opts['forzar'])
        except fundadores.SinCupos as e:
            raise CommandError(f'{e} Use --forzar para dar uno más.')

        hasta = sub.trial_end.strftime('%d-%m-%Y') if sub.trial_end else '—'
        if nueva:
            self.stdout.write(self.style.SUCCESS(f'{empresa.name}: plan Fundador gratis hasta el {hasta}.'))
        else:
            self.stdout.write(f'{empresa.name} ya era fundadora (gratis hasta el {hasta}).')
        c = fundadores.cupos()
        self.stdout.write(f'Quedan {c["disponibles"]} de {c["cupos"]} cupos.')
