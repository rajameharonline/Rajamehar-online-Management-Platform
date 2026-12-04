"""Seed the staff roles from PRD §3 (idempotent)."""

from django.db import migrations

ROLES = ["admin", "billing", "support", "noc"]


def seed(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    for name in ROLES:
        Role.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
