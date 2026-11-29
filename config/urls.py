from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_root(request):
    """Friendly response for the bare domain (browsers / uptime checks)."""
    return JsonResponse(
        {
            "service": "smart-ride-django-api",
            "status": "ok",
            "health": "/api/health/",
        }
    )


urlpatterns = [
    path("", api_root, name="root"),

    # Django Admin
    path("admin/", admin.site.urls),

    # SmartRide REST APIs
    path("api/", include("api.urls")),
]
