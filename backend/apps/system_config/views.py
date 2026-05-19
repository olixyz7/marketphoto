from rest_framework import status, viewsets
from rest_framework.response import Response

from apps.core.exceptions import success_response
from apps.core.permissions import IsAdminUser

from .constants import NON_DELETABLE_CONFIG_KEYS
from .models import SystemConfig
from .serializers import SystemConfigSerializer


class SystemConfigViewSet(viewsets.ModelViewSet):
    queryset = SystemConfig.objects.all()
    serializer_class = SystemConfigSerializer
    permission_classes = [IsAdminUser]
    lookup_field = "key"

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return success_response(response.data)

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return success_response(serializer.data, status_code=201)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return success_response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.key in NON_DELETABLE_CONFIG_KEYS:
            return Response(
                {"code": 400, "message": f"配置项「{instance.key}」为系统内置，不可删除", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        self.perform_destroy(instance)
        return success_response(None, message="已删除")
