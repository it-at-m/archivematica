from django.conf import settings

from archivematica.dashboard.main.registry import TabRegistry


def search_enabled(request):
    return {
        "search_transfers_enabled": "transfers" in settings.SEARCH_ENABLED,
        "search_aips_enabled": "aips" in settings.SEARCH_ENABLED,
    }


def auth_methods(request):
    return {"oidc_enabled": settings.OIDC_AUTHENTICATION}


def dashboard_tabs(request):
    return {"dashboard_tabs": TabRegistry.get_tabs(request)}
