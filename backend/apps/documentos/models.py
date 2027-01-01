"""El diseño de los documentos que imprime la empresa (31-12-2026), como el de Odoo: una vez elegido
sale en todos (cotizaciones, órdenes, facturas, notas, guías y documentos de Archivos)."""

from django.core.validators import RegexValidator
from django.db import models

hexadecimal = RegexValidator(r'^#[0-9a-fA-F]{6}$', 'El color va como #1A2B3C.')


class EstiloDocumentos(models.Model):
    CLARA, DESTACADA, FRANJAS, ENMARCADA = 'clara', 'destacada', 'franjas', 'enmarcada'
    PLANTILLAS = [(CLARA, 'Clara'), (DESTACADA, 'Destacada'), (FRANJAS, 'Franjas'), (ENMARCADA, 'Enmarcada')]
    LETRAS = [('moderna', 'Moderna'), ('clasica', 'Clásica')]
    PAPELES = [('carta', 'Carta'), ('a4', 'A4')]

    organization = models.OneToOneField('organizations.Organization', on_delete=models.CASCADE,
                                        related_name='estilo_documentos')
    plantilla = models.CharField(max_length=10, choices=PLANTILLAS, default=CLARA)
    # Vacíos: se toman del logo; sin logo, los documentos salen en negro.
    color_principal = models.CharField(max_length=7, blank=True, validators=[hexadecimal])
    color_secundario = models.CharField(max_length=7, blank=True, validators=[hexadecimal])
    letra = models.CharField(max_length=10, choices=LETRAS, default='moderna')
    papel = models.CharField(max_length=5, choices=PAPELES, default='carta')
    # Bajo el nombre de la empresa, y al pie de cada página.
    encabezado = models.CharField(max_length=160, blank=True)
    pie = models.CharField(max_length=300, blank=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.organization_id} · {self.plantilla}'
