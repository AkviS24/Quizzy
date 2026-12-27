"""URL configuration for the Quizzy backend."""

from django.contrib import admin
from django.urls import include, path

from .health import health_check

urlpatterns = [
    path("healthz/", health_check, name="health-check"),
    path("admin/", admin.site.urls),
    path("api/", include("auth_app.api.urls")),
    path("api/", include("quiz_app.api.urls")),
]
