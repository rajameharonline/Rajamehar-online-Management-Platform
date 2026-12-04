"""Pick the configured provisioners (settings.NETWORK_PROVISIONERS)."""

from django.conf import settings
from django.utils.module_loading import import_string

PROVISIONERS = {
    "mikrotik": "integrations.mikrotik.MikrotikProvisioner",
    "radius": "integrations.radius.provisioner.RadiusProvisioner",
    "fake": "integrations.fake.FakeProvisioner",
}


def get_provisioners():
    return [import_string(PROVISIONERS[name])() for name in settings.NETWORK_PROVISIONERS]
