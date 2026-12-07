"""Base settings. Secrets come from environment (.env), never from code."""

import os
from datetime import timedelta
from pathlib import Path

from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parents[2]


def env(key: str, default: str | None = None) -> str:
    value = os.environ.get(key, default)
    if value is None:
        raise RuntimeError(f"Missing required env var: {key}")
    return value


SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = [h for h in env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

LOCAL_APPS = [
    f"apps.{a}"
    for a in (
        "accounts",
        "customers",
        "plans",
        "connections",
        "network",
        "billing",
        "payments",
        "crm",
        "monitoring",
        "notifications",
        "core",
        "accounting",
    )
]
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    *LOCAL_APPS,
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "rajamehar"),
        "USER": env("POSTGRES_USER", "rajamehar"),
        "PASSWORD": env("POSTGRES_PASSWORD", ""),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
    }
}
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL", "redis://localhost:6379/0"),
    }
}
CELERY_BROKER_URL = env("REDIS_URL", "redis://localhost:6379/0")
CELERY_TASK_ACKS_LATE = True

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{n}"}
    for n in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
LANGUAGE_CODE = "bn"
TIME_ZONE = "Asia/Dhaka"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = [
    o for o in env("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "10/min",
        "payment": "10/min",
        "bkash_callback": "60/min",
        "pay_link": "30/min",
    },
}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Rajamehar Online ISP API",
    "VERSION": "1.0.0",
    "ENUM_NAME_OVERRIDES": {
        "CustomerDocumentKindEnum": "apps.customers.models.CustomerDocument.Kind",
    },
}

CELERY_BEAT_SCHEDULE = {
    "monthly-invoices": {
        "task": "apps.billing.tasks.generate_monthly_invoices_task",
        # daily 01:00 (Asia/Dhaka): each connection is billed on its own billing_day
        "schedule": crontab(minute=0, hour=1),
    },
    "expire-pending-payments": {
        "task": "apps.payments.tasks.expire_stale_pending_payments",
        "schedule": crontab(minute=30),
    },
}
CELERY_BEAT_SCHEDULE.update(
    {
        "auto-suspend-overdue": {
            "task": "apps.connections.tasks.auto_suspend_overdue_task",
            "schedule": crontab(minute=15),
        },
        "auto-restore-paid": {
            "task": "apps.connections.tasks.auto_restore_paid_task",
            "schedule": crontab(minute="*/10"),
        },
        "resync-failed-connections": {
            "task": "apps.connections.tasks.resync_failed_connections",
            "schedule": crontab(minute="*/10"),
        },
    }
)
CELERY_BEAT_SCHEDULE["verify-pending-bkash"] = {
    "task": "apps.payments.tasks.verify_pending_bkash",
    "schedule": crontab(minute="*/5"),
}
# Notifications: channel -> adapter. Add "sms" here once a provider adapter exists.
NOTIFICATION_CHANNELS = {"email": "integrations.notify.email.EmailSender"}
# Customer notices (apps/notifications/customer.py): channels tried in order, events enabled
CUSTOMER_NOTIFY_CHANNELS = [c for c in env("CUSTOMER_NOTIFY_CHANNELS", "email").split(",") if c]
CUSTOMER_NOTIFY_EVENTS = [
    e
    for e in env(
        "CUSTOMER_NOTIFY_EVENTS", "invoice_issued,payment_received,due_reminder,suspended"
    ).split(",")
    if e
]
DUE_REMINDER_DAYS = int(env("DUE_REMINDER_DAYS", "3"))
CELERY_BEAT_SCHEDULE["customer-due-reminders"] = {
    "task": "apps.notifications.tasks.send_due_reminders_task",
    "schedule": crontab(minute=0, hour=10),  # 10:00 Asia/Dhaka, not at night
}
EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "localhost")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env("EMAIL_USE_TLS", "1") == "1"
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "noc@localhost")
DEVICE_HEALTH_INTERVAL_SECONDS = int(env("DEVICE_HEALTH_INTERVAL_SECONDS", "30"))
DEVICE_DOWN_AFTER_FAILURES = int(env("DEVICE_DOWN_AFTER_FAILURES", "2"))
DEVICE_HEALTH_PROBE = "integrations.health.tcp_probe"
# An open RADIUS session with no Interim-Update/start for this long counts as "unknown", not
# online (lost Stop packet). Keep it above the NAS interim interval (typically 5 min).
RADIUS_SESSION_STALE_MINUTES = int(env("RADIUS_SESSION_STALE_MINUTES", "15"))
# OLT/ONU polling (PRD §5.2). SNMP v2c community comes from the device's credential ref.
OLT_POLL_INTERVAL_SECONDS = int(env("OLT_POLL_INTERVAL_SECONDS", "300"))
OLT_SNMP_PORT = int(env("OLT_SNMP_PORT", "161"))
OLT_SNMP_CLIENT = "integrations.olt.snmp.SnmpClient"
ONU_LOW_RX_DBM = float(env("ONU_LOW_RX_DBM", "-27"))
ONU_SIGNAL_LOG_MINUTES = int(env("ONU_SIGNAL_LOG_MINUTES", "60"))
# PON outage = >= OUTAGE_DROP_RATIO of >= OUTAGE_MIN_ONUS online ONUs go offline in one poll
OUTAGE_MIN_ONUS = int(env("OUTAGE_MIN_ONUS", "4"))
OUTAGE_DROP_RATIO = float(env("OUTAGE_DROP_RATIO", "0.8"))
CELERY_BEAT_SCHEDULE["check-devices"] = {
    "task": "apps.monitoring.tasks.check_devices_task",
    "schedule": timedelta(seconds=DEVICE_HEALTH_INTERVAL_SECONDS),
    # a run that waited longer than one interval is stale: drop it, the next one is coming
    "options": {"expires": DEVICE_HEALTH_INTERVAL_SECONDS},
}
CELERY_BEAT_SCHEDULE["sync-radius-sessions"] = {
    "task": "apps.monitoring.tasks.sync_radius_sessions_task",
    "schedule": crontab(minute="*/5"),
}
CELERY_BEAT_SCHEDULE["record-connection-status"] = {
    "task": "apps.monitoring.tasks.record_connection_status_task",
    "schedule": crontab(minute="2-59/5"),
}
CELERY_BEAT_SCHEDULE["poll-olts"] = {
    "task": "apps.monitoring.tasks.poll_olts_task",
    "schedule": timedelta(seconds=OLT_POLL_INTERVAL_SECONDS),
    "options": {"expires": OLT_POLL_INTERVAL_SECONDS},
}
CELERY_TIMEZONE = TIME_ZONE

