"""
Production settings — PostgreSQL via DATABASE_URL, strict CORS.
"""
from .base import *  # noqa: F401,F403
from decouple import config as env_config
import dj_database_url

DEBUG = False
ALLOWED_HOSTS = env_config('ALLOWED_HOSTS', default='', cast=Csv())

# PostgreSQL via DATABASE_URL (Render / Neon)
DATABASES = {
    'default': dj_database_url.config(
        default=env_config('DATABASE_URL', default='sqlite:///db.sqlite3'),
        conn_max_age=600,
    )
}

CORS_ALLOWED_ORIGINS = env_config('CORS_ALLOWED_ORIGINS', default='', cast=Csv())

# Security hardening
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
