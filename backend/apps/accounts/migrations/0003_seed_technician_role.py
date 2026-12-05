"""Field technician role (PRD §4.3 P1 field service): sees only their own work orders."""

from django.db import migrations


def seed(apps, schema_editor):
    apps.get_model("accounts", "Role").objects.get_or_create(name="technician")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_seed_roles")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
