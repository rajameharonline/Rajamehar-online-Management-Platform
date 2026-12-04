"""Test settings: SQLite + local cache so tests need no external services."""

import os

os.environ.setdefault("FIELD_ENCRYPTION_KEY", "kJ0Yb7l3yq0r3m0d8nVt2b8c6Zp7xS5wH1aQ4eR9tUo=")
os.environ.setdefault("NETWORK_PROVISIONERS", "fake")

from .base import *  # noqa: E402,F401,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
NETWORK_PROVISIONERS = ["fake"]
DATABASES.pop("radius", None)
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = False
