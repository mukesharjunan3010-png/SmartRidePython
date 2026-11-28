
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # Django Admin
    path("admin/", admin.site.urls),

    # SmartRide REST APIs
    path("api/", include("api.urls")),
]
