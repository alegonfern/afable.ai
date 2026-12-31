from pathlib import Path
from datetime import timedelta
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'apps.authentication',
    # Workspaces: pertenencia, roles e invitaciones. Es la fuente de verdad de los
    # permisos (apps/workspaces/permissions.py) y reemplaza a User.org_admin/areas.
    'apps.workspaces',
    # La app que ya existia, que se va reemplazando pantalla por pantalla.
    'apps.organizations',
    'apps.agents',
    # Fuentes de conocimiento: el corpus troceado y vectorizado (busqueda semantica).
    'apps.sources',
    # Archivos: carpetas, versiones y la edicion de documentos (tambien por la IA).
    'apps.archivos',
    # Sesiones: donde se trabaja en equipo — conversaciones, tareas y archivos.
    # El cascaron se llamaba `rooms` (por "Salas"); se renombro al concepto real.
    'apps.sesiones',
    # Todavia vacia.
    'apps.tools',
    'apps.payments',
    'apps.leads',
    'apps.soporte',
    'apps.notificaciones',
    # Finanzas: lo que la empresa descarga del SII, clasificado (PMV, 17-10-2026).
    'apps.finanzas',
    # Compras y Ventas al estilo Odoo, amarradas a las facturas del SII (22-10-2026).
    'apps.comercial',
    # Facturador electrónico nativo: emite DTE al SII con el certificado de cada empresa (26-10-2026).
    'apps.dte',
    # Conectores con servicios externos (HubSpot, SII · Libros contables…) (27-10-2026).
    'apps.conectores',
    # Dashboards con indicadores del catálogo, creados desde el chat (19-11-2026).
    'apps.tableros',
    # El diseño de los documentos que imprime la empresa: logo, colores, letra y pie (31-12-2026).
    'apps.documentos',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'afable.urls'
AUTH_USER_MODEL = 'authentication.User'
WSGI_APPLICATION = 'afable.wsgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='afable'),
        'USER': config('DB_USER', default='afable'),
        'PASSWORD': config('DB_PASSWORD', default='afable'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
        # Nombre de la base de pruebas: configurable para correr dos suites a la vez sin pisarse.
        'TEST': {'NAME': config('DB_TEST_NAME', default=None)},
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        # El JWT de siempre, con los candados del modo demo.
        'apps.demo.acceso.Autenticacion',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    # Solo aplica a vistas que declaran throttle_scope (p. ej. el chat público de leads).
    'DEFAULT_THROTTLE_RATES': {
        'lead_chat': '20/min',
        'demo': '10/hour',
    },
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': False,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}

CORS_ALLOWED_ORIGINS = config(
    'CORS_ALLOWED_ORIGINS',
    default='http://localhost:3000'
).split(',')
CORS_ALLOW_CREDENTIALS = True

AFABLE_TEAM_EMAIL = config('AFABLE_TEAM_EMAIL', default='alegonfern@gmail.com')

# A dónde llegan los mensajes del formulario de soporte de la app. Va aparte del correo
# del equipo a propósito: el día que soporte lo atienda otra persona, se cambia acá y no
# hay que revisar quién más usaba esa dirección.
SOPORTE_EMAIL = config('SOPORTE_EMAIL', default='alegonfern@gmail.com')

ANTHROPIC_API_KEY = config('ANTHROPIC_API_KEY', default='')
DEEPSEEK_API_KEY = config('DEEPSEEK_API_KEY', default='')
DEEPSEEK_MODEL = config('DEEPSEEK_MODEL', default='deepseek-v4-flash')

# ⭐ El modelo con el que Afable trabaja SOLO: los informes que deja hechos, los avisos que
# se adelantan, las propuestas de agente. Es trabajo que el usuario no pidió, así que lo
# paga la casa — y por eso va en lo más barato que hay, no en lo mejor.
#
# `deepseek-v4-flash` es el más económico de DeepSeek (US$0,22/0,66 por millón fuera de
# hora punta, US$0,44/1,32 en punta; la tarifa cargada en `seed_tarifas` usa la de punta,
# que es la que no subestima el gasto).
#
# ⚠️ Esto NO es el modelo del chat. Cuando la persona pregunta, responde el modelo que la
# empresa tenga configurado; si alguien quiere uno mejor para su pregunta, eso se cobra
# aparte. La separación importa: mezclar las dos cosas hace que el trabajo de fondo se
# lleve el presupuesto del que sí está preguntando.
MODELO_TRABAJO_AUTONOMO = config('MODELO_TRABAJO_AUTONOMO', default='deepseek-v4-flash')

# Quién puede abrir el banco de pruebas (`apps/organizations/banco_de_pruebas.py`): una
# pantalla interna que carga demos, arma estructuras y borra cosas de un botón.
#
# ⚠️ Es una LISTA DE CORREOS y no `is_staff` a propósito. Un flag de Django se otorga sin
# pensar —al crear un superusuario, al depurar algo— y esta pantalla borra carpetas enteras.
# Una lista hay que editarla, y quien la edita sabe lo que está habilitando.
#
# Vacía por defecto: en producción nadie entra salvo que se ponga el correo en el `.env`.
CUENTAS_DE_PRUEBA = [
    c.strip().lower()
    for c in config('CUENTAS_DE_PRUEBA', default='').split(',')
    if c.strip()
]

# Correo (automatizaciones/rutinas). Sin EMAIL_HOST_USER el backend es consola:
# el correo se imprime en los logs — útil en desarrollo.
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default=EMAIL_HOST_USER or 'afable@localhost')
EMAIL_BACKEND = (
    'django.core.mail.backends.smtp.EmailBackend' if EMAIL_HOST_USER
    else 'django.core.mail.backends.console.EmailBackend'
)

