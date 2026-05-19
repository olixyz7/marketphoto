from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views_admin import GenerationRecordViewSet

router = DefaultRouter()
router.register("generations", GenerationRecordViewSet, basename="generation")

urlpatterns = [
    path("", include(router.urls)),
]
