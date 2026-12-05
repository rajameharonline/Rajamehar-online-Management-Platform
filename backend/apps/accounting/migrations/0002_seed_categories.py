"""Default expense categories (staff can add more or deactivate these)."""

from django.db import migrations

NAMES = [
    "ব্যান্ডউইথ (আপস্ট্রিম)",
    "বেতন",
    "অফিস ভাড়া",
    "বিদ্যুৎ বিল",
    "যন্ত্রপাতি ও ক্যাবল",
    "যাতায়াত",
    "অন্যান্য",
]


def seed(apps, schema_editor):
    Cat = apps.get_model("accounting", "ExpenseCategory")
    for name in NAMES:
        Cat.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("accounting", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
