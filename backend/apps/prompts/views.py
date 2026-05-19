from rest_framework import viewsets

from apps.core.exceptions import success_response
from apps.core.permissions import IsAdminUser

from .models import PromptTemplate
from .serializers import PromptTemplateSerializer


class PromptTemplateViewSet(viewsets.ModelViewSet):
    queryset = PromptTemplate.objects.select_related("category")
    serializer_class = PromptTemplateSerializer
    permission_classes = [IsAdminUser]
    filterset_fields = ["category", "is_active"]
    search_fields = ["name", "content"]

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
        self.perform_destroy(self.get_object())
        return success_response(None, message="已删除")
