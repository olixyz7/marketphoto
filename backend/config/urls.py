from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/", include("apps.accounts.urls")),
    path("api/h5/", include("apps.stores.urls_h5")),
    path("api/h5/", include("apps.applications.urls_h5")),
    path("api/admin/", include("apps.stores.urls_admin")),
    path("api/admin/", include("apps.applications.urls_admin")),
    path("api/admin/", include("apps.generations.urls_admin")),
    path("api/admin/", include("apps.catalog.urls_admin")),
    path("api/admin/", include("apps.prompts.urls_admin")),
    path("api/admin/", include("apps.system_config.urls_admin")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
