from django.db import migrations

# Enforces at the DB level what AppendOnlyModel already enforces in Python (PRD §10.4):
# billing_ledgerentry rows can never be updated or deleted, only inserted.
# No-op on non-Postgres (e.g. SQLite in tests) since plpgsql triggers don't exist there.

CREATE_SQL = """
CREATE OR REPLACE FUNCTION billing_ledgerentry_block_write()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'billing_ledgerentry is append-only: % not allowed', TG_OP;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER billing_ledgerentry_no_update
    BEFORE UPDATE ON billing_ledgerentry
    FOR EACH ROW EXECUTE FUNCTION billing_ledgerentry_block_write();

CREATE TRIGGER billing_ledgerentry_no_delete
    BEFORE DELETE ON billing_ledgerentry
    FOR EACH ROW EXECUTE FUNCTION billing_ledgerentry_block_write();
"""

DROP_SQL = """
DROP TRIGGER IF EXISTS billing_ledgerentry_no_update ON billing_ledgerentry;
DROP TRIGGER IF EXISTS billing_ledgerentry_no_delete ON billing_ledgerentry;
DROP FUNCTION IF EXISTS billing_ledgerentry_block_write();
"""


def forwards(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(CREATE_SQL)


def backwards(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(DROP_SQL)


class Migration(migrations.Migration):
    dependencies = [
        ("billing", "0002_adjustment"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
