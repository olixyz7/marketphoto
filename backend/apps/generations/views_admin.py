from django.http import FileResponse, Http404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny

from apps.core.exceptions import success_response
from apps.core.permissions import IsAdminUser

from .models import GenerationRecord
from .serializers import GenerationRecordSerializer


class GenerationRecordViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = GenerationRecord.objects.select_related("application", "sku", "source_image")
    serializer_class = GenerationRecordSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "application"]
    search_fields = ["application__application_no", "sku__name"]
    ordering = ["-created_at"]

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return success_response(response.data)

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)

    @action(detail=True, methods=["get"], permission_classes=[AllowAny], url_path="download")
    def download(self, request, pk=None):
        record = self.get_object()
        if not record.result_storage_key:
            raise Http404
        from pathlib import Path

        from django.conf import settings

        path = Path(settings.MEDIA_ROOT) / record.result_storage_key
        if not path.exists():
            raise Http404
        return FileResponse(path.open("rb"), as_attachment=True, filename=path.name)
