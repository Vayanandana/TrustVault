"""
Root URL configuration for TrustVault.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("documents.urls")),
    path("", include("audit.urls")),
]