# WhatsApp (avisos de las automatizaciones, 22-10-2026), por la API oficial de Meta
# (WhatsApp Cloud API). Sin token, el canal queda apagado y la pantalla lo dice. Un mensaje
# que Afable inicia tiene que ir en una PLANTILLA aprobada por Meta: la de los avisos lleva dos
# variables en el cuerpo, {{1}} = título y {{2}} = detalle.
WHATSAPP_TOKEN = config('WHATSAPP_TOKEN', default='')
WHATSAPP_PHONE_NUMBER_ID = config('WHATSAPP_PHONE_NUMBER_ID', default='')
WHATSAPP_PLANTILLA = config('WHATSAPP_PLANTILLA', default='aviso_afable')
WHATSAPP_IDIOMA = config('WHATSAPP_IDIOMA', default='es')
WHATSAPP_API_VERSION = config('WHATSAPP_API_VERSION', default='v21.0')

# Flow Payments
FLOW_API_KEY = config('FLOW_API_KEY', default='')
FLOW_SECRET_KEY = config('FLOW_SECRET_KEY', default='')
FLOW_SANDBOX = config('FLOW_SANDBOX', default=True, cast=bool)
FRONTEND_URL = config('FRONTEND_URL', default='http://localhost:3001')
BACKEND_URL = config('BACKEND_URL', default='http://localhost:8001')

# Google OAuth — compartido entre "Iniciar sesión con Google" y la sincronización
# de una carpeta de Drive (mismo proyecto/credenciales de Google Cloud, dos scopes).
GOOGLE_CLIENT_ID = config('GOOGLE_CLIENT_ID', default='')
GOOGLE_CLIENT_SECRET = config('GOOGLE_CLIENT_SECRET', default='')
FLOW_WEBHOOK_URL = config('FLOW_WEBHOOK_URL', default='http://localhost:8001/api/v1/payments/webhook/confirm/')
FLOW_RETURN_URL  = config('FLOW_RETURN_URL',  default='http://localhost:8001/api/v1/payments/return/')
# Flow vuelve acá cuando alguien termina de registrar su tarjeta.
FLOW_REGISTER_RETURN_URL = config(
    'FLOW_REGISTER_RETURN_URL',
    default='http://localhost:8001/api/v1/payments/tarjeta/retorno/',
)

# PayPal — cobra en USD a quien está fuera de Chile. Flow no puede: liquida en CLP.
# El WEBHOOK_ID lo da PayPal cuando se registra el webhook en su panel, y sin él no
# se puede verificar que un aviso venga de verdad de PayPal.
PAYPAL_CLIENT_ID = config('PAYPAL_CLIENT_ID', default='')
PAYPAL_SECRET = config('PAYPAL_SECRET', default='')
PAYPAL_SANDBOX = config('PAYPAL_SANDBOX', default=True, cast=bool)
PAYPAL_WEBHOOK_ID = config('PAYPAL_WEBHOOK_ID', default='')

