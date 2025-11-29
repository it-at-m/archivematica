from django.apps import AppConfig
from django.conf import settings
from django.utils.translation import gettext_lazy as _

from archivematica.dashboard.main.registry import Tab
from archivematica.dashboard.main.registry import TabRegistry


def transfers_enabled(request):
    return "transfers" in settings.SEARCH_ENABLED


def aips_enabled(request):
    return "aips" in settings.SEARCH_ENABLED


class MainAppConfig(AppConfig):
    default_auto_field = "django.db.models.AutoField"
    name = "archivematica.dashboard.main"

    def ready(self):
        import archivematica.dashboard.main.signals  # noqa: F401

        TabRegistry.register(
            Tab(
                name="transfer",
                label=_("Transfer"),
                url_name="transfer:transfer_index",
                order=10,
            )
        )
        TabRegistry.register(
            Tab(
                name="backlog",
                label=_("Backlog"),
                url_name="backlog:backlog_index",
                order=20,
                condition=transfers_enabled,
            )
        )
        TabRegistry.register(
            Tab(
                name="ingest",
                label=_("Ingest"),
                url_name="ingest:ingest_index",
                order=30,
            )
        )
        TabRegistry.register(
            Tab(
                name="archival_storage",
                label=_("Archival storage"),
                url_name="archival_storage:archival_storage_index",
                order=40,
                condition=aips_enabled,
            )
        )
        TabRegistry.register(
            Tab(
                name="preservation_planning",
                label=_("Preservation planning"),
                url_name="fpr:fpr_index",
                order=50,
            )
        )
        TabRegistry.register(
            Tab(
                name="access", label=_("Access"), url_name="main:access_index", order=60
            )
        )
        TabRegistry.register(
            Tab(
                name="administration",
                label=_("Administration"),
                url_name="administration:administration_index",
                order=70,
            )
        )
