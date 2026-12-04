"""Keep Django models (and migrations) off the FreeRADIUS database; it's written via raw SQL."""


class RadiusRouter:
    def allow_migrate(self, db, app_label, **hints):
        return db != "radius"