# AI provider: 'anthropic' | 'ollama' (local) | 'ollama_cloud' (Ollama Cloud)
AI_PROVIDER    = config('AI_PROVIDER', default='ollama')

# El ÚNICO modelo de Claude que se usa. Es un TECHO, no un valor por omisión:
# cualquier pedido de otro modelo de Claude —el selector de la app, el modelo que un
# agente tenga guardado, o un id escrito a mano en el código— se sirve con este. Existe
# para que el gasto no dependa de que nadie elija Opus por curiosidad.
#
# Haiku 4.5 es el más barato del catálogo: US$1 el millón de entrada y US$5 de salida,
# contra 3 y 15 de Sonnet y 5 y 25 de Opus. Y desde que el prompt se cachea, la salida
# es el 77% del costo de una pregunta, así que la diferencia se paga casi entera ahí.
ANTHROPIC_MODEL = config('ANTHROPIC_MODEL', default='claude-haiku-4-5-20251001')
OLLAMA_BASE_URL = config('OLLAMA_BASE_URL', default='http://localhost:11434')
OLLAMA_MODEL   = config('OLLAMA_MODEL', default='qwen2.5:7b')

# Ollama Cloud: modelos grandes alojados por Ollama, misma API nativa /api/chat.
# La key se lee del entorno y nunca se hardcodea. gpt-oss:120b es del tier gratuito.
OLLAMA_API_KEY        = config('OLLAMA_API_KEY', default='')
OLLAMA_CLOUD_BASE_URL = config('OLLAMA_CLOUD_BASE_URL', default='https://ollama.com')
OLLAMA_CLOUD_MODEL    = config('OLLAMA_CLOUD_MODEL', default='gpt-oss:120b')
# Modelos cloud a exponer en el selector de la app aunque no aparezcan en /api/tags
# (lista separada por comas, ej: "gpt-oss:120b-cloud,qwen3-coder:480b-cloud").
OLLAMA_CLOUD_MODELS   = [m.strip() for m in config('OLLAMA_CLOUD_MODELS', default='').split(',') if m.strip()]

# Busqueda semantica (Knowledge > Search). Proveedor de embeddings: 'ollama' o
# 'ninguno' para apagarla (los documentos vuelven a volcarse enteros al prompt,
# como antes de que existiera). Anthropic no tiene API de embeddings, asi que la
# ANTHROPIC_API_KEY no sirve aca.
#
# OJO: el modelo define la dimension del vector, y la dimension esta en la
# migracion de `apps.sources.Fragmento` (768 = embeddinggemma). Cambiar a un
# modelo de otra dimension exige una migracion nueva y reindexar todo.
EMBEDDINGS_PROVIDER = config('EMBEDDINGS_PROVIDER', default='ollama')
EMBEDDINGS_MODEL    = config('EMBEDDINGS_MODEL', default='embeddinggemma')
# Vacio = usar OLLAMA_BASE_URL. Se separa para poder tener el modelo de embeddings
# en otra maquina que el de chat.
EMBEDDINGS_BASE_URL = config('EMBEDDINGS_BASE_URL', default='')

# Facturador electrónico nativo (apps.dte). Apagado hasta probarlo entero con el SII:
# 'off' = nadie lo ve; 'piloto' = solo las empresas de DTE_PILOTO (slugs, separados por coma); 'on' = todas.
DTE_NATIVO = config('DTE_NATIVO', default='off')
DTE_PILOTO = [s.strip() for s in config('DTE_PILOTO', default='').split(',') if s.strip()]

# La casilla de intercambio de Afable (apps.dte): cada empresa recibe dte-<rut>-<dv>@DTE_CORREO_DOMINIO y el
# proveedor de correo entrante reenvía cada correo a /api/v1/dte/correo-entrante/<DTE_CORREO_SECRETO>/.
# Vacío = la casilla de Afable no se ofrece (las empresas usan su propia casilla por IMAP).
DTE_CORREO_DOMINIO = config('DTE_CORREO_DOMINIO', default='')
DTE_CORREO_SECRETO = config('DTE_CORREO_SECRETO', default='')
