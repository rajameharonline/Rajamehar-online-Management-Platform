"""Mirror every active plan into a FreeRADIUS group (PRD §7 roadmap: "plan groups").

Per-connection rate limit is already written directly to radreply by
`integrations.radius.provisioner.RadiusProvisioner` (apps.connections.provisioning.build_state),
so this is informational/defense-in-depth group-level metadata, not something the live apply/
remove path depends on. Safe to run repeatedly (delete+insert) and skipped entirely if the
`radius` provisioner isn't configured.
"""

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connections, transaction

from apps.plans.models import Plan

DB = "radius"


class Command(BaseCommand):
    help = "Upsert one FreeRADIUS group per active plan (Mikrotik-Rate-Limit in radgroupreply)."

    def handle(self, *args, **options):
        if DB not in settings.NETWORK_PROVISIONERS:
            self.stdout.write(self.style.WARNING("radius provisioner not configured, skipping"))
            return
        plans = Plan.objects.filter(is_active=True, deleted_at__isnull=True)
        with transaction.atomic(using=DB), connections[DB].cursor() as cur:
            for plan in plans:
                cur.execute("DELETE FROM radgroupreply WHERE groupname = %s", [plan.name])
                cur.execute(
                    "INSERT INTO radgroupreply (groupname, attribute, op, value) "
                    "VALUES (%s, %s, %s, %s)",
                    [
                        plan.name,
                        "Mikrotik-Rate-Limit",
                        "=",
                        f"{plan.upload_kbps}k/{plan.download_kbps}k",
                    ],
                )
        self.stdout.write(self.style.SUCCESS(f"Synced {len(plans)} plan group(s)"))