# Network provisioning (PRD §5)
FIELD_ENCRYPTION_KEY = env("FIELD_ENCRYPTION_KEY")
NETWORK_PROVISIONERS = [p for p in env("NETWORK_PROVISIONERS", "mikrotik,radius").split(",") if p]
MIKROTIK_VERIFY_TLS = env("MIKROTIK_VERIFY_TLS", "0") == "1"
AUTO_SUSPEND_GRACE_DAYS = int(env("AUTO_SUSPEND_GRACE_DAYS", "0"))
if "radius" in NETWORK_PROVISIONERS:
    DATABASES["radius"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("RADIUS_DB_NAME", "radius"),
        "USER": env("RADIUS_DB_USER", "radius"),
        "PASSWORD": env("RADIUS_DB_PASSWORD", ""),
        "HOST": env("RADIUS_DB_HOST", "localhost"),
        "PORT": env("RADIUS_DB_PORT", "5432"),
    }
DATABASE_ROUTERS = ["common.db_router.RadiusRouter"]

# bKash Tokenized Checkout (credentials via vault key "bkash")
BKASH_BASE_URL = env("BKASH_BASE_URL", "https://tokenized.sandbox.bka.sh/v1.2.0-beta")
BKASH_CALLBACK_URL = env(
    "BKASH_CALLBACK_URL", "http://localhost:8000/api/v1/payments/bkash/callback/"
)
# Customer self-pay links: {PUBLIC_APP_URL}/pay/<token>, valid PAY_LINK_TTL_DAYS
PUBLIC_APP_URL = env("PUBLIC_APP_URL", "http://localhost:5173")
PAY_LINK_TTL_DAYS = int(env("PAY_LINK_TTL_DAYS", "7"))
BKASH_RESULT_URL = env("BKASH_RESULT_URL", "http://localhost:5173/payment/result")

# Issuer details printed on invoices/receipts (PRD §4.2 "রিসিপ্ট/ইনভয়েস PDF")
COMPANY = {
    "name": env("COMPANY_NAME", "রাজমেহার অনলাইন"),
    "address": env("COMPANY_ADDRESS", ""),
    "phone": env("COMPANY_PHONE", ""),
    "email": env("COMPANY_EMAIL", ""),
    "bin": env("COMPANY_BIN", ""),  # VAT registration (BIN)
}

# Private uploads (customer documents, ticket attachments). Never expose MEDIA_ROOT through the
# web server: files are only downloadable through the authenticated API (common.uploads).
MEDIA_ROOT = env("MEDIA_ROOT", str(BASE_DIR / "media"))
UPLOAD_MAX_BYTES = int(env("UPLOAD_MAX_MB", "5")) * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = UPLOAD_MAX_BYTES + 1024 * 1024

# "calendar": every connection billed on the 1st; "activation": first activation sets the
# connection's billing_day to that day (billing.cycles.first_billing_day)
BILLING_CYCLE = env("BILLING_CYCLE", "calendar")
