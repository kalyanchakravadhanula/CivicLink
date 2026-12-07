import os
from pathlib import Path
from datetime import timedelta
import sys

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file if available
dotenv_path = BASE_DIR / '.env'
if dotenv_path.exists():
    try:
        import dotenv
        dotenv.load_dotenv(dotenv_path)
    except ImportError:
        pass

DEBUG = os.getenv('DEBUG', 'True').lower() in ['true', '1', 'yes']

# SECRET_KEY: production MUST provide it via the environment. In development a
# random per-process key is generated — there is deliberately NO committed
# fallback key anywhere in this repository (it would be a public secret).
if os.getenv('SECRET_KEY'):
    SECRET_KEY = os.environ['SECRET_KEY']
elif DEBUG:
    # Keep a stable local development key across server restarts and project
    # folder updates. This prevents existing JWTs from becoming invalid solely
    # because Django generated a different secret key for each process.
    if os.name == 'nt':
        _local_data_root = Path(os.getenv('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
    else:
        _local_data_root = Path(os.getenv('XDG_DATA_HOME', Path.home() / '.local' / 'share'))
    _civiclink_data_dir = _local_data_root / 'CivicLink'
    _civiclink_data_dir.mkdir(parents=True, exist_ok=True)
    _secret_file = _civiclink_data_dir / '.django_secret_key'
    try:
        SECRET_KEY = _secret_file.read_text(encoding='utf-8').strip()
        if len(SECRET_KEY) < 32:
            raise ValueError('Stored local Django secret key is invalid.')
    except (OSError, ValueError):
        SECRET_KEY = get_random_secret_key()
        _secret_file.write_text(SECRET_KEY, encoding='utf-8')
else:
    raise ImproperlyConfigured('SECRET_KEY environment variable is required when DEBUG=False.')

# ALLOWED_HOSTS: explicit list via env in production; localhost only in dev.
if os.getenv('ALLOWED_HOSTS'):
    ALLOWED_HOSTS = [h.strip() for h in os.environ['ALLOWED_HOSTS'].split(',') if h.strip()]
else:
    ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]'] if DEBUG else []

# Application definition

INSTALLED_APPS = [
    'daphne',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third party apps
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'channels',

    # Local apps
    'accounts.apps.AccountsConfig',
    'locations.apps.LocationsConfig',
    'departments.apps.DepartmentsConfig',
    'complaints.apps.ComplaintsConfig',
    'voting.apps.VotingConfig',
    'feedback.apps.FeedbackConfig',
    'notifications.apps.NotificationsConfig',
    'aiengine.apps.AiengineConfig',
    'sla.apps.SlaConfig',
    'analytics.apps.AnalyticsConfig',
    'moderation.apps.ModerationConfig',
    'chatbot.apps.ChatbotConfig',
    'realtime.apps.RealtimeConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'civiclink_backend.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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

WSGI_APPLICATION = 'civiclink_backend.wsgi.application'
ASGI_APPLICATION = 'civiclink_backend.asgi.application'

# Database configuration
# PostgreSQL is used when DATABASE_URL / DB_NAME is configured.
# For local development, persist SQLite outside the extracted project folder so
# replacing/re-extracting the ZIP does not silently create a fresh empty DB.
# Existing backend/db.sqlite3 is adopted once if it exists and no shared DB has
# been created yet, preserving a user's existing local data.
DATABASE_URL = os.getenv('DATABASE_URL')
if DATABASE_URL:
    import urllib.parse as urlparse
    url = urlparse.urlparse(DATABASE_URL)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': url.path[1:],
            'USER': url.username,
            'PASSWORD': url.password,
            'HOST': url.hostname,
            'PORT': url.port or 5432,
        }
    }
else:
    DB_NAME = os.getenv('DB_NAME')
    if DB_NAME:
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': DB_NAME,
                'USER': os.getenv('DB_USER', 'postgres'),
                'PASSWORD': os.getenv('DB_PASSWORD', 'postgres'),
                'HOST': os.getenv('DB_HOST', 'localhost'),
                'PORT': os.getenv('DB_PORT', '5432'),
            }
        }
    else:
        if os.getenv('CIVICLINK_SQLITE_PATH'):
            _sqlite_path = Path(os.environ['CIVICLINK_SQLITE_PATH']).expanduser()
        else:
            # Kept outside the project folder so re-extracting the ZIP never
            # loses data. A new file name leaves the old version's data intact.
            if os.name == 'nt':
                _local_data_root = Path(os.getenv('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
            else:
                _local_data_root = Path(os.getenv('XDG_DATA_HOME', Path.home() / '.local' / 'share'))
            _sqlite_path = _local_data_root / 'CivicLink' / 'civiclink_v2.sqlite3'
        _sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': _sqlite_path,
            }
        }

# User Model
AUTH_USER_MODEL = 'accounts.User'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# REST Framework Settings
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    # Rate limits (Stage 4 hardening): brute-force protection on the token /
    # registration endpoints and abuse protection on the public chatbot.
    'DEFAULT_THROTTLE_RATES': {
        # Higher while developing so a live demo can switch roles freely.
        'auth': os.getenv('AUTH_THROTTLE', '60/min' if DEBUG else '10/min'),
        'chatbot': '10/min',
    },
}

# Simple JWT Settings
# Access tokens are short-lived (60 min); the frontend refreshes them through
# /api/accounts/token/refresh/ (see frontend/src/api/client.js interceptor).
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# Production transport hardening (inactive while DEBUG=True for local dev).
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'False').lower() in ['true', '1', 'yes']
    SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '0'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_SECONDS > 0
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

# CORS Settings
CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
]
if os.getenv('CORS_ALLOWED_ORIGINS'):
    CORS_ALLOWED_ORIGINS.extend([o.strip() for o in os.getenv('CORS_ALLOWED_ORIGINS').split(',') if o.strip()])

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static & Media Files
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Built React app, served by Django so one server runs the whole project.
FRONTEND_DIST = BASE_DIR.parent / 'frontend' / 'dist'

# Channels / WebSockets
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    },
}

# Gemini API Key
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
