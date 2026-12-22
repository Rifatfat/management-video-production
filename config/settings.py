import os
from pathlib import Path

LOCAL = os.environ.get("DJANGO_LOCAL") == "1"
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
ON_VERCEL = os.environ.get("VERCEL") == "1"
if ON_VERCEL:
    for key in ("VERCEL_URL", "VERCEL_BRANCH_URL"):
        if os.environ.get(key):
            ALLOWED_HOSTS.append(os.environ[key])

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "accounts",
    "projects",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "accounts.middleware.RequirePasswordChange",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
    "OPTIONS": {
        "context_processors": [
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ],
    },
}]
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": os.environ.get("PGDATABASE", "video_production"),
    "USER": os.environ.get("PGUSER", "video_app"),
    "PASSWORD": os.environ.get("PGPASSWORD", ""),
    "HOST": os.environ.get("PGHOST", "127.0.0.1"),
    "PORT": os.environ.get("PGPORT", "55432"),
}}
if ON_VERCEL or os.environ.get("PGSSLMODE"):
    DATABASES["default"].update(
        OPTIONS={
            "sslmode": os.environ.get("PGSSLMODE", "require"),
            "connect_timeout": 8,
            "prepare_threshold": None,
        },
        DISABLE_SERVER_SIDE_CURSORS=True,
        CONN_MAX_AGE=30 if ON_VERCEL else 0,
        CONN_HEALTH_CHECKS=True,
    )

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "login"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not LOCAL
SECURE_SSL_REDIRECT = not LOCAL
SECURE_HSTS_SECONDS = 0 if LOCAL else int(os.environ.get("DJANGO_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = not LOCAL and os.environ.get("DJANGO_HSTS_SUBDOMAINS") == "1"
SECURE_HSTS_PRELOAD = SECURE_HSTS_INCLUDE_SUBDOMAINS and os.environ.get("DJANGO_HSTS_PRELOAD") == "1"
if not LOCAL and (ON_VERCEL or os.environ.get("DJANGO_TRUST_HTTPS_PROXY") == "1"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [Path(__file__).resolve().parent.parent / "design" / "calendar-assets"]
STATIC_ROOT = os.environ.get("DJANGO_STATIC_ROOT", str(Path(__file__).resolve().parent.parent / "staticfiles"))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

