from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views_admin import ApplicationAdminViewSet

router = DefaultRouter()
router.register("applications", ApplicationAdminViewSet, basename="admin-application")

urlpatterns = [
    path("", include(router.urls)),
]
